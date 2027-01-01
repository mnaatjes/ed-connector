"""Minimal-seed OpenAPI / JSON Schema discovery and non-destructive YAML merge (RFC 0003)."""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

from .presets import ARCHETYPE_PRESETS


class DiscoveryError(ValueError):
    """Raised when an upstream contract cannot be parsed or seed inputs are invalid."""


def normalize_endpoint_id(
    method: str,
    path: str,
    operation_id: str | None = None,
) -> str:
    """Derive a deterministic snake_case endpoint_id from operationId or method+path."""
    if operation_id and operation_id.strip():
        s1 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", operation_id.strip())
        cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", s1).strip("_").lower()
        if cleaned:
            return cleaned
    stripped = re.sub(r"\{[^}]+\}", "", path)
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", stripped).strip("_").lower()
    return f"{method.lower()}_{slug}" if slug else method.lower()


def _load_spec_payload(spec_ref: str) -> dict[str, Any]:
    if spec_ref.startswith(("http://", "https://")):
        with urllib.request.urlopen(spec_ref, timeout=15) as resp:  # noqa: S310
            raw = resp.read().decode("utf-8")
    else:
        path = Path(spec_ref)
        if not path.is_file():
            raise DiscoveryError(f"Spec file not found: {spec_ref}")
        raw = path.read_text(encoding="utf-8")

    try:
        data = json.loads(raw) if raw.lstrip().startswith("{") else yaml.safe_load(raw)
    except Exception as exc:
        raise DiscoveryError(f"Failed to parse spec {spec_ref}: {exc}") from exc
    if not isinstance(data, dict):
        raise DiscoveryError(f"Spec {spec_ref} must deserialize to a mapping")
    return data


def _origin_from_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return ""


def build_provider_entry(
    *,
    archetype: str,
    base_url: str,
    docs_url: str | None = None,
    rps: float | None = None,
    burst: int | None = None,
) -> dict[str, Any]:
    """Construct a provider dict from ARCHETYPE_PRESETS and minimal seed overrides."""
    if archetype not in ARCHETYPE_PRESETS:
        raise DiscoveryError(
            f"Unknown archetype {archetype!r}; expected {sorted(ARCHETYPE_PRESETS)}"
        )
    if not base_url.startswith(("http://", "https://")):
        raise DiscoveryError(f"base_url must start with http:// or https://: {base_url!r}")
    preset = ARCHETYPE_PRESETS[archetype]
    entry: dict[str, Any] = {
        "archetype": preset.archetype,
        "base_url": base_url.rstrip("/"),
        "requests_per_second": rps if rps is not None else preset.requests_per_second,
        "burst_capacity": burst if burst is not None else preset.burst_capacity,
        "max_retries": preset.max_retries,
        "default_timeout": preset.default_timeout,
    }
    if docs_url:
        entry["docs_url"] = docs_url
    if preset.async_poll_path:
        entry["async_poll_path"] = preset.async_poll_path
    entry["endpoints"] = {}
    return entry


def build_endpoint_entry(
    *,
    archetype: str,
    path: str,
    method: str = "POST",
    schema_ref: str | None = None,
) -> dict[str, Any]:
    """Construct an endpoint dict inheriting archetype defaults."""
    if archetype not in ARCHETYPE_PRESETS:
        raise DiscoveryError(f"Unknown archetype {archetype!r}")
    preset = ARCHETYPE_PRESETS[archetype]
    verb = method.strip().upper()
    if verb not in {"GET", "POST"}:
        raise DiscoveryError(f"Unsupported HTTP method {method!r}; expected GET or POST")

    ep: dict[str, Any] = {
        "path": path if path.startswith("/") else f"/{path}",
        "method": verb,
    }
    if preset.archetype == "telemetry_sink":
        if not schema_ref:
            raise DiscoveryError("schema_ref is required for telemetry_sink endpoints")
        ep["schema_ref"] = schema_ref
        ep["supports_spool"] = True
    if preset.archetype == "async_job_rest" and verb == "POST":
        ep["async_job"] = True
    return ep


