# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.1] - 2027-01-01

### Changed

- Hardened local Spec-Driven Development invariant tests in `tests/architecture/test_sdd_invariants.py` to enforce `ENF-SDD-02`, `ENF-SDD-03`, `ENF-SDD-04`, `ENF-SDD-08` (offline `ed-connector-compile check`), and `ENF-SDD-09` (`#15`).

## [0.3.0] - 2027-01-01

### Added

- Implemented Pattern A Spec-Driven provider & endpoint registry pipeline (`rules/providers.yaml`, `tools/ed-connector-compiler/`, `src/ed_connector/_generated/providers.py`, `docs/reference/derived/supported_providers.md`, `#11`).
- Added PEP 561 `src/ed_connector/py.typed` marker and extended `EDDN` (`commodity`, `outfitting`, `shipyard`, `navroute`, `fssdiscoveryscan`, `fssbodysignals`), `EDSM`, and `CAPI` endpoints (`#12`).
- Added Diátaxis guide (`docs/how-to/compile_provider_registry.md`), `RFC 0002` ([0002_spec_driven_provider_registry_pilot.md](architecture/rfcs/0002_spec_driven_provider_registry_pilot.md), [0002_oauth2_pkce_and_extended_provider_gaps.md](architecture/rfcs/0002_oauth2_pkce_and_extended_provider_gaps.md)), and SDD/wheel architecture gates (`tests/architecture/test_sdd_invariants.py`, `tests/architecture/test_wheel_isolation.py`, `.github/workflows/sdd_invariants.yml`, `#8`, `#11`).

### Changed

- Refactored `provider.py`, `envelope.py`, and `orchestrate.py` to compose from `src/ed_connector/_generated/providers.py` (`#11`).

## [0.2.2] - 2026-12-30

## [0.2.1] - 2026-12-30

### Added

- Added `tests/architecture/test_facade_invariants.py` (`FAC-01`, `FAC-03`, `FAC-10`, `#4`).

### Changed

- Sorted `ed_connector.__all__` alphabetically (`FAC-01`, `#4`).
- Bumped `ed-translator` (`v0.5.1`) and `ed-transport` (`v0.3.1`) (`#4`).

### Removed

- Deleted unused `src/ed_connector/adapters/driving/cli_health.py` stub and `Container.build_cli_health_adapter()` (`FAC-10`, `#4`).

## [0.2.0] - 2026-12-21

### Added

- Implemented per-provider isolated `TransportClient` / `AsyncTransportClient` pools wired with each `ProviderPolicy`'s `RateLimitConfig` and `RetryConfig` ([ADR 0002](architecture/adr/0002_per_provider_clients_async_facade_and_contract_validation.md), [SDD 002](architecture/designs/0002_connector_v020_sdd.md), `#2`).
- Implemented `AsyncEdConnector` (`dispatch_async`, `query_async`, `drain_spool_async`, `aclose`) and `create_async_connector()`, plus `OAuthRefreshCredentialAdapter` for Frontier CAPI bearer token refresh (`#2`).
- Added optional `JsonSchemaValidatorAdapter` (`ed-connector[validation]`), Draft-07 contract tests (`tests/contract/test_envelope_contracts.py`), and live read-only Spansh smoke script (`scripts/smoke_spansh_query.py`) (`#2`).

## [0.1.0] - 2026-12-21

### Added

- Scaffolded `ed-connector` from `python-hexagonal-template` (`v0.1.6`) with UP Governance (`architecture/`) and Diátaxis (`docs/`) taxonomy, wired to `ed-translator` (`v0.5.0`) and `ed-transport` (`v0.3.0`).
- Authored [RFC 0001](architecture/rfcs/0001_ed_connector_architecture.md), RUP use-cases ([UC-01..UC-05](architecture/use-cases/0001_ed_connector_use_cases.md)), Boehm-UP risk register ([RISK-01..RISK-05](architecture/risk/0001_ed_connector_risks.md)), [ADR 0001](architecture/adr/0001_ed_connector_architecture.md), and [SDD 001](architecture/designs/0001_ed_connector_sdd.md) (`#1`).
- Implemented `ProviderId`, `ProviderPolicy`, `DEFAULT_PROVIDER_POLICIES`, `EnvelopeBuilder`, driven/driving ports, `SubmitProviderEventUseCase`, `GetProviderQueryUseCase` (with bounded Spansh async polling), `ProcessSpoolDrainUseCase`, `EdConnector` facade (`create_connector()`), unit tests, Diátaxis docs, and [AGENTS.md](AGENTS.md) (`#1`).
- Configured `bump-my-version` for automated semantic versioning.
