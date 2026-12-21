---
title: "SDD-001: ed-connector Orchestration Engine & Provider Registry"
status: "in-progress"
authors: ["@mnaatjes"]
reviewers: ["Systems Engineering Team"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
related_adrs:
  - "architecture/adr/0001_ed_connector_architecture.md"
related_rfcs:
  - "architecture/rfcs/0001_ed_connector_architecture.md"
---

# SDD-001: `ed-connector` Orchestration Engine & Provider Registry

## 1. Introduction & Skeptic Justification

`ed-connector` is currently a template health-check scaffold. Without `ProviderRegistry`, `EnvelopeBuilder`, driven ports wrapping `ed-translator` and `ed-transport`, `SchemaValidatorPort`, and the `EdConnector` / `AsyncEdConnector` facades defined in [ADR 0001](../adr/0001_ed_connector_architecture.md), host applications cannot orchestrate third-party Elite Dangerous APIs.

## 2. Structural & Dynamic Models

### 2.1 Structural Component Model

```mermaid
flowchart LR
    App["Host App / Worker"] --> Facade["EdConnector / AsyncEdConnector"]
    Facade --> UC["Dispatch / Query / Drain Use Cases"]
    UC --> Reg["ProviderRegistry & EnvelopeBuilder"]
    UC --> TransPort["TranslatorPort -> EdTranslatorAdapter (ed-translator)"]
    UC --> HttpPort["HttpTransportPort -> EdTransportAdapter (ed-transport)"]
    UC --> CredPort["CredentialStorePort -> EnvCredentialStoreAdapter"]
    UC --> ValPort["SchemaValidatorPort -> Noop / JsonSchemaValidator"]
```

### 2.2 Dynamic Outbound Dispatch Flow

```mermaid
sequenceDiagram
    participant App as Host App
    participant C as EdConnector
    participant UC as DispatchProviderEventUseCase
    participant Tr as TranslatorPort
    participant Val as SchemaValidatorPort
    participant Http as HttpTransportPort
    App->>C: dispatch(source, "eddn", "journal", validate=True)
    C->>UC: dispatch(source, "eddn", "journal", validate=True)
    UC->>Tr: to_vendor(source, "eddn", "journal")
    Tr-->>UC: vendor_payload
    UC->>UC: wrap_envelope("eddn", "journal", vendor_payload)
    UC->>Val: validate_payload("eddn", "journal", envelope)
    UC->>Http: post(url, json=envelope, headers=..., rate_limit=...)
    Http-->>C: DispatchResult
```

## 3. Detailed Design

1. **Core Domain (`core/domain/`):**
   * `exceptions.py`: `ConnectorError(DomainError)`, `ConnectorValidationError`, `ConnectorTimeoutError`, `UnknownProviderError`.
   * `provider.py`: `ProviderId` (`StrEnum`), `ProviderPolicy` (frozen dataclass with `__post_init__`), `DEFAULT_PROVIDER_POLICIES` (`eddn`, `inara`, `spansh`, `edsm`, `capi`).
   * `envelope.py`: `EnvelopeBuilder` (frozen dataclass with `__post_init__`) wrapping `eddn` (`$schemaRef`, `header`, `message`) and `inara` (`header`, `events[]`) envelopes.
2. **Ports (`core/ports/`):**
   * `driven/`: `TranslatorPort`, `HttpTransportPort`, `CredentialStorePort`, `SchemaValidatorPort`.
   * `driving/`: `DispatchProviderEventPort`, `QueryProviderPort`, `DrainConnectorSpoolPort`.
3. **Use Cases (`core/use_cases/`):**
   * `DispatchProviderEventUseCase`, `QueryProviderUseCase` (with bounded Spansh `/api/results/<job>` polling), `DrainConnectorSpoolUseCase`.
4. **Adapters & Bootstrap (`adapters/`, `bootstrap/`):**
   * `EdTranslatorAdapter`, `EdTransportAdapter`, `EnvCredentialStoreAdapter`, `NoopSchemaValidatorAdapter`, `JsonSchemaValidatorAdapter`.
   * `EdConnector`, `AsyncEdConnector`, `create_connector()`, `create_async_connector()`.

## 4. Phased Implementation Plan & Verification

### Phase 1: Core Domain, Ports, & Use Cases
* Implement `exceptions.py`, `provider.py`, `envelope.py`, all `driven/` + `driving/` ports, and the 3 use cases.
* **Verify:** Unit tests for `ProviderRegistry`, `EnvelopeBuilder`, and use-case orchestration with fake ports.

### Phase 2: Driven Adapters, Facades, Bootstrap, & Contract Tests
* Implement `EdTranslatorAdapter`, `EdTransportAdapter`, `EnvCredentialStoreAdapter`, `NoopSchemaValidatorAdapter`, `JsonSchemaValidatorAdapter`, `EdConnector`, `AsyncEdConnector`, and `create_connector()` / `create_async_connector()`.
* Add unit + contract tests (`tests/unit/`, `tests/contract/`).
* **Verify:** `uv run python scripts/verify.py` passes all gates.

### Phase 3: Diátaxis Documentation & Manifests
* Author `docs/tutorials/getting_started_connector.md`, `docs/how-to/configure_providers_and_credentials.md`, `docs/reference/connector_api.md`, and `docs/explanation/connector_orchestration_and_validation.md`.
* Update `AGENTS.md` and `README.md` with concrete facade exports; verify with `scripts/verify.py`.
