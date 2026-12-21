---
title: "RFC 0001: ed-connector Architecture & Fleet Orchestration"
tags: ["rfc", "architecture", "hexagonal", "ed-connector", "ed-translator", "ed-transport"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
status: "draft"
---

# RFC 0001: `ed-connector` Architecture & Fleet Orchestration

## 1. Context & Problem Statement

The Elite Dangerous fleet now has pure schema translation (`ed-translator` `v0.5.0`) and resilient model-agnostic HTTP/spool transport (`ed-transport` `v0.3.0`). Applications (`ed-telemetry` consumers, CLI tools, `ed-smoke-harness`) still lack a unified connector layer that owns provider-specific endpoints, rate-limit quotas, credentials/OAuth2, wire-envelope assembly, and pre-flight contract validation.

## 2. Scope & Responsibilities

### In-Scope

1. **Provider Registry & Policies:** Define concrete per-provider configurations (`EDDN`, `Inara`, `Spansh`, `EDSM`, `Frontier CAPI`) including base URLs, `RateLimitConfig`, `RetryConfig`, and `SpoolConfig`.
2. **Authentication & OAuth2:** Manage API key headers (`Inara`, `EDSM`), `EDDN` software headers, and Frontier CAPI OAuth2 bearer tokens/refresh.
3. **Bidirectional Orchestration:**
   * **Outbound:** `ed-models` / `GameState` -> `ed_translator.to_vendor()` -> envelope assembly -> optional `SchemaValidatorPort` -> `ed_transport` dispatch (`post` / `send_buffered`).
   * **Inbound:** `ed_transport` (`get` / `post`, `raise_for_status()`, `json()`, plus `Spansh` async job polling) -> `ed_translator.from_vendor()`.
4. **Contract & Pre-Flight Schema Validation:** `SchemaValidatorPort` supporting `JsonSchemaValidatorAdapter` (CI contract tests and `--dry-run`) and `NoopSchemaValidatorAdapter` (default production).

### Out-of-Scope

* HTTP retry/backoff/token-bucket/spool mechanics (delegated to `ed-transport`).
* Field/enum/unit normalization and DTO generation (delegated to `ed-translator`).

## 3. Proposed Hexagonal Layout (`src/ed_connector/`)

* **`core/domain/`:** `ProviderId` enum, `ProviderPolicy` / `RateLimitPolicy`, `ConnectorError(DomainError)`, `EnvelopeBuilder`.
* **`core/ports/driven/`:** `TranslatorPort`, `HttpTransportPort`, `CredentialStorePort`, `SchemaValidatorPort`.
* **`core/ports/driving/`:** `DispatchProviderEventPort`, `QueryProviderPort`, `DrainConnectorSpoolPort`.
* **`core/use_cases/`:** `DispatchProviderEventUseCase`, `QueryProviderUseCase`, `DrainConnectorSpoolUseCase`.
* **`adapters/` & `bootstrap/`:** Concrete `ed-translator` & `ed-transport` adapters, `EdConnector` facade (`create_connector()`).
