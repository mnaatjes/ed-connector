"""In-memory test doubles for ed-connector driven ports (HEXA-TRUTH-27)."""

from __future__ import annotations

from typing import Any


class FakeTranslatorAdapter:
    """In-memory double for TranslatorPort."""

    def to_vendor(self, source: Any, provider: str, endpoint: str) -> dict[str, Any]:
        return dict(source) if isinstance(source, dict) else {"source": source}

    def from_vendor(self, payload: Any, provider: str, endpoint: str) -> dict[str, Any]:
        return dict(payload) if isinstance(payload, dict) else {"payload": payload}


class FakeRemoteTransportAdapter:
    """In-memory double for RemoteTransportPort."""

    def __init__(self, responses: list[dict[str, Any]] | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._responses = list(responses or [{"status_code": 200}])
        self.drained = 0

    def get(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        self.calls.append({"method": "GET", "url": url, "headers": headers, "params": params})
        return self._responses.pop(0) if len(self._responses) > 1 else self._responses[0]

    def post(
        self,
        url: str,
        *,
        json: Any = None,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
        buffered: bool = False,
    ) -> dict[str, Any]:
        self.calls.append(
            {"method": "POST", "url": url, "json": json, "headers": headers, "buffered": buffered}
        )
        return self._responses.pop(0) if len(self._responses) > 1 else self._responses[0]

    def drain_spool(self, batch_size: int = 50) -> int:
        self.drained = batch_size
        return 0


class FakeCredentialStoreAdapter:
    """In-memory double for CredentialStorePort."""

    def __init__(self, data: dict[str, dict[str, str]] | None = None) -> None:
        self._data = data or {}

    def get_credentials(self, provider: str) -> dict[str, str]:
        return dict(self._data.get(provider, {}))


class FakeSchemaValidatorAdapter:
    """In-memory double for SchemaValidatorPort."""

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: dict[str, Any],
    ) -> None:
        return None
