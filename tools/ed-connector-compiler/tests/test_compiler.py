"""Tests for validation gate, deterministic synthesis, and RFC 0031 CLI (RFC 0002)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from ed_connector_compiler.cli import main
from ed_connector_compiler.gate import GateValidationError, load_and_validate
from ed_connector_compiler.synthesizer import check_artifacts, write_artifacts


def _write_sample_rules(repo_root: Path) -> Path:
    rules_dir = repo_root / "rules"
    rules_dir.mkdir(parents=True, exist_ok=True)
    rules_path = rules_dir / "providers.yaml"
    rules_path.write_text(
        yaml.safe_dump(
            {
                "providers": {
                    "eddn": {
                        "archetype": "telemetry_sink",
                        "base_url": "https://eddn.edcd.io:4430/upload/",
                        "requests_per_second": 2.0,
                        "burst_capacity": 5,
                        "max_retries": 3,
                        "default_timeout": 30.0,
                        "endpoints": {
                            "journal": {
                                "path": "/upload/",
                                "method": "POST",
                                "schema_ref": "https://eddn.edcd.io/schemas/journal/1",
                                "supports_spool": True,
                            }
                        },
                    }
                }
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    return rules_path


def test_gate_rejects_telemetry_sink_without_schema_ref(tmp_path: Path) -> None:
    rules_dir = tmp_path / "rules"
    rules_dir.mkdir(parents=True)
    rules_path = rules_dir / "providers.yaml"
    rules_path.write_text(
        yaml.safe_dump(
            {
                "providers": {
                    "eddn": {
                        "archetype": "telemetry_sink",
                        "base_url": "https://eddn.edcd.io:4430/upload/",
                        "endpoints": {"journal": {"path": "/upload/", "method": "POST"}},
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(GateValidationError, match="schema_ref"):
        load_and_validate(rules_path)


def test_synthesizer_build_and_check_drift_detection(tmp_path: Path) -> None:
    rules_path = _write_sample_rules(tmp_path)
    providers = load_and_validate(rules_path)

    written = write_artifacts(tmp_path, providers)
    assert len(written) == 3
    assert check_artifacts(tmp_path, providers) == []

    gen_file = tmp_path / "src" / "ed_connector" / "_generated" / "providers.py"
    gen_file.write_text(gen_file.read_text(encoding="utf-8") + "\n# drift\n", encoding="utf-8")

    drifted = check_artifacts(tmp_path, providers)
    assert len(drifted) == 1
    assert main(["--repo-root", str(tmp_path), "check"]) == 1
    assert main(["--repo-root", str(tmp_path), "build"]) == 0
    assert main(["--repo-root", str(tmp_path), "check"]) == 0


def test_cli_version_and_json_status(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_sample_rules(tmp_path)

    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "ed-connector-compile" in capsys.readouterr().out

    rc = main(["--repo-root", str(tmp_path), "--json", "status"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["providers"] == 1
    assert payload["endpoints"] == 1
    assert payload["in_sync"] is False
