"""Driven port protocols isolating ed-translator, ed-transport, credentials, and validation."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..base import DrivenPort


@runtime_checkable
class TranslatorPort(DrivenPort, Protocol):
    """Port wrapping `ed-translator` bidirectional schema translation."""

    def to_vendor(self, source: Any, provider: str, endpoint: str) -> dict[str, Any]: ...
    def from_vendor(self, payload: Any, provider: str, endpoint: str) -> dict[str, Any]: ...


@runtime_checkable
class RemoteTransportPort(DrivenPort, Protocol):
    """Port wrapping `ed-transport` resilient remote dispatch and offline spooling."""

    def get(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]: ...

    def post(
        self,
        url: str,
        *,
        json: Any = None,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
        buffered: bool = False,
    ) -> dict[str, Any]: ...

    def drain_spool(self, batch_size: int = 50) -> int: ...


@runtime_checkable
class CredentialStorePort(DrivenPort, Protocol):
    """Port supplying provider-specific API keys and OAuth2 bearer tokens."""

    def get_credentials(self, provider: str) -> dict[str, str]: ...


@runtime_checkable
class SchemaValidatorPort(DrivenPort, Protocol):
    """Port validating assembled outbound wire envelopes against JSON Schemas."""

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: dict[str, Any],
    ) -> None: ...
