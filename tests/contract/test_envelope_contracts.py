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
