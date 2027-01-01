"""Wheel isolation invariant tests (RFC 0035 / UV-12, UV-13)."""

from __future__ import annotations

import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_pyproject_wheel_packages_strictly_scoped_to_src() -> None:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    wheel_packages = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"]
    assert wheel_packages == ["src/ed_connector"]
    for forbidden in ("tools", "rules", "schemas", "tests", "docs", "scripts"):
        assert forbidden not in wheel_packages
