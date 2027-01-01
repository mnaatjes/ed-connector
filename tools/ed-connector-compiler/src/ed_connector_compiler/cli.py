"""RFC 0031-compliant CLI entrypoint for ed-connector-compile (RFC 0002)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .gate import GateValidationError, load_and_validate
from .synthesizer import check_artifacts, write_artifacts

RULES_REL = Path("rules/providers.yaml")


def _find_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _emit(payload: dict[str, Any], text: str, *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(text)


def build_parser() -> argparse.ArgumentParser:
    """Construct RFC 0031 CLI parser."""
    parser = argparse.ArgumentParser(
        prog="ed-connector-compile",
        description="Spec-Driven provider & endpoint compiler for ed-connector.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Override repository root (defaults to ed-connector repo root).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="Validate rules/providers.yaml and emit _generated/ artifacts.")
    sub.add_parser("check", help="Verify _generated/ artifacts match rules/providers.yaml.")
    sub.add_parser("status", help="Show provider/endpoint counts and artifact sync status.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)
    repo_root = (args.repo_root or _find_repo_root()).resolve()
    rules_path = repo_root / RULES_REL

    try:
        providers = load_and_validate(rules_path)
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
                f"ed-connector-compile: providers={len(providers)} endpoints={ep_total} "
                f"in_sync={not drift}",
                as_json=args.json,
            )
            return 0
    except GateValidationError as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
        else:
            print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
