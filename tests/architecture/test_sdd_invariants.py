"""Spec-Driven Development enforcement invariant tests (RFC 0039)."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_sdd_required_directories_and_rules_exist() -> None:
    rules_path = REPO_ROOT / "rules" / "providers.yaml"
    assert rules_path.is_file(), "rules/providers.yaml must exist"
    data = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict) and isinstance(data.get("providers"), dict)
    assert (REPO_ROOT / "tools" / "ed-connector-compiler" / "pyproject.toml").is_file()
    assert (REPO_ROOT / "tools" / "ed-connector-compiler" / "tests").is_dir()
