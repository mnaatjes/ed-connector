# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-21

### Added

- Scaffolded `ed-connector` from `python-hexagonal-template` (`v0.1.6`) with UP Governance (`architecture/`) and Diátaxis (`docs/`) taxonomy, wired to `ed-translator` (`v0.5.0`) and `ed-transport` (`v0.3.0`).
- Authored [RFC 0001](architecture/rfcs/0001_ed_connector_architecture.md), RUP use-cases ([UC-01..UC-05](architecture/use-cases/0001_ed_connector_use_cases.md)), Boehm-UP risk register ([RISK-01..RISK-05](architecture/risk/0001_ed_connector_risks.md)), [ADR 0001](architecture/adr/0001_ed_connector_architecture.md), and [SDD 001](architecture/designs/0001_ed_connector_sdd.md) (`#1`).
- Implemented `ProviderId`, `ProviderPolicy`, `DEFAULT_PROVIDER_POLICIES`, `EnvelopeBuilder`, driven/driving ports, `SubmitProviderEventUseCase`, `GetProviderQueryUseCase` (with bounded Spansh async polling), `ProcessSpoolDrainUseCase`, `EdConnector` facade (`create_connector()`), unit tests, Diátaxis docs, and [AGENTS.md](AGENTS.md) (`#1`).
- Configured `bump-my-version` for automated semantic versioning.
