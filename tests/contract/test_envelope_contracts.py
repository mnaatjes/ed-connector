"""Contract tests exercising JsonSchemaValidatorAdapter against Draft-07 schemas."""

from __future__ import annotations

import pytest

from ed_connector import (
    ConnectorValidationError,
    JsonSchemaValidatorAdapter,
    create_connector,
)
from tests.doubles.fake_connector_ports import (
    FakeCredentialStoreAdapter,
    FakeRemoteTransportAdapter,
)

EDDN_MINIMAL_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "required": ["$schemaRef", "header", "message"],
    "properties": {
        "$schemaRef": {"type": "string"},
        "header": {
            "type": "object",
            "required": ["uploaderID", "softwareName", "softwareVersion"],
        },
        "message": {
            "type": "object",
            "required": ["event", "timestamp", "StarSystem", "StarPos"],
        },
    },
}


def test_jsonschema_validator_passes_valid_eddn_envelope() -> None:
    validator = JsonSchemaValidatorAdapter(schemas={("eddn", "journal"): EDDN_MINIMAL_SCHEMA})
    transport = FakeRemoteTransportAdapter()
    connector = create_connector(
        transport=transport,
        credentials=FakeCredentialStoreAdapter({"eddn": {"uploader_id": "cmdr-1"}}),
        validator=validator,
    )
    connector.dispatch(
        {
            "event": "FSDJump",
            "timestamp": "2026-12-21T18:00:00Z",
            "StarSystem": "Sol",
            "StarPos": [0, 0, 0],
        },
        "eddn",
        "journal",
        validate=True,
    )
    assert len(transport.calls) == 1


def test_jsonschema_validator_rejects_invalid_envelope() -> None:
    validator = JsonSchemaValidatorAdapter(schemas={("eddn", "journal"): EDDN_MINIMAL_SCHEMA})
    with pytest.raises(ConnectorValidationError, match="Schema validation failed"):
        validator.validate_payload("eddn", "journal", {"header": {}})


@pytest.mark.parametrize(
    ("endpoint", "expected_schema_ref"),
    [
        ("journal", "https://eddn.edcd.io/schemas/journal/1"),
        ("commodity", "https://eddn.edcd.io/schemas/commodity/3"),
        ("outfitting", "https://eddn.edcd.io/schemas/outfitting/2"),
        ("shipyard", "https://eddn.edcd.io/schemas/shipyard/2"),
        ("navroute", "https://eddn.edcd.io/schemas/navroute/1"),
        ("fssdiscoveryscan", "https://eddn.edcd.io/schemas/fssdiscoveryscan/1"),
        ("fssbodysignals", "https://eddn.edcd.io/schemas/fssbodysignals/1"),
    ],
)
def test_extended_eddn_envelopes_use_generated_schema_refs(
    endpoint: str, expected_schema_ref: str
) -> None:
    from ed_connector._generated.providers import ProviderId
    from ed_connector.core.domain.envelope import EnvelopeBuilder

    envelope = EnvelopeBuilder().build_outbound(
        ProviderId.EDDN,
        endpoint,
        {"event": "Test"},
        credentials={"uploader_id": "cmdr-1"},
    )
    assert envelope["$schemaRef"] == expected_schema_ref
    assert envelope["header"]["uploaderID"] == "cmdr-1"
    assert envelope["message"] == {"event": "Test"}


@pytest.mark.parametrize(
    ("provider", "endpoint", "expected_path"),
    [
        ("edsm", "api_v1", "/api-v1/system"),
        ("edsm", "api_commander_v1_get_ranks", "/api-commander-v1/get-ranks"),
        ("edsm", "api_logs_v1_get_logs", "/api-logs-v1/get-logs"),
        ("capi", "profile", "/profile"),
        ("capi", "market", "/market"),
        ("capi", "shipyard", "/shipyard"),
        ("capi", "fleetcarrier", "/fleetcarrier"),
    ],
)
def test_extended_edsm_and_capi_endpoint_specs_compiled(
    provider: str, endpoint: str, expected_path: str
) -> None:
    from ed_connector._generated.providers import ENDPOINT_SPECS

    spec = ENDPOINT_SPECS[(provider, endpoint)]
    assert spec.path == expected_path
    assert spec.method == "GET"
