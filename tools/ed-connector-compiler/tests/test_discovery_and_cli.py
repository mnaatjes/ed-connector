"""Tests for minimal-seed discovery and RFC 0031 CLI behavior (RFC 0003)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from ed_connector_compiler.cli import main
from ed_connector_compiler.discovery import (
    DiscoveryError,
    extract_from_spec,
    merge_providers_yaml,
    normalize_endpoint_id,
)
from ed_connector_compiler.presets import ARCHETYPE_PRESETS


def test_archetype_presets_cover_all_five_archetypes() -> None:
    expected = {"telemetry_sink", "rpc_gateway", "async_job_rest", "query_rest", "oauth2_rest"}
    assert set(ARCHETYPE_PRESETS) == expected


def test_normalize_endpoint_id_prefers_operation_id() -> None:
    assert normalize_endpoint_id("GET", "/api/v1/system/{id}", "getSystemInfo") == "get_system_info"
    assert (
        normalize_endpoint_id("POST", "/api/v1/route/plotter", None) == "post_api_v1_route_plotter"
    )


def test_extract_from_openapi_spec(tmp_path: Path) -> None:
    spec_path = tmp_path / "openapi.json"
    spec_path.write_text(
        json.dumps(
            {
                "openapi": "3.0.3",
                "servers": [{"url": "https://spansh.co.uk/api"}],
                "paths": {
                    "/route": {
                        "post": {"operationId": "plotRoute"},
                    },
                    "/results/{job}": {
                        "get": {"operationId": "getJobResult"},
                    },
                },
            }
        ),
        encoding="utf-8",
    )

    extracted = extract_from_spec(
        provider_id="spansh",
        archetype="async_job_rest",
        spec_ref=str(spec_path),
    )
    spansh = extracted["spansh"]
    assert spansh["base_url"] == "https://spansh.co.uk/api"
    assert spansh["async_poll_path"] == "/results/{job_id}"
    assert sorted(spansh["endpoints"]) == ["get_job_result", "plot_route"]
    assert spansh["endpoints"]["plot_route"]["path"] == "/route"
    assert spansh["endpoints"]["plot_route"]["method"] == "POST"
    assert spansh["endpoints"]["plot_route"]["async_job"] is True


def test_extract_from_json_schema_telemetry_sink(tmp_path: Path) -> None:
    schema_path = tmp_path / "journal.json"
    schema_path.write_text(
        json.dumps(
            {
                "$schema": "https://json-schema.org/draft-04/schema#",
                "id": "https://eddn.edcd.io/schemas/journal/1",
                "type": "object",
            }
        ),
        encoding="utf-8",
    )

    extracted = extract_from_spec(
        provider_id="eddn",
        archetype="telemetry_sink",
        spec_ref=str(schema_path),
        base_url_override="https://eddn.edcd.io:4430",
    )
    eddn = extracted["eddn"]
    assert eddn["base_url"] == "https://eddn.edcd.io:4430"
    assert "journal" in eddn["endpoints"]
    ep = eddn["endpoints"]["journal"]
    assert ep["path"] == "/upload/"
    assert ep["method"] == "POST"
    assert ep["supports_spool"] is True
    assert ep["schema_ref"] == "https://eddn.edcd.io/schemas/journal/1"


def test_extract_from_spec_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(DiscoveryError):
        extract_from_spec(
            provider_id="spansh",
            archetype="async_job_rest",
            spec_ref=str(tmp_path / "missing.json"),
        )


def test_merge_providers_yaml_preserves_existing_overrides() -> None:
    existing = {
        "providers": {
            "eddn": {
                "archetype": "telemetry_sink",
                "base_url": "https://eddn.edcd.io:4430",
                "requests_per_second": 5.0,
                "endpoints": {
                    "journal": {
                        "path": "/custom/",
                        "method": "POST",
                        "envelope_kind": "eddn_v1",
                        "supports_spool": True,
                        "schema_ref": "https://eddn.edcd.io/schemas/journal/1",
                    }
                },
            }
        }
    }
    incoming = {
        "eddn": {
            "archetype": "telemetry_sink",
            "base_url": "https://eddn.edcd.io:4430",
            "requests_per_second": 2.0,
            "endpoints": {
                "journal": {
                    "path": "/upload/",
                    "method": "POST",
                    "envelope_kind": "eddn_v1",
                    "supports_spool": True,
                    "schema_ref": "https://eddn.edcd.io/schemas/journal/1",
                },
                "commodity": {
                    "path": "/upload/",
                    "method": "POST",
                    "envelope_kind": "eddn_v1",
                    "supports_spool": True,
                    "schema_ref": "https://eddn.edcd.io/schemas/commodity/3",
                },
            },
        }
    }

    merged = merge_providers_yaml(existing, incoming)
    eddn = merged["providers"]["eddn"]
    assert eddn["requests_per_second"] == 5.0
    assert eddn["endpoints"]["journal"]["path"] == "/custom/"
    assert "commodity" in eddn["endpoints"]


def test_cli_version_and_json_status(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rules_dir = tmp_path / "rules"
    rules_dir.mkdir(parents=True)
    (rules_dir / "providers.yaml").write_text("providers: {}\n", encoding="utf-8")

    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "ed-connector-compile" in capsys.readouterr().out

    rc = main(["--repo-root", str(tmp_path), "--json", "status"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["in_sync"] is False
    assert payload["providers"] == 0


def test_cli_add_provider_dry_run_and_write(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rules_dir = tmp_path / "rules"
    rules_dir.mkdir(parents=True)
    rules_file = rules_dir / "providers.yaml"
    rules_file.write_text("providers: {}\n", encoding="utf-8")

    rc_dry = main(
        [
            "--repo-root",
            str(tmp_path),
            "--json",
            "add-provider",
            "--provider",
            "inara",
            "--archetype",
            "rpc_gateway",
            "--base-url",
            "https://inara.cz",
            "--rps",
            "0.5",
            "--dry-run",
        ]
    )
    assert rc_dry == 0
    assert yaml.safe_load(rules_file.read_text(encoding="utf-8")) == {"providers": {}}

    capsys.readouterr()
    rc_write = main(
        [
            "--repo-root",
            str(tmp_path),
            "add-provider",
            "--provider",
            "inara",
            "--archetype",
            "rpc_gateway",
            "--base-url",
            "https://inara.cz",
            "--rps",
            "0.5",
        ]
    )
    assert rc_write == 0
    rc_ep = main(
        [
            "--repo-root",
            str(tmp_path),
            "add-endpoint",
            "--provider",
            "inara",
            "--endpoint",
            "inapi_v1",
            "--path",
            "/inapi/v1/",
            "--method",
            "POST",
        ]
    )
    assert rc_ep == 0

    data = yaml.safe_load(rules_file.read_text(encoding="utf-8"))
    assert data["providers"]["inara"]["archetype"] == "rpc_gateway"
    assert data["providers"]["inara"]["endpoints"]["inapi_v1"]["path"] == "/inapi/v1/"
