"""Driven adapters wrapping ed-translator, ed-transport, env credentials, and validation."""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

from ed_translator import EdTranslator, create_translator  # type: ignore[import-untyped]
from ed_transport import TransportClient, create_transport_client  # type: ignore[import-untyped]

from ...core.domain.exceptions import ConnectorValidationError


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
    """Driven adapter delegating HTTP dispatch and spooling to `ed-transport`."""

    def __init__(self, client: TransportClient | None = None) -> None:
        self._client = client or create_transport_client(
            default_headers={"User-Agent": "ed-connector/0.1.0"}
        )

    def get(
        self,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        resp = self._client.get(url, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    def post(
        self,
        url: str,
        *,
        json: Any = None,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | None = None,
        timeout: float | None = None,
        buffered: bool = False,
    ) -> dict[str, Any]:
        if buffered:
            ok = self._client.send_buffered(
                url=url,
                method="POST",
                json=json,
                headers=headers,
                params=params,
                timeout=timeout,
            )
            return {"buffered_or_sent": ok}
        resp = self._client.post(url, json=json, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        if not resp.body or not resp.body.strip():
            return {"status_code": resp.status_code}
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    def drain_spool(self, batch_size: int = 50) -> int:
        return self._client.drain_spool(batch_size=batch_size)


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
        elif prov == "edsm":
            if api_key := os.environ.get("ED_EDSM_API_KEY"):
                creds["api_key"] = api_key
        return creds


class NoopSchemaValidatorAdapter:
    """Default zero-overhead production validator (no-op)."""

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: Mapping[str, Any],
    ) -> None:
        return None


class EnvelopeContractValidatorAdapter:
    """Validates assembled wire envelopes against provider structural contracts."""

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: Mapping[str, Any],
    ) -> None:
        if provider == "eddn" and endpoint == "journal":
            for key in ("$schemaRef", "header", "message"):
                if key not in payload:
                    raise ConnectorValidationError(f"EDDN envelope missing required key {key!r}")
        elif provider == "inara" and endpoint == "inapi_v1":
            if "header" not in payload or not isinstance(payload.get("events"), list):
                raise ConnectorValidationError("Inara envelope requires 'header' and 'events' list")
