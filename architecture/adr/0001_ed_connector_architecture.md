---
title: "ADR 0001: ed-connector Hexagonal Orchestration, Provider Registry, & Contract Validation"
status: "Accepted"
tags: ["adr", "architecture", "hexagonal", "ed-connector", "ed-translator", "ed-transport", "rfc-0001"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
traceability:
  rfcs:
    - "../rfcs/0001_ed_connector_architecture.md"
  use_cases:
    - "../use-cases/0001_ed_connector_use_cases.md"
  risks:
    - "../risk/0001_ed_connector_risks.md"
---

# ADR 0001: `ed-connector` Hexagonal Orchestration, Provider Registry, & Contract Validation

## 1. Context and Problem Statement

`ed-connector` must orchestrate third-party *Elite Dangerous* APIs (`EDDN`, `Inara`, `Spansh`, `EDSM`, `Frontier CAPI`) by combining `ed-translator` (`v0.5.0`) and `ed-transport` (`v0.3.0`) while isolating provider policies, rate limits, credentials, wire envelopes, and optional schema validation behind clean hexagonal ports. This decision synthesizes [RFC 0001](../rfcs/0001_ed_connector_architecture.md), [UC-01 through UC-05](../use-cases/0001_ed_connector_use_cases.md), and [RISK-01 through RISK-05](../risk/0001_ed_connector_risks.md).

## 2. Decision Drivers

1. **Provider Policy Centralization (RISK-01):** Own per-provider base URLs, auth header templates, `RateLimitConfig`, `RetryConfig`, and `SpoolConfig` in `ProviderRegistry` so `ed-transport` stays 100% provider-agnostic.
2. **Credential & OAuth2 Isolation (RISK-02):** Encapsulate API keys and Frontier CAPI OAuth2 token refresh behind `CredentialStorePort`, redacting secrets from logs and never persisting plaintext tokens in spools.
3. **Contract & Pre-Flight Validation (RISK-03, UC-04):** Define `SchemaValidatorPort` with `JsonSchemaValidatorAdapter` (CI contract tests + `--dry-run` / `validate=True`) and `NoopSchemaValidatorAdapter` (default production).
4. **Bounded Async Polling (RISK-04):** Enforce `max_poll_attempts` and total timeout on async endpoints (`/api/results/<job>`), raising `ConnectorTimeoutError`.
5. **Hexagonal Port Isolation (RISK-05):** Keep `ed-translator` and `ed-transport` imports strictly in `adapters/driven/` and `bootstrap/`, never inside `core/`.

## 3. Decision Outcome

* **Adopt Driving Facades (`EdConnector` & `AsyncEdConnector`)** via `create_connector()` and `create_async_connector()`:
  * `dispatch(source, provider, endpoint, *, buffered=False, validate=False)`
  * `query(provider, endpoint, *, params=None, json=None, poll=True)`
  * `drain_spool(provider=None, batch_size=50)`
  * `supported_providers()`
* **Adopt `ProviderRegistry` + `EnvelopeBuilder`** in `core/domain/` for deterministic per-provider policies and `EDDN`/`Inara` envelope construction.
* **Author Complementary Diátaxis Documentation** (`docs/tutorials/getting_started_connector.md`, `docs/how-to/configure_providers_and_credentials.md`, `docs/reference/connector_api.md`, `docs/explanation/connector_orchestration_and_validation.md`).

## 4. Validation & Touchpoints

* `src/ed_connector/core/domain/` (`provider.py`, `envelope.py`, `exceptions.py`)
* `src/ed_connector/core/ports/` (`driven/` & `driving/`)
* `src/ed_connector/core/use_cases/` & `src/ed_connector/adapters/`
* `tests/unit/` & `tests/contract/` (`scripts/verify.py`)
