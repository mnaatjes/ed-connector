"""Driving port protocols for sync and async ed-connector orchestration use cases."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..base import DrivingPort


@runtime_checkable
class DispatchProviderEventPort(DrivingPort, Protocol):
    """Driving port for synchronous outbound telemetry/event dispatch."""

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
    """Driving port for synchronous inbound third-party API queries and polling."""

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
    """Driving port for synchronous offline spool flushing."""

    def drain_spool(self, batch_size: int = 50, *, provider: str | None = None) -> int: ...


@runtime_checkable
class DispatchAsyncProviderEventPort(DrivingPort, Protocol):
    """Driving port for asynchronous outbound telemetry/event dispatch."""

    async def dispatch_async(
        self,
        source: Any,
        provider: str,
        endpoint: str,
        *,
        buffered: bool = False,
        validate: bool = False,
    ) -> dict[str, Any]: ...


@runtime_checkable
class QueryAsyncProviderPort(DrivingPort, Protocol):
    """Driving port for asynchronous inbound third-party API queries and polling."""

    async def query_async(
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
class DrainAsyncConnectorSpoolPort(DrivingPort, Protocol):
    """Driving port for asynchronous offline spool flushing."""

    async def drain_spool_async(
        self,
        batch_size: int = 50,
        *,
        provider: str | None = None,
    ) -> int: ...
