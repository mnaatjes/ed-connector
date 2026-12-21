---
title: "SDD-002: Per-Provider Client Pool, AsyncEdConnector, OAuth2 Refresh, & Contract Validation"
status: "in-progress"
authors: ["@mnaatjes"]
reviewers: ["Systems Engineering Team"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
related_adrs:
  - "architecture/adr/0002_per_provider_clients_async_facade_and_contract_validation.md"
---

# SDD-002: Per-Provider Client Pool, `AsyncEdConnector`, OAuth2 Refresh, & Contract Validation

## 1. Introduction & Skeptic Justification

Sharing a single `TransportClient` across all providers defeats per-provider rate-limit isolation (`RISK-01`), and lacking an async facade forces async event-loop workers to block threads on sync HTTP calls. This SDD specifies the exact `v0.2.0` upgrades defined in [ADR 0002](../adr/0002_per_provider_clients_async_facade_and_contract_validation.md).

## 2. Structural & Dynamic Models

### 2.1 Per-Provider Client Pool & Async Facade

```mermaid
flowchart LR
    SyncApp["Sync Caller"] --> SyncF["EdConnector"]
    AsyncApp["Async Worker"] --> AsyncF["AsyncEdConnector"]
    SyncF --> SyncPool["EdTransportAdapter (dict[ProviderId, TransportClient])"]
    AsyncF --> AsyncPool["AsyncEdTransportAdapter (dict[ProviderId, AsyncTransportClient])"]
    SyncPool --> RL["RateLimitConfig + RetryConfig per ProviderId"]
    AsyncPool --> RL
    SyncF --> Val["JsonSchemaValidatorAdapter / Noop"]
    AsyncF --> Val
```

### 2.2 Async Spansh Query & Polling Flow

```mermaid
sequenceDiagram
    participant W as Async Worker
    participant C as AsyncEdConnector
    participant UC as ExecuteAsyncQueryUseCase
    participant Http as AsyncRemoteTransportPort
    W->>C: await query_async("spansh", "post_route_response", json=...)
    C->>UC: await query_async(...)
    UC->>Http: await post_async(provider="spansh", url=..., json=...)
    Http-->>UC: {"job": "abc"}
    loop up to max_poll_attempts
        UC->>Http: await get_async(provider="spansh", url="/results/abc")
    end
    UC-->>C: translated canonical dict
```

## 3. Detailed Design

1. **Per-Provider Transport Ports & Pools (`connector_ports.py`, `fleet_adapters.py`):**
   * Pass `provider: str` to `RemoteTransportPort.get/post/drain_spool` and new `AsyncRemoteTransportPort.get_async/post_async/drain_spool_async`.
   * `EdTransportAdapter` and `AsyncEdTransportAdapter` lazily create one `TransportClient` / `AsyncTransportClient` per `ProviderId` using `DEFAULT_PROVIDER_POLICIES[pid]` (`RateLimitConfig`, `RetryConfig`).
2. **Async Use Cases & Facade (`async_orchestrate.py`, `async_connector.py`, `container.py`):**
   * `SubmitAsyncProviderEventUseCase`, `GetAsyncProviderQueryUseCase`, `ProcessAsyncSpoolDrainUseCase`.
   * `AsyncEdConnector` (`dispatch_async`, `query_async`, `drain_spool_async`, `aclose`, `__aenter__`/`__aexit__`) wired via `create_async_connector()`.
3. **OAuth2 Refresh Hook (`connector_ports.py`, `fleet_adapters.py`):**
   * Add `refresh_credentials(provider: str) -> dict[str, str]` to `CredentialStorePort` and `OAuthRefreshCredentialAdapter` (calling a pluggable refresh callback when `ED_CAPI_REFRESH_TOKEN` is configured).
4. **Full Draft-07 `JsonSchemaValidatorAdapter` (`jsonschema_validator.py`):**
   * Loads Draft-07 JSON Schemas (from an explicit `schema_dir` or dict) and runs `jsonschema.Draft7Validator.validate()`, raising `ConnectorValidationError` with field path context.
5. **Live Read-Only Smoke Script (`scripts/smoke_spansh_query.py`):**
   * Queries `Spansh` `/system/10477373803` (Sol) via `create_connector().query("spansh", "get_system_id64_response", path="/system/10477373803")` and prints translated output.

## 4. Phased Implementation Plan & Verification

### Phase 1: Per-Provider Client Pool & OAuth2 Refresh Hook
* Update `RemoteTransportPort`, `CredentialStorePort`, `EdTransportAdapter`, `EnvCredentialStoreAdapter`, and `OAuthRefreshCredentialAdapter`.
* **Verify:** Unit tests confirming distinct `RateLimitConfig` per provider and `refresh_credentials()` behavior.

### Phase 2: `AsyncEdConnector` & `create_async_connector()`
* Implement `AsyncRemoteTransportPort`, `Async*` driving ports, `async_orchestrate.py`, `AsyncEdTransportAdapter`, `AsyncEdConnector`, `create_async_connector()`, and `tests/doubles/fake_connector_ports.py` doubles.
* **Verify:** Async unit tests (`pytest-asyncio` / `asyncio.run`) + `scripts/verify.py`.

### Phase 3: `JsonSchemaValidatorAdapter`, Contract Tests, Smoke Script, & Docs
* Add `jsonschema` to `[project.optional-dependencies]` (`validation` & `dev`), implement `JsonSchemaValidatorAdapter`, add `tests/contract/test_envelope_contracts.py` and `scripts/smoke_spansh_query.py`, and update `docs/` + `AGENTS.md`.
* **Verify:** `uv run python scripts/verify.py` passes all gates.
