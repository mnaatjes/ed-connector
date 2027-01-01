"""Validation gate for rules/providers.yaml (RFC 0002 / RFC 0003)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .presets import ARCHETYPE_PRESETS


class GateValidationError(ValueError):
    """Raised when rules/providers.yaml violates schema or archetype invariants."""


@dataclass(frozen=True, slots=True)
class ValidatedEndpoint:
    """Validated endpoint specification."""

    endpoint_id: str
    path: str
    method: str
    envelope_kind: str
    schema_ref: str | None
    async_job: bool
    supports_spool: bool


@dataclass(frozen=True, slots=True)
class ValidatedProvider:
    """Validated provider specification."""

    provider_id: str
    archetype: str
    base_url: str
    auth_mode: str
    envelope_kind: str
    requests_per_second: float
    burst_capacity: int
    max_retries: int
    default_timeout: float
    async_poll_path: str | None
    docs_url: str | None
    endpoints: tuple[ValidatedEndpoint, ...]


def load_and_validate(rules_path: Path) -> tuple[ValidatedProvider, ...]:
    """Load rules/providers.yaml and enforce all archetype and transport invariants."""
    if not rules_path.is_file():
        raise GateValidationError(f"Missing rules file: {rules_path}")
    raw = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("providers"), dict):
        raise GateValidationError(f"{rules_path} must contain top-level `providers:` mapping")

    validated: list[ValidatedProvider] = []
    for pid in sorted(raw["providers"]):
        spec = raw["providers"][pid]
        if not isinstance(spec, dict):
            raise GateValidationError(f"Provider {pid!r} must be a mapping")
        archetype = str(spec.get("archetype", ""))
        if archetype not in ARCHETYPE_PRESETS:
            raise GateValidationError(
                f"Provider {pid!r} has invalid archetype {archetype!r}; "
                f"expected one of {sorted(ARCHETYPE_PRESETS)}"
            )
        preset = ARCHETYPE_PRESETS[archetype]
        base_url = str(spec.get("base_url", ""))
        if not base_url.startswith(("http://", "https://")):
            raise GateValidationError(f"Provider {pid!r} invalid base_url: {base_url!r}")

        rps = float(spec.get("requests_per_second", preset.requests_per_second))
        burst = int(spec.get("burst_capacity", preset.burst_capacity))
        max_retries = int(spec.get("max_retries", preset.max_retries))
        timeout = float(spec.get("default_timeout", preset.default_timeout))
        if rps <= 0 or timeout <= 0:
            raise GateValidationError(f"Provider {pid!r} rps and timeout must be > 0")
        if burst < 1 or max_retries < 0:
            raise GateValidationError(f"Provider {pid!r} burst >= 1 and max_retries >= 0 required")

        async_poll_path = spec.get("async_poll_path", preset.async_poll_path)
        raw_eps = spec.get("endpoints", {})
        if not isinstance(raw_eps, dict):
            raise GateValidationError(f"Provider {pid!r} endpoints must be a mapping")

        eps: list[ValidatedEndpoint] = []
        for ep_id in sorted(raw_eps):
            ep = raw_eps[ep_id]
            if not isinstance(ep, dict):
                raise GateValidationError(f"Endpoint {pid}.{ep_id} must be a mapping")
            path = str(ep.get("path", ""))
            if not path.startswith("/"):
                raise GateValidationError(f"Endpoint {pid}.{ep_id} path must start with `/`")
            method = str(ep.get("method", "POST")).upper()
            if method not in {"GET", "POST"}:
                raise GateValidationError(f"Endpoint {pid}.{ep_id} unsupported method {method!r}")
            schema_ref = ep.get("schema_ref")
            if archetype == "telemetry_sink" and not schema_ref:
                raise GateValidationError(
                    f"Endpoint {pid}.{ep_id} (telemetry_sink) requires `schema_ref`"
                )
            async_job = bool(ep.get("async_job", False))
            if async_job and not async_poll_path:
                raise GateValidationError(
                    f"Provider {pid!r} requires `async_poll_path` "
                    f"when endpoint {ep_id!r} sets async_job"
                )
            eps.append(
                ValidatedEndpoint(
                    endpoint_id=ep_id,
                    path=path,
                    method=method,
                    envelope_kind=str(ep.get("envelope_kind", preset.envelope_kind)),
                    schema_ref=str(schema_ref) if schema_ref else None,
                    async_job=async_job,
                    supports_spool=bool(ep.get("supports_spool", preset.supports_spool)),
                )
            )

        validated.append(
            ValidatedProvider(
                provider_id=pid,
                archetype=archetype,
                base_url=base_url.rstrip("/"),
                auth_mode=str(spec.get("auth_mode", preset.auth_mode)),
                envelope_kind=str(spec.get("envelope_kind", preset.envelope_kind)),
                requests_per_second=rps,
                burst_capacity=burst,
                max_retries=max_retries,
                default_timeout=timeout,
                async_poll_path=str(async_poll_path) if async_poll_path else None,
                docs_url=str(spec["docs_url"]) if spec.get("docs_url") else None,
                endpoints=tuple(eps),
            )
        )
    return tuple(validated)


def load_raw_yaml(rules_path: Path) -> dict[str, Any]:
    """Load raw YAML mapping for non-destructive CLI updates."""
    if not rules_path.is_file():
        return {"providers": {}}
    data = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    return dict(data) if isinstance(data, dict) else {"providers": {}}
