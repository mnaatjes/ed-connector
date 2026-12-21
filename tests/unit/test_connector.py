"""Unit and contract tests for EdConnector orchestration, envelopes, and polling."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from ed_connector import (
    ConnectorTimeoutError,
    ProviderId,
    UnknownProviderError,
    create_connector,
)


class _FakeTransport:
    def __init__(self, responses: list[dict[str, Any]] | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._responses = list(responses or [{"status_code": 200}])
        self.drained = 0

    def get(
        self,
        url: str,
        *,
        provider: str = "",
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "method": "GET",
                "provider": provider,
                "url": url,
                "headers": headers,
                "params": params,
            }
        )
        return self._responses.pop(0) if len(self._responses) > 1 else self._responses[0]

    def post(
        self,
        url: str,
        *,
        provider: str = "",
        json: Any = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        timeout: float | None = None,
        buffered: bool = False,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "method": "POST",
                "provider": provider,
                "url": url,
                "json": json,
                "headers": headers,
                "buffered": buffered,
            }
        )
        return self._responses.pop(0) if len(self._responses) > 1 else self._responses[0]

    def drain_spool(self, batch_size: int = 50, *, provider: str | None = None) -> int:
        self.drained = batch_size
        return 3


class _FakeCreds:
    def __init__(self, data: dict[str, dict[str, str]] | None = None) -> None:
        self._data = data or {}

    def get_credentials(self, provider: str) -> dict[str, str]:
        return dict(self._data.get(provider, {}))

    def refresh_credentials(self, provider: str) -> dict[str, str]:
        return self.get_credentials(provider)


def test_eddn_dispatch_translates_wraps_and_validates() -> None:
    transport = _FakeTransport()
    connector = create_connector(
        transport=transport,
        credentials=_FakeCreds({"eddn": {"uploader_id": "cmdr-1"}}),
        validate_contracts=True,
    )
    assert ProviderId.EDDN in connector.supported_providers()

    connector.dispatch(
        {
            "event": "FSDJump",
            "timestamp": "2026-12-21T18:00:00+00:00",
            "StarSystem": "Sol",
            "StarPos": [0, 0, 0],
        },
        "eddn",
        "journal",
        validate=True,
    )
    assert len(transport.calls) == 1
    sent = transport.calls[0]["json"]
    assert sent["$schemaRef"].startswith("https://eddn.edcd.io/schemas/journal/")
    assert sent["header"]["uploaderID"] == "cmdr-1"
    assert sent["message"]["StarSystem"] == "Sol"


def test_inara_dispatch_and_spool_drain() -> None:
    transport = _FakeTransport()
    connector = create_connector(
        transport=transport,
        credentials=_FakeCreds({"inara": {"api_key": "k123", "commander_name": "Jameson"}}),
        validate_contracts=True,
    )
    connector.dispatch(
        {
            "eventName": "setCommanderRank",
            "eventTimestamp": "2026-12-21T18:00:00Z",
            "eventData": {"rankName": "combat"},
        },
        "inara",
        "inapi_v1",
        buffered=True,
        validate=True,
    )
    assert transport.calls[0]["buffered"] is True
    assert transport.calls[0]["json"]["header"]["APIkey"] == "k123"
    assert connector.drain_spool(batch_size=25) == 3
    assert transport.drained == 25


def test_spansh_query_async_polling_and_timeout() -> None:
    transport = _FakeTransport(
        responses=[
            {"job": "job-42"},
            {"status": "queued"},
            {"status": "ok", "result": {"system": "Sol"}},
        ]
    )
    connector = create_connector(transport=transport, credentials=_FakeCreds())
    res = connector.query("spansh", "post_route_response", path="/route", json={"from": "Sol"})
    assert res["status"] == "ok"
    assert len(transport.calls) == 3

    # Timeout when job stays queued forever
    stuck = _FakeTransport(responses=[{"job": "stuck-1"}, {"status": "queued"}])
    connector_stuck = create_connector(transport=stuck, credentials=_FakeCreds())
    with pytest.raises(ConnectorTimeoutError, match="stuck-1"):
        connector_stuck.query("spansh", "post_route_response", path="/route", json={"from": "Sol"})


def test_unknown_provider_raises() -> None:
    connector = create_connector(transport=_FakeTransport(), credentials=_FakeCreds())
    with pytest.raises(UnknownProviderError):
        connector.dispatch({}, "nonexistent", "ep")
