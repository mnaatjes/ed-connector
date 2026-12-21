"""Asynchronous public driving adapter facade (AsyncEdConnector) for ed-connector."""

from __future__ import annotations

import types
from typing import Any

from ...core.domain.provider import DEFAULT_PROVIDER_POLICIES, ProviderId
from ...core.ports.driven.connector_ports import AsyncRemoteTransportPort
from ...core.ports.driving.connector_port import (
    DispatchAsyncProviderEventPort,
    DrainAsyncConnectorSpoolPort,
    QueryAsyncProviderPort,
)


class AsyncEdConnector:
    """Asynchronous public facade orchestrating third-party Elite Dangerous APIs."""

    def __init__(
        self,
        *,
        dispatcher: DispatchAsyncProviderEventPort,
        querier: QueryAsyncProviderPort,
        spooler: DrainAsyncConnectorSpoolPort,
        transport: AsyncRemoteTransportPort | None = None,
    ) -> None:
        self._dispatcher = dispatcher
        self._querier = querier
        self._spooler = spooler
        self._transport = transport

    async def __aenter__(self) -> AsyncEdConnector:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close underlying async transport clients."""
        if self._transport is not None:
            await self._transport.aclose()

    async def dispatch_async(
        self,
        source: Any,
        provider: str,
        endpoint: str,
        *,
        buffered: bool = False,
        validate: bool = False,
    ) -> dict[str, Any]:
        """Asynchronously translate, wrap, validate, and dispatch an outbound event."""
        return await self._dispatcher.dispatch_async(
            source,
            provider,
            endpoint,
            buffered=buffered,
            validate=validate,
        )

    async def query_async(
        self,
        provider: str,
        endpoint: str,
        *,
        path: str = "",
        params: dict[str, Any] | None = None,
        json: Any = None,
        poll: bool = True,
    ) -> dict[str, Any]:
        """Asynchronously query a third-party endpoint, poll jobs, and translate."""
        return await self._querier.query_async(
            provider,
            endpoint,
            path=path,
            params=params,
            json=json,
            poll=poll,
        )

    async def drain_spool_async(
        self,
        batch_size: int = 50,
        *,
        provider: str | None = None,
    ) -> int:
        """Asynchronously flush buffered offline requests."""
        return await self._spooler.drain_spool_async(
            batch_size=batch_size,
            provider=provider,
        )

    def supported_providers(self) -> tuple[ProviderId, ...]:
        """Return registered third-party providers."""
        return tuple(DEFAULT_PROVIDER_POLICIES.keys())
