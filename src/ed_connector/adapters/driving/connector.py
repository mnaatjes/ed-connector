"""Public driving adapter facade (EdConnector) for ed-connector."""

from __future__ import annotations

from typing import Any

from ...core.domain.provider import DEFAULT_PROVIDER_POLICIES, ProviderId
from ...core.ports.driving.connector_port import (
    DispatchProviderEventPort,
    DrainConnectorSpoolPort,
    QueryProviderPort,
)


class EdConnector:
    """Public facade orchestrating third-party Elite Dangerous APIs."""

    def __init__(
        self,
        *,
        dispatcher: DispatchProviderEventPort,
        querier: QueryProviderPort,
        spooler: DrainConnectorSpoolPort,
    ) -> None:
        self._dispatcher = dispatcher
        self._querier = querier
        self._spooler = spooler

    def dispatch(
        self,
        source: Any,
        provider: str,
        endpoint: str,
        *,
        buffered: bool = False,
        validate: bool = False,
    ) -> dict[str, Any]:
        """Translate, wrap, optionally validate, and dispatch an outbound event."""
        return self._dispatcher.dispatch(
            source,
            provider,
            endpoint,
            buffered=buffered,
            validate=validate,
        )

    def query(
        self,
        provider: str,
        endpoint: str,
        *,
        path: str = "",
        params: dict[str, Any] | None = None,
        json: Any = None,
        poll: bool = True,
    ) -> dict[str, Any]:
        """Query a third-party endpoint, poll async jobs if needed, and translate."""
        return self._querier.query(
            provider,
            endpoint,
            path=path,
            params=params,
            json=json,
            poll=poll,
        )

    def drain_spool(self, batch_size: int = 50, *, provider: str | None = None) -> int:
        """Flush buffered offline requests."""
        return self._spooler.drain_spool(batch_size=batch_size, provider=provider)

    def supported_providers(self) -> tuple[ProviderId, ...]:
        """Return registered third-party providers."""
        return tuple(DEFAULT_PROVIDER_POLICIES.keys())
