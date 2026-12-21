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
    """Synchronous port wrapping `ed-transport` resilient remote dispatch and spooling."""

    def get(
        self,
        url: str,
        *,
        provider: str = "",
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]: ...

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
    ) -> dict[str, Any]: ...

    def drain_spool(self, batch_size: int = 50, *, provider: str | None = None) -> int: ...


@runtime_checkable
class AsyncRemoteTransportPort(DrivenPort, Protocol):
    """Asynchronous port wrapping `ed-transport` async remote dispatch and spooling."""

    async def get_async(
        self,
        url: str,
        *,
        provider: str = "",
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]: ...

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
    ) -> dict[str, Any]: ...

    async def drain_spool_async(
        self,
        batch_size: int = 50,
        *,
        provider: str | None = None,
    ) -> int: ...

    async def aclose(self) -> None: ...


@runtime_checkable
class CredentialStorePort(DrivenPort, Protocol):
    """Port supplying and refreshing provider API keys and OAuth2 bearer tokens."""

    def get_credentials(self, provider: str) -> dict[str, str]: ...
    def refresh_credentials(self, provider: str) -> dict[str, str]: ...


@runtime_checkable
class SchemaValidatorPort(DrivenPort, Protocol):
    """Port validating assembled outbound wire envelopes against JSON Schemas."""

    def validate_payload(
        self,
        provider: str,
        endpoint: str,
        payload: dict[str, Any],
    ) -> None: ...
