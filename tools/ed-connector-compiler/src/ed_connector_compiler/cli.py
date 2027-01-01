"""RFC 0031-compliant CLI entrypoint for ed-connector-compile (RFC 0002 / RFC 0003)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

from . import __version__
from .discovery import (
    DiscoveryError,
    build_endpoint_entry,
    build_provider_entry,
    extract_from_spec,
    merge_providers_yaml,
)
from .gate import GateValidationError, load_and_validate, load_raw_yaml
from .presets import ARCHETYPE_PRESETS
from .synthesizer import check_artifacts, write_artifacts

RULES_REL = Path("rules/providers.yaml")


def _find_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _emit(payload: dict[str, Any], text: str, *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(text)


def _prompt(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default is not None else ""
    val = input(f"{label}{suffix}: ").strip()
    return val if val else (default or "")


def _cmd_import_spec(args: argparse.Namespace, repo_root: Path) -> int:
    rules_path = repo_root / RULES_REL
    existing = load_raw_yaml(rules_path)
    incoming = extract_from_spec(
        provider_id=args.provider,
        archetype=args.archetype,
        spec_ref=args.spec,
        endpoint_id=args.endpoint,
        base_url_override=args.base_url,
    )
    merged = merge_providers_yaml(existing, incoming)
    ep_count = len(incoming[args.provider].get("endpoints", {}))
    if not args.dry_run:
        rules_path.parent.mkdir(parents=True, exist_ok=True)
        rules_path.write_text(yaml.safe_dump(merged, sort_keys=False), encoding="utf-8")
    _emit(
        {
            "ok": True,
            "provider": args.provider,
            "endpoints_imported": ep_count,
            "dry_run": args.dry_run,
            "rules_path": str(RULES_REL),
        },
        f"[OK] Imported {ep_count} endpoint(s) for `{args.provider}` "
        f"(dry_run={args.dry_run}) -> {RULES_REL}",
        as_json=args.json,
    )
    return 0


def _cmd_add_provider(args: argparse.Namespace, repo_root: Path) -> int:
    rules_path = repo_root / RULES_REL
    existing = load_raw_yaml(rules_path)
    interactive = not (args.provider and args.archetype and args.base_url)
    provider_id = args.provider or _prompt("Provider ID (e.g. inara)")
    archetype = args.archetype or _prompt(f"Archetype ({', '.join(sorted(ARCHETYPE_PRESETS))})")
    base_url = args.base_url or _prompt("Base URL (e.g. https://inara.cz)")
    docs_url = (
        args.docs_url
        if args.docs_url is not None
        else (_prompt("Docs URL (optional)", "") if interactive else "")
    )
    preset = ARCHETYPE_PRESETS.get(archetype)
    default_rps = str(preset.requests_per_second) if preset else "1.0"
    rps = args.rps if args.rps is not None else float(_prompt("Requests/sec", default_rps))

    entry = build_provider_entry(
        archetype=archetype,
        base_url=base_url,
        docs_url=docs_url or None,
        rps=rps,
        burst=args.burst,
    )
    merged = merge_providers_yaml(existing, {provider_id: entry})
    if not args.dry_run:
        rules_path.parent.mkdir(parents=True, exist_ok=True)
        rules_path.write_text(yaml.safe_dump(merged, sort_keys=False), encoding="utf-8")
    _emit(
        {
            "ok": True,
            "provider": provider_id,
            "archetype": archetype,
            "dry_run": args.dry_run,
        },
        f"[OK] Added provider `{provider_id}` (archetype={archetype}, dry_run={args.dry_run})",
        as_json=args.json,
    )
    return 0


def _cmd_add_endpoint(args: argparse.Namespace, repo_root: Path) -> int:
    rules_path = repo_root / RULES_REL
    existing = load_raw_yaml(rules_path)
    providers = existing.get("providers", {})
    provider_id = args.provider or _prompt("Existing provider ID")
    if provider_id not in providers:
        raise DiscoveryError(
            f"Provider {provider_id!r} not found in {RULES_REL}; run `add-provider` first."
        )
    archetype = str(providers[provider_id].get("archetype", ""))
    endpoint_id = args.endpoint or _prompt("Endpoint ID (e.g. inapi_v1)")
    path = args.path or _prompt("Endpoint path (e.g. /inapi/v1/)")
    method = args.method or _prompt("HTTP method (GET/POST)", "POST")
    schema_ref = args.schema_ref
    if archetype == "telemetry_sink" and not schema_ref:
        schema_ref = _prompt("JSON Schema $schemaRef URL")

    ep_entry = build_endpoint_entry(
        archetype=archetype,
        path=path,
        method=method,
        schema_ref=schema_ref,
    )
    merged = merge_providers_yaml(
        existing,
        {provider_id: {"endpoints": {endpoint_id: ep_entry}}},
    )
    if not args.dry_run:
        rules_path.write_text(yaml.safe_dump(merged, sort_keys=False), encoding="utf-8")
    _emit(
        {
            "ok": True,
            "provider": provider_id,
            "endpoint": endpoint_id,
            "archetype": archetype,
            "dry_run": args.dry_run,
        },
        f"[OK] Added endpoint `{provider_id}.{endpoint_id}` "
        f"(inherited archetype={archetype}, dry_run={args.dry_run})",
        as_json=args.json,
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Construct the RFC 0031-compliant CLI parser."""
    parser = argparse.ArgumentParser(
        prog="ed-connector-compile",
        description="Minimal-seed provider discovery & Spec-Driven compiler for ed-connector.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Override repository root directory.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    imp = sub.add_parser(
        "import-spec",
        help="Extract base_url & endpoints from OpenAPI/JSON Schema.",
    )
    imp.add_argument("--provider", required=True)
    imp.add_argument("--archetype", required=True, choices=sorted(ARCHETYPE_PRESETS))
    imp.add_argument("--spec", required=True, help="Local file path or URL to OpenAPI/JSON Schema.")
    imp.add_argument("--endpoint", default=None)
    imp.add_argument("--base-url", default=None)
    imp.add_argument("--dry-run", action="store_true")

    ap = sub.add_parser("add-provider", help="Guided/flag-driven provider onboarding.")
    ap.add_argument("--provider", default=None)
    ap.add_argument("--archetype", default=None, choices=sorted(ARCHETYPE_PRESETS))
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--docs-url", default=None)
    ap.add_argument("--rps", type=float, default=None)
    ap.add_argument("--burst", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")

    ae = sub.add_parser("add-endpoint", help="Add endpoint inheriting parent provider archetype.")
    ae.add_argument("--provider", default=None)
    ae.add_argument("--endpoint", default=None)
    ae.add_argument("--path", default=None)
    ae.add_argument("--method", default=None)
    ae.add_argument("--schema-ref", default=None)
    ae.add_argument("--dry-run", action="store_true")

    sub.add_parser("build", help="Compile rules/providers.yaml into _generated/providers.py.")
    sub.add_parser("check", help="Offline read-only drift check.")
    sub.add_parser("status", help="Show compiled provider and endpoint counts.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for ed-connector-compile."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        repo_root = args.repo_root or _find_repo_root()
        if args.command == "import-spec":
            return _cmd_import_spec(args, repo_root)
        if args.command == "add-provider":
            return _cmd_add_provider(args, repo_root)
        if args.command == "add-endpoint":
            return _cmd_add_endpoint(args, repo_root)

        providers = load_and_validate(repo_root / RULES_REL)
        ep_total = sum(len(p.endpoints) for p in providers)
        if args.command == "build":
            written = write_artifacts(repo_root, providers)
            _emit(
                {"ok": True, "providers": len(providers), "endpoints": ep_total},
                f"[BUILD PASS] providers={len(providers)} endpoints={ep_total} "
                f"files={len(written)}",
                as_json=args.json,
            )
            return 0
        if args.command == "check":
            drift = check_artifacts(repo_root, providers)
            if drift:
                _emit(
                    {"ok": False, "drift": drift},
                    f"[CHECK FAIL] Drift detected in: {', '.join(drift)}",
                    as_json=args.json,
                )
                return 1
            _emit(
                {"ok": True, "providers": len(providers), "endpoints": ep_total},
                f"[CHECK PASS] ed-connector-compiler in sync "
                f"(providers={len(providers)}, endpoints={ep_total})",
                as_json=args.json,
            )
            return 0
        if args.command == "status":
            drift = check_artifacts(repo_root, providers)
            _emit(
                {"providers": len(providers), "endpoints": ep_total, "in_sync": not drift},
                f"providers={len(providers)} endpoints={ep_total} in_sync={not drift}",
                as_json=args.json,
            )
            return 0
    except KeyboardInterrupt:
        return 130
    except (DiscoveryError, GateValidationError) as exc:
        print(f"[ERR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
