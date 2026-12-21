"""Composition root wiring adapters and interactors into executable runtime services."""

from __future__ import annotations

from ..adapters.driven.fleet_adapters import (
    AsyncEdTransportAdapter,
    EdTranslatorAdapter,
    EdTransportAdapter,
    EnvCredentialStoreAdapter,
    EnvelopeContractValidatorAdapter,
    NoopSchemaValidatorAdapter,
)
from ..adapters.driven.system_probe import OsSystemProbeAdapter
from ..adapters.driving.async_connector import AsyncEdConnector
from ..adapters.driving.cli_health import CliHealthAdapter
from ..adapters.driving.connector import EdConnector
from ..core.domain.envelope import EnvelopeBuilder
from ..core.ports.driven.connector_ports import (
    AsyncRemoteTransportPort,
    CredentialStorePort,
    RemoteTransportPort,
    SchemaValidatorPort,
    TranslatorPort,
)
from ..core.ports.driven.probe_port import SystemProbePort
from ..core.ports.driving.connector_port import (
    DispatchAsyncProviderEventPort,
    DispatchProviderEventPort,
    DrainAsyncConnectorSpoolPort,
    DrainConnectorSpoolPort,
    QueryAsyncProviderPort,
    QueryProviderPort,
)
from ..core.ports.driving.health_port import GetHealthPort
from ..core.use_cases.async_orchestrate import (
    GetAsyncProviderQueryUseCase,
    ProcessAsyncSpoolDrainUseCase,
    SubmitAsyncProviderEventUseCase,
)
from ..core.use_cases.check_health import CheckHealthUseCase
from ..core.use_cases.orchestrate import (
    GetProviderQueryUseCase,
    ProcessSpoolDrainUseCase,
    SubmitProviderEventUseCase,
)


class Container:
    """Dependency injection container and composition root."""

    def __init__(self, service_name: str = "ed-connector") -> None:
        self.service_name = service_name

    def build_system_probe(self) -> SystemProbePort:
        """Instantiates concrete driven adapter."""
        adapter = OsSystemProbeAdapter()
        assert isinstance(adapter, SystemProbePort), "Adapter must satisfy SystemProbePort"
        return adapter

    def build_health_use_case(self) -> GetHealthPort:
        """Instantiates use case interactor with injected driven adapter."""
        probe = self.build_system_probe()
        use_case = CheckHealthUseCase(probe=probe, service_name=self.service_name)
        assert isinstance(use_case, GetHealthPort), "Use case must satisfy GetHealthPort"
        return use_case

    def build_cli_health_adapter(self) -> CliHealthAdapter:
        """Instantiates driving adapter with injected use case."""
        use_case = self.build_health_use_case()
        return CliHealthAdapter(health_service=use_case)

    def build_connector(
        self,
        *,
        translator: TranslatorPort | None = None,
        transport: RemoteTransportPort | None = None,
        credentials: CredentialStorePort | None = None,
        validator: SchemaValidatorPort | None = None,
        validate_contracts: bool = False,
        software_name: str = "ed-connector",
        software_version: str = "0.2.0",
    ) -> EdConnector:
        """Wires driven adapters and use cases into the public EdConnector facade."""
        tr = translator or EdTranslatorAdapter()
        http = transport or EdTransportAdapter()
        creds = credentials or EnvCredentialStoreAdapter()
        val: SchemaValidatorPort = validator or (
            EnvelopeContractValidatorAdapter()
            if validate_contracts
            else NoopSchemaValidatorAdapter()
        )
        envelopes = EnvelopeBuilder(
            software_name=software_name,
            software_version=software_version,
        )

        dispatcher = SubmitProviderEventUseCase(
            translator=tr,
            transport=http,
            credentials=creds,
            validator=val,
            envelope_builder=envelopes,
        )
        querier = GetProviderQueryUseCase(
            translator=tr,
            transport=http,
            credentials=creds,
        )
        spooler = ProcessSpoolDrainUseCase(transport=http)
        assert isinstance(dispatcher, DispatchProviderEventPort)
        assert isinstance(querier, QueryProviderPort)
        assert isinstance(spooler, DrainConnectorSpoolPort)
        return EdConnector(dispatcher=dispatcher, querier=querier, spooler=spooler)

    def build_async_connector(
        self,
        *,
        translator: TranslatorPort | None = None,
        transport: AsyncRemoteTransportPort | None = None,
        credentials: CredentialStorePort | None = None,
        validator: SchemaValidatorPort | None = None,
        validate_contracts: bool = False,
        software_name: str = "ed-connector",
        software_version: str = "0.2.0",
    ) -> AsyncEdConnector:
        """Wires async driven adapters and use cases into AsyncEdConnector."""
        tr = translator or EdTranslatorAdapter()
        http = transport or AsyncEdTransportAdapter()
        creds = credentials or EnvCredentialStoreAdapter()
        val: SchemaValidatorPort = validator or (
            EnvelopeContractValidatorAdapter()
            if validate_contracts
            else NoopSchemaValidatorAdapter()
        )
        envelopes = EnvelopeBuilder(
            software_name=software_name,
            software_version=software_version,
        )

        dispatcher = SubmitAsyncProviderEventUseCase(
            translator=tr,
            transport=http,
            credentials=creds,
            validator=val,
            envelope_builder=envelopes,
        )
        querier = GetAsyncProviderQueryUseCase(
            translator=tr,
            transport=http,
            credentials=creds,
        )
        spooler = ProcessAsyncSpoolDrainUseCase(transport=http)
        assert isinstance(dispatcher, DispatchAsyncProviderEventPort)
        assert isinstance(querier, QueryAsyncProviderPort)
        assert isinstance(spooler, DrainAsyncConnectorSpoolPort)
        return AsyncEdConnector(
            dispatcher=dispatcher,
            querier=querier,
            spooler=spooler,
            transport=http,
        )


def create_connector(
    *,
    translator: TranslatorPort | None = None,
    transport: RemoteTransportPort | None = None,
    credentials: CredentialStorePort | None = None,
    validator: SchemaValidatorPort | None = None,
    validate_contracts: bool = False,
    software_name: str = "ed-connector",
    software_version: str = "0.2.0",
) -> EdConnector:
    """Create a production-wired synchronous `EdConnector` facade."""
    return Container().build_connector(
        translator=translator,
        transport=transport,
        credentials=credentials,
        validator=validator,
        validate_contracts=validate_contracts,
        software_name=software_name,
        software_version=software_version,
    )


def create_async_connector(
    *,
    translator: TranslatorPort | None = None,
    transport: AsyncRemoteTransportPort | None = None,
    credentials: CredentialStorePort | None = None,
    validator: SchemaValidatorPort | None = None,
    validate_contracts: bool = False,
    software_name: str = "ed-connector",
    software_version: str = "0.2.0",
) -> AsyncEdConnector:
    """Create a production-wired asynchronous `AsyncEdConnector` facade."""
    return Container().build_async_connector(
        translator=translator,
        transport=transport,
        credentials=credentials,
        validator=validator,
        validate_contracts=validate_contracts,
        software_name=software_name,
        software_version=software_version,
    )
