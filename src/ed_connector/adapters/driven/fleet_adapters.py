"""Driven adapters wrapping ed-translator, ed-transport, env credentials, and validation."""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import Any

from ed_translator import EdTranslator, create_translator  # type: ignore[import-untyped]
from ed_transport import (  # type: ignore[import-untyped]
    AsyncTransportClient,
    RateLimitConfig,
    RetryConfig,
    TransportClient,
    create_async_transport_client,
    create_transport_client,
)

from ...core.domain.exceptions import ConnectorValidationError
from ...core.domain.provider import DEFAULT_PROVIDER_POLICIES, ProviderId


class EdTranslatorAdapter:
    """Driven adapter delegating schema translation to `ed-translator`."""

    def __init__(self, translator: EdTranslator | None = None) -> None:
        self._translator = translator or create_translator()

    def to_vendor(self, source: Any, provider: str, endpoint: str) -> dict[str, Any]:
        result: dict[str, Any] = self._translator.to_vendor(source, provider, endpoint)
        return result

    def from_vendor(self, payload: Any, provider: str, endpoint: str) -> dict[str, Any]:
        result: dict[str, Any] = self._translator.from_vendor(payload, provider, endpoint)
        return result


class EdTransportAdapter:
    """Synchronous driven adapter managing per-provider `TransportClient` instances."""

    def __init__(self, clients: Mapping[ProviderId, TransportClient] | None = None) -> None:
        self._clients: dict[ProviderId, TransportClient] = dict(clients) if clients else {}

    def _client_for(self, provider: str) -> TransportClient:
        pid = ProviderId(provider.lower()) if provider else ProviderId.SPANSH
        if pid not in self._clients:
            policy = DEFAULT_PROVIDER_POLICIES[pid]
            self._clients[pid] = create_transport_client(
                rate_limit_config=RateLimitConfig(
                    requests_per_second=policy.requests_per_second,
                    burst_capacity=policy.burst_capacity,
                ),
                retry_config=RetryConfig(max_retries=policy.max_retries),
                default_timeout=policy.default_timeout,
                default_headers={"User-Agent": "ed-connector/0.2.0"},
            )
        return self._clients[pid]

    def get(
        self,
        url: str,
        *,
        provider: str = "",
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        resp = self._client_for(provider).get(url, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    def post(
        self,
        url: str,
        *,
        provider: str = "",
        json: Any = None,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
        buffered: bool = False,
    ) -> dict[str, Any]:
        client = self._client_for(provider)
        if buffered:
            ok = client.send_buffered(
                url=url,
                method="POST",
                json=json,
                headers=headers,
                params=params,
                timeout=timeout,
            )
            return {"buffered_or_sent": ok}
        resp = client.post(url, json=json, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        if not resp.body or not resp.body.strip():
            return {"status_code": resp.status_code}
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    def drain_spool(self, batch_size: int = 50, *, provider: str | None = None) -> int:
        if provider:
            return int(self._client_for(provider).drain_spool(batch_size=batch_size))
        return sum(int(c.drain_spool(batch_size=batch_size)) for c in self._clients.values())


class AsyncEdTransportAdapter:
    """Asynchronous driven adapter managing per-provider `AsyncTransportClient` instances."""

    def __init__(
        self,
        clients: Mapping[ProviderId, AsyncTransportClient] | None = None,
    ) -> None:
        self._clients: dict[ProviderId, AsyncTransportClient] = dict(clients) if clients else {}

    def _client_for(self, provider: str) -> AsyncTransportClient:
        pid = ProviderId(provider.lower()) if provider else ProviderId.SPANSH
        if pid not in self._clients:
            policy = DEFAULT_PROVIDER_POLICIES[pid]
            self._clients[pid] = create_async_transport_client(
                rate_limit_config=RateLimitConfig(
                    requests_per_second=policy.requests_per_second,
                    burst_capacity=policy.burst_capacity,
                ),
                retry_config=RetryConfig(max_retries=policy.max_retries),
                default_timeout=policy.default_timeout,
                default_headers={"User-Agent": "ed-connector/0.2.0"},
            )
        return self._clients[pid]

    async def get_async(
        self,
        url: str,
        *,
        provider: str = "",
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        resp = await self._client_for(provider).get_async(
            url, headers=headers, params=params, timeout=timeout
        )
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    async def post_async(
        self,
        url: str,
        *,
        provider: str = "",
        json: Any = None,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
        buffered: bool = False,
    ) -> dict[str, Any]:
        client = self._client_for(provider)
        if buffered:
            ok = await client.send_buffered_async(
                url=url,
                method="POST",
                json=json,
                headers=headers,
                params=params,
                timeout=timeout,
            )
            return {"buffered_or_sent": ok}
        resp = await client.post_async(
            url, json=json, headers=headers, params=params, timeout=timeout
        )
        resp.raise_for_status()
        if not resp.body or not resp.body.strip():
            return {"status_code": resp.status_code}
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    async def drain_spool_async(
        self,
        batch_size: int = 50,
        *,
        provider: str | None = None,
    ) -> int:
        if provider:
            return int(await self._client_for(provider).drain_spool_async(batch_size=batch_size))
        total = 0
        for client in self._clients.values():
            total += int(await client.drain_spool_async(batch_size=batch_size))
        return total

    async def aclose(self) -> None:
        for client in self._clients.values():
            await client.aclose()


class EnvCredentialStoreAdapter:
    """Reads provider credentials from environment variables without persisting secrets."""

    def get_credentials(self, provider: str) -> dict[str, str]:
        prov = provider.lower()
        creds: dict[str, str] = {}
        if prov == "eddn":
            if uploader := os.environ.get("ED_EDDN_UPLOADER_ID"):
                creds["uploader_id"] = uploader
        elif prov == "inara":
            if api_key := os.environ.get("ED_INARA_API_KEY"):
                creds["api_key"] = api_key
            if cmdr := os.environ.get("ED_INARA_COMMANDER"):
                creds["commander_name"] = cmdr
        elif prov == "capi":
            if token := os.environ.get("ED_CAPI_TOKEN"):
                creds["bearer_token"] = token
            if refresh := os.environ.get("ED_CAPI_REFRESH_TOKEN"):
                creds["refresh_token"] = refresh
        elif prov == "edsm":
            if api_key := os.environ.get("ED_EDSM_API_KEY"):
                creds["api_key"] = api_key
        return creds

    def refresh_credentials(self, provider: str) -> dict[str, str]:
        return self.get_credentials(provider)


class OAuthRefreshCredentialAdapter:
    """Credential adapter supporting pluggable OAuth2 bearer token refresh."""

    def __init__(
        self,
        *,
        base_store: EnvCredentialStoreAdapter | None = None,
        refresh_callback: Callable[[str, str], str] | None = None,
    ) -> None:
        self._base = base_store or EnvCredentialStoreAdapter()
        self._refresh_callback = refresh_callback
        self._cached_tokens: dict[str, str] = {}

    def get_credentials(self, provider: str) -> dict[str, str]:
        creds = self._base.get_credentials(provider)
        prov = provider.lower()
        if prov in self._cached_tokens:
            creds["bearer_token"] = self._cached_tokens[prov]
        return creds

    def refresh_credentials(self, provider: str) -> dict[str, str]:
        creds = self._base.get_credentials(provider)
        refresh_tok = creds.get("refresh_token")
        if self._refresh_callback is not None and refresh_tok:
            new_token = self._refresh_callback(provider.lower(), refresh_tok)
            self._cached_tokens[provider.lower()] = new_token
            creds["bearer_token"] = new_token
        return creds


class NoopSchemaValidatorAdapter:
    """Default zero-overhead production validator (no-op)."""

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: dict[str, Any],
    ) -> None:
        return None


class EnvelopeContractValidatorAdapter:
    """Validates assembled wire envelopes against provider structural contracts."""

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: dict[str, Any],
    ) -> None:
        if provider == "eddn" and endpoint == "journal":
            for key in ("$schemaRef", "header", "message"):
                if key not in payload:
                    raise ConnectorValidationError(f"EDDN envelope missing required key {key!r}")
        elif provider == "inara" and endpoint == "inapi_v1":
            if "header" not in payload or not isinstance(payload.get("events"), list):
                raise ConnectorValidationError("Inara envelope requires 'header' and 'events' list")