def extract_from_spec(
    *,
    provider_id: str,
    archetype: str,
    spec_ref: str,
    endpoint_id: str | None = None,
    base_url_override: str | None = None,
) -> dict[str, Any]:
    """Extract base_url and endpoint entries from an OpenAPI 3.x or JSON Schema document."""
    spec = _load_spec_payload(spec_ref)
    if archetype not in ARCHETYPE_PRESETS:
        raise DiscoveryError(f"Unknown archetype {archetype!r}")

    # OpenAPI 3.x / Swagger
    if "paths" in spec and isinstance(spec["paths"], dict):
        servers = spec.get("servers", [])
        server_url = ""
        if isinstance(servers, list) and servers and isinstance(servers[0], dict):
            server_url = str(servers[0].get("url", ""))
        base_url = base_url_override or server_url or _origin_from_url(spec_ref)
        if not base_url.startswith(("http://", "https://")):
            raise DiscoveryError(
                "Could not determine base_url from OpenAPI `servers[0].url` or spec URL; "
                "pass --base-url explicitly."
            )
        provider = build_provider_entry(archetype=archetype, base_url=base_url)
        endpoints: dict[str, Any] = {}
        for raw_path in sorted(spec["paths"]):
            path_item = spec["paths"][raw_path]
            if not isinstance(path_item, dict):
                continue
            for verb in ("get", "post"):
                if verb not in path_item or not isinstance(path_item[verb], dict):
                    continue
                op = path_item[verb]
                raw_op_id = op.get("operationId")
                op_id = raw_op_id if isinstance(raw_op_id, str) else None
                ep_id = normalize_endpoint_id(verb, raw_path, op_id)
                endpoints[ep_id] = build_endpoint_entry(
                    archetype=archetype,
                    path=raw_path,
                    method=verb.upper(),
                )
        provider["endpoints"] = endpoints
        return {provider_id: provider}

    # JSON Schema (e.g. EDDN)
    schema_id = str(spec.get("$id") or spec.get("id") or "")
    if not schema_id and spec_ref.startswith(("http://", "https://")):
        schema_id = spec_ref
    if not schema_id:
        raise DiscoveryError("JSON Schema missing `$id` field; cannot derive schema_ref")

    base_url = base_url_override or _origin_from_url(schema_id) or _origin_from_url(spec_ref)
    if not base_url.startswith(("http://", "https://")):
        raise DiscoveryError("Could not infer base_url from JSON Schema `$id`; pass --base-url")

    if endpoint_id:
        ep_name = endpoint_id
    else:
        parts = [p for p in urlparse(schema_id).path.split("/") if p]
        non_numeric = [p for p in parts if not p.isdigit()]
        raw_name = non_numeric[-1] if non_numeric else (parts[-1] if parts else "default")
        ep_name = Path(raw_name).stem.split("-")[0] or "default"
    ep_name = re.sub(r"[^a-zA-Z0-9]+", "_", ep_name).strip("_").lower()
    provider = build_provider_entry(archetype=archetype, base_url=base_url)
    provider["endpoints"] = {
        ep_name: build_endpoint_entry(
            archetype=archetype,
            path="/upload/" if archetype == "telemetry_sink" else "/",
            method="POST",
            schema_ref=schema_id,
        )
    }
    return {provider_id: provider}


def merge_providers_yaml(
    existing: dict[str, Any],
    incoming: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Non-destructively merge incoming providers/endpoints without overwriting HitL rate locks."""
    merged: dict[str, Any] = {"providers": dict(existing.get("providers", {}))}
    for pid, spec in incoming.items():
        if pid not in merged["providers"]:
            merged["providers"][pid] = spec
            continue
        cur = dict(merged["providers"][pid])
        cur_eps = dict(cur.get("endpoints", {}))
        for ep_id, ep_spec in spec.get("endpoints", {}).items():
            if ep_id not in cur_eps:
                cur_eps[ep_id] = ep_spec
        cur["endpoints"] = cur_eps
        merged["providers"][pid] = cur
    return merged
