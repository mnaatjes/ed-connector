"""Tests for v0.2.0 per-provider client pool, AsyncEdConnector, and OAuth2 refresh."""

from __future__ import annotations

import asyncio

from ed_connector import (
    DEFAULT_PROVIDER_POLICIES,
    OAuthRefreshCredentialAdapter,
    ProviderId,
    create_async_connector,
)
from ed_connector.adapters.driven.fleet_adapters import EdTransportAdapter
from tests.doubles.fake_connector_ports import (
    FakeAsyncRemoteTransportAdapter,
    FakeCredentialStoreAdapter,
)


def test_per_provider_client_pool_uses_distinct_rate_limits() -> None:
    adapter = EdTransportAdapter()
    eddn_client = adapter._client_for("eddn")
    inara_client = adapter._client_for("inara")
    assert eddn_client is not inara_client
    assert (
        eddn_client.rate_limit_config.requests_per_second
        == DEFAULT_PROVIDER_POLICIES[ProviderId.EDDN].requests_per_second
    )
    assert (
        inara_client.rate_limit_config.requests_per_second
        == DEFAULT_PROVIDER_POLICIES[ProviderId.INARA].requests_per_second
    )


def test_oauth_refresh_credential_adapter(monkeypatch) -> None:
    monkeypatch.setenv("ED_CAPI_TOKEN", "old-tok")
    monkeypatch.setenv("ED_CAPI_REFRESH_TOKEN", "ref-123")
    seen: list[tuple[str, str]] = []

    def _refresh(provider: str, refresh_token: str) -> str:
        seen.append((provider, refresh_token))
        return "new-tok"

    creds = OAuthRefreshCredentialAdapter(refresh_callback=_refresh)
    assert creds.get_credentials("capi")["bearer_token"] == "old-tok"
    refreshed = creds.refresh_credentials("capi")
    assert refreshed["bearer_token"] == "new-tok"
    assert creds.get_credentials("capi")["bearer_token"] == "new-tok"
    assert seen == [("capi", "ref-123")]


def test_async_connector_dispatch_query_and_aclose() -> None:
    fake_http = FakeAsyncRemoteTransportAdapter(
        responses=[
            {"status_code": 200},
            {"job": "async-job-1"},
            {"status": "ok", "result": {"system": "Sol"}},
        ]
    )
    creds = FakeCredentialStoreAdapter({"eddn": {"uploader_id": "cmdr-async"}})

    async def _run() -> None:
        async with create_async_connector(
            transport=fake_http,
            credentials=creds,
            validate_contracts=True,
        ) as connector:
            await connector.dispatch_async(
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
            res = await connector.query_async(
                "spansh",
                "post_route_response",
                path="/route",
                json={"from": "Sol"},
            )
            assert res["status"] == "ok"
            assert await connector.drain_spool_async(batch_size=10, provider="eddn") == 0

    asyncio.run(_run())
    assert fake_http.closed is True
    assert fake_http.calls[0]["provider"] == "eddn"
    assert fake_http.calls[1]["provider"] == "spansh"
