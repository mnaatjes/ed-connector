---
title: "Use-Case Specification: ed-connector Third-Party API Orchestration"
tags: ["use-cases", "rup", "ed-connector", "rfc-0001"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
traceability:
  rfcs:
    - "../rfcs/0001_ed_connector_architecture.md"
---

# Use-Case Specification: `ed-connector` Third-Party API Orchestration

Derived from [RFC 0001](../rfcs/0001_ed_connector_architecture.md).

## Actors

* **Host Application / Worker:** Calls `EdConnector` (`create_connector()`) to publish telemetry or query third-party APIs.
* **Third-Party APIs:** `EDDN`, `Inara`, `Spansh`, `EDSM`, `Frontier CAPI`.

## UC-01: Outbound Telemetry & Event Dispatch

* **Primary Actor:** Host Application / Worker
* **Preconditions:** Provider is registered in `ProviderRegistry` with active `RateLimitConfig` and credentials (if required).
* **Main Flow:**
  1. Caller invokes `EdConnector.dispatch(source, provider, endpoint, *, buffered=False, validate=False)`.
  2. Use case translates `source` via `TranslatorPort` (`ed-translator.to_vendor()`).
  3. Use case wraps the translated payload in the provider's wire envelope (for example, `EDDN` `$schemaRef` + `header` + `message`, or `Inara` `header` + `events[]`).
  4. If `validate=True`, `SchemaValidatorPort` validates the assembled envelope against the provider's JSON Schema.
  5. Use case dispatches via `HttpTransportPort` (`ed-transport` `post(json=...)` or `send_buffered(json=...)`) with provider `RateLimitConfig` and auth headers.
* **Exception Flow:** Translation failures raise `TranslationError`; schema violations raise `ConnectorValidationError`; HTTP errors raise `TransportError` (unless buffered to spool).

## UC-02: Inbound Query & Async Job Polling

* **Primary Actor:** Host Application / Worker
* **Main Flow:**
  1. Caller invokes `EdConnector.query(provider, endpoint, params=..., json=...)`.
  2. Use case sends request via `HttpTransportPort`, calls `raise_for_status()`, and parses `resp.json()`.
  3. For async endpoints (such as `Spansh` route jobs returning a `job` ID), use case polls `/api/results/<job>` within bounded retry/timeout limits.
  4. Use case translates the response dict via `TranslatorPort` (`ed-translator.from_vendor()`) and returns canonical data.

## UC-03: Provider Registry, Rate-Limit, & Credential Management

* **Primary Actor:** Host Application / Bootstrap
* **Main Flow:** `ProviderRegistry` supplies per-provider base URLs, `RateLimitConfig`, `RetryConfig`, and `SpoolConfig`. `CredentialStorePort` supplies API keys (`Inara`, `EDSM`) and OAuth2 bearer tokens/refresh (`Frontier CAPI`).

## UC-04: Contract & Pre-Flight Schema Validation

* **Primary Actor:** CI Test Suite / Operator (`--dry-run`)
* **Main Flow:** `JsonSchemaValidatorAdapter` validates assembled outbound envelopes against `schemas/` JSON Schemas during CI contract tests (`tests/contract/`) or when `validate=True`; `NoopSchemaValidatorAdapter` is used by default in production for zero overhead.

## UC-05: Offline Spool Drain & Fleet Logging

* **Primary Actor:** Host Application
* **Main Flow:** Caller invokes `EdConnector.drain_spool()` to flush buffered requests via `ed-transport`, and configures host logging via `ed_transport.bootstrap.configure_fleet_logging()`.
