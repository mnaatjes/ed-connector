"""Driving port protocols for ed-connector orchestration use cases."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..base import DrivingPort


@runtime_checkable
class DispatchProviderEventPort(DrivingPort, Protocol):
    """Driving port for outbound telemetry/event dispatch."""

    def dispatch(
        self,
        source: Any,
        provider: str,
        endpoint: str,
        *,
        buffered: bool = False,
        validate: bool = False,
    ) -> dict[str, Any]: ...


@runtime_checkable
class QueryProviderPort(DrivingPort, Protocol):
    """Driving port for inbound third-party API queries and async polling."""

    def query(
        self,
        provider: str,
        endpoint: str,
        *,
        path: str = "",
        params: dict[str, Any] | None = None,
        json: Any = None,
        poll: bool = True,
    ) -> dict[str, Any]: ...


@runtime_checkable
class DrainConnectorSpoolPort(DrivingPort, Protocol):
    """Driving port for flushing offline spooled requests."""

    def drain_spool(self, batch_size: int = 50) -> int: ...
