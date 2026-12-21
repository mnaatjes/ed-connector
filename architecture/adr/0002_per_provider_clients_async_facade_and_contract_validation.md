---
title: "ADR 0002: Per-Provider Client Isolation, AsyncEdConnector, OAuth2 Refresh, & Full Contract Validation"
status: "Accepted"
tags: ["adr", "architecture", "async", "rate-limit", "oauth2", "jsonschema", "ed-connector"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
traceability:
  adrs:
    - "0001_ed_connector_architecture.md"
  risks:
    - "../risk/0001_ed_connector_risks.md"
---

# ADR 0002: Per-Provider Client Isolation, `AsyncEdConnector`, OAuth2 Refresh, & Full Contract Validation

## 1. Context and Problem Statement

`ed-connector` `v0.1.0` delivered the synchronous `EdConnector` facade, `ProviderPolicy` registry, and `EnvelopeBuilder`, but left five production-readiness gaps:

1. `EdTransportAdapter` shares a single `TransportClient` across all providers instead of enforcing per-provider `RateLimitConfig` / `RetryConfig` (`RISK-01`).
2. Only a synchronous `EdConnector` exists; async workers (`ed-event-client` / `ed-state-client`) require an `AsyncEdConnector` wrapping `ed-transport`'s `AsyncTransportClient`.
3. `EnvCredentialStoreAdapter` reads a static `ED_CAPI_TOKEN` with no OAuth2 refresh-token renewal hook (`RISK-02`).
4. `EnvelopeContractValidatorAdapter` checks only top-level keys rather than full Draft-07 `jsonschema` validation (`RISK-03`).
5. No live read-only smoke probe exists to verify real-world `Spansh` queries end-to-end.

## 2. Decision Outcome

1. **Per-Provider Client Pool (`EdTransportAdapter` / `AsyncEdTransportAdapter`):** Maintain a lazy `dict[ProviderId, TransportClient]` (and `AsyncTransportClient`) keyed by `ProviderId`, instantiated via `create_transport_client()` / `create_async_transport_client()` with each provider's `RateLimitConfig(requests_per_second, burst_capacity, destination=provider)` and `RetryConfig(max_retries)`.
2. **Native Async Facade (`AsyncEdConnector` & `create_async_connector()`):** Mirror `EdConnector` with `dispatch_async()`, `query_async()` (with `asyncio.sleep` backoff between Spansh `/results/<job>` polls), `drain_spool_async()`, and async context management (`__aenter__` / `__aexit__`).
3. **OAuth2 Token Refresh Hook (`CredentialStorePort`):** Add `refresh_credentials(provider: str) -> dict[str, str]` to `CredentialStorePort` and provide `OAuthRefreshCredentialAdapter` for Frontier CAPI token renewal on HTTP 401/expiry without persisting plaintext secrets to spools.
4. **Full Draft-07 Contract Validation (`JsonSchemaValidatorAdapter`):** Add `jsonschema` as an optional `[validation]` extra / dev dependency and implement `JsonSchemaValidatorAdapter` for `tests/contract/` and `validate=True` pre-flight runs.
5. **Out-of-Band Live Smoke Script (`scripts/smoke_spansh_query.py`):** Add a read-only CLI script querying `Spansh` `/system/{id64}` (Sol) to verify live `ed-transport` + `ed-translator` orchestration outside offline CI.

## 3. Validation & Touchpoints

* `src/ed_connector/core/ports/` (`AsyncRemoteTransportPort`, `Async*` driving ports, `CredentialStorePort.refresh_credentials`)
* `src/ed_connector/core/use_cases/async_orchestrate.py`
* `src/ed_connector/adapters/driven/` (`fleet_adapters.py`, `jsonschema_validator.py`)
* `src/ed_connector/adapters/driving/async_connector.py` & `bootstrap/container.py`
* `tests/unit/`, `tests/contract/`, `scripts/smoke_spansh_query.py`
