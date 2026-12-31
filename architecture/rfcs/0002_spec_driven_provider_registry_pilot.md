---
title: "RFC 0002: Spec-Driven Provider & Endpoint Registry Pilot (RFC 0040 Pattern A)"
tags: ["rfc", "sdd", "codegen", "pilot", "ed-connector", "providers", "endpoints"]
created_at: "2026-12-31"
last_updated_at: "2026-12-31"
---

# RFC 0002: Spec-Driven Provider & Endpoint Registry Pilot (`RFC 0040` Pattern A)

* **Status:** Draft
* **Date:** 2026-12-31
* **Author:** `@mnaatjes`
* **References:**
  * `architecture/rfcs/0001_ed_connector_architecture.md`
  * `ed-integration-smoke/architecture/rfcs/0035_fleet_uv_workspace_and_lockfile_standards.md`
  * `ed-integration-smoke/architecture/rfcs/0039_fleet_sdd_and_derivation_enforcement_invariants.md`
  * `ed-integration-smoke/architecture/rfcs/0040_spec_driven_codegen_decision_rubric_and_playbook.md`
  * `ed-integration-smoke/architecture/rfcs/0031_fleet_cli_standards_and_conventions.md`

---

## 1. Context & Pilot Goal

`ed-connector` currently hand-maintains third-party API metadata and protocol branches across three separate files:

1. `src/ed_connector/core/domain/provider.py` (`ProviderId` and `DEFAULT_PROVIDER_POLICIES`),
2. `src/ed_connector/core/domain/envelope.py` (hardcoded `if provider is ProviderId.EDDN` / `INARA` wire envelopes and `$schemaRef` strings), and
3. `src/ed_connector/core/use_cases/orchestrate.py` (hardcoded `if policy.provider is ProviderId.SPANSH` async job polling and Bearer header injection).

Because adding a new third-party provider or endpoint currently requires editing all three modules manually, `ed-connector` is the greenfield fleet pilot for **Pattern A (Single-Stage Compiler)** from `RFC 0040`, enforcing all `RFC 0039` (`ENF-SDD-01`..`ENF-SDD-12`) and `RFC 0035` (`UV-01`..`UV-13`) invariants.

---

## 2. Two-Level Hierarchy & API Behavioral Variance

### 2.1 Why Two Levels (`providers.<provider>` -> `endpoints.<endpoint>`)

`rules/providers.yaml` MUST use a **two-level hierarchy** (mirroring `ed-translator/rules/providers.yaml`):

1. **Provider Level (`providers.<provider_id>`):** Owns shared transport, rate-limit, retry, and authentication policy (`base_url`, `requests_per_second`, `burst_capacity`, `max_retries`, `default_timeout`, `auth_mode`, `async_poll_path`), because `EdTransportAdapter` shares one rate-limited `TransportClient` and credential set per `ProviderId`.
2. **Endpoint Level (`endpoints.<endpoint_id>`):** Owns discrete endpoint routing and protocol traits (`path`, `method`, `envelope_kind`, `schema_ref`, `async_job`, `supports_spool`), avoiding duplicated base URLs/rate limits while capturing per-endpoint differences.

### 2.2 Third-Party API Archetypes & Behavioral Variance

Investigating `ed-connector` and `ed-translator` reveals five distinct API archetypes across the Elite Dangerous ecosystem. Declaring `archetype` on each provider in `rules/providers.yaml` auto-configures `auth_mode`, `envelope_kind`, `async_poll_path`, and `supports_spool` defaults:

| Archetype (`archetype`) | Brief Description | Compliant APIs | Endpoint Decomposition & Target Specification |
| :--- | :--- | :--- | :--- |
| **`telemetry_sink`** | Outbound-only fire-and-forget `POST` with schema-tagged wire envelope (`$schemaRef`, `header`, `message`) and optional spooling; no API key. | **`eddn`** | Discrete schema-bound targets sharing `/upload/` (`journal`, `commodity`). Caller specifies `(provider="eddn", endpoint="journal")`. |
| **`rpc_gateway`** | Single physical `POST` URL; API key and target operation live *inside* the JSON body (`header.APIkey` + `events[]`). | **`inara`** | One physical path (`/inapi/v1/`), decomposed into logical RPC endpoints (`inapi_v1` or `rpc_event_name`). Caller specifies `(provider="inara", endpoint="inapi_v1")` + event payload. |
| **`async_job_rest`** | `POST` submits a job and returns `{"job": id}`; client polls `GET /results/{job_id}` until `status != "queued"`. | **`spansh`** | Per-resource paths (`/route`, `/trade/route`, `/system/{id64}`) sharing provider `async_poll_path`. Caller specifies `(provider="spansh", endpoint="route")` + query JSON. |
| **`query_rest`** | Synchronous `GET`/`POST` REST endpoints with optional query/body API key + commander credentials. | **`edsm`** | Discrete versioned resource paths (`/api-v1/system`, `/api-commander-v1/get-ranks`). Caller specifies `(provider="edsm", endpoint="api_v1")` + params. |
| **`oauth2_rest`** | Authenticated `GET` endpoints using `Authorization: Bearer <token>` HTTP headers. | **`capi`** | Per-resource `GET` paths (`/profile`, `/market`, `/shipyard`, `/fleetcarrier`). Caller specifies `(provider="capi", endpoint="profile")`. |

### 2.3 Guided CLI Onboarding Workflow (`add-provider` / `add-endpoint`)

To eliminate guesswork and repetitive YAML authoring, `ed-connector-compile` provides guided subcommands (`add-provider` and `add-endpoint`) driven by `archetype` presets:

```mermaid
flowchart TD
    S["Start: Add Provider or Endpoint"] --> Q1{"Existing provider in rules/providers.yaml?"}
    Q1 -->|"Yes (e.g. inara, spansh)"| EP["ed-connector-compile add-endpoint"]
    EP --> INH["Inherit archetype, base_url, rate_limit, auth_mode, envelope_kind"]
    INH --> P1["Prompt only: endpoint_id, path, method (+ schema_ref if telemetry_sink)"]
    Q1 -->|"No (new provider)"| PR["ed-connector-compile add-provider"]
    PR --> P2["Select 1 of 5 archetypes -> auto-fill auth_mode, envelope_kind, spool/poll defaults"]
    P2 --> P1
    P1 --> W["Write rules/providers.yaml -> gate.py validate -> build -> check"]
```

---

## 3. Target Topology & Declarative Spec (`rules/providers.yaml`)

```text
ed-connector/
├── .github/workflows/
│   ├── ci.yml                              # uv sync --all-extras --all-packages --locked + check
│   ├── uv_invariants.yml                   # UV-01..UV-13 (including built-wheel inspection)
│   └── sdd_invariants.yml                  # ENF-SDD-01..ENF-SDD-12 + ed-connector-compile check
├── rules/
│   └── providers.yaml                      # Two-level Provider (archetype) + Endpoint spec
├── tools/
│   └── ed-connector-compiler/              # uv workspace member (excluded from .whl)
│       ├── pyproject.toml                  # CLI entrypoint: ed-connector-compile
│       ├── src/ed_connector_compiler/
│       │   ├── cli.py                      # RFC 0031: build, check, status, add-provider, add-endpoint
│       │   ├── gate.py                     # Validates archetypes, providers, endpoints, schema_ref
│       │   └── synthesizer.py              # Emits _generated/providers.py + supported_providers.md
│       └── tests/
│           └── test_compiler.py
├── src/ed_connector/
│   ├── _generated/
│   │   ├── __init__.py                     # GENERATED BY banner
│   │   └── providers.py                    # ProviderId, ApiArchetype, AuthMode, EnvelopeKind, SPECS
│   └── core/
│       ├── domain/{provider,envelope}.py   # Composes _generated/providers.py (no hardcoded if/elif)
│       └── use_cases/orchestrate.py        # Drives auth headers, paths, & async polling from specs
├── docs/reference/derived/
│   └── supported_providers.md              # Generated Markdown provider & endpoint matrix
├── tests/architecture/
│   ├── test_sdd_invariants.py              # Universal ENF-SDD-01..ENF-SDD-12 suite
│   └── test_wheel_isolation.py             # Verifies tools/, rules/, docs/ absent from .whl
└── pyproject.toml                          # [tool.uv.workspace] members = ["tools/*"]
```

### Example `rules/providers.yaml` Entry

```yaml
providers:
  eddn:
    archetype: telemetry_sink
    base_url: "https://eddn.edcd.io:4430"
    requests_per_second: 2.0
    burst_capacity: 5
    max_retries: 3
    default_timeout: 30.0
    endpoints:
      journal:
        path: "/upload/"
        method: POST
        schema_ref: "https://eddn.edcd.io/schemas/journal/1"
        supports_spool: true
  spansh:
    archetype: async_job_rest
    base_url: "https://spansh.co.uk/api"
    requests_per_second: 1.0
    burst_capacity: 3
    max_retries: 3
    default_timeout: 30.0
    async_poll_path: "/results/{job_id}"
    endpoints:
      route:
        path: "/route"
        method: POST
        async_job: true
```

`gate.py` validates every provider and endpoint before synthesis (`archetype` in the 5 allowed archetypes, `base_url` scheme, positive `requests_per_second`/`default_timeout`, `burst_capacity >= 1`, `schema_ref` required for `telemetry_sink`, `async_poll_path` required for `async_job_rest`).

---

## 4. Invariant & Playbook Checklist (`RFC 0039` / `RFC 0040`)

1. **Workspace & Wheel Isolation (`ENF-SDD-01`, `UV-04`/`05`/`12`/`13`):** `tools/ed-connector-compiler/` is a `uv` workspace member sharing root `uv.lock`, excluded from `[tool.hatch.build.targets.wheel] packages = ["src/ed_connector"]`.
2. **Generated Boundary & Composition (`ENF-SDD-03`, `ENF-SDD-04`, `ENF-SDD-12`):** `src/ed_connector/_generated/providers.py` carries the `GENERATED BY` / `DO NOT EDIT BY HAND` banner, imports only stdlib/typing/enum, and replaces hardcoded provider/endpoint branches in `provider.py`, `envelope.py`, and `orchestrate.py`.
3. **Deterministic Drift Gate (`ENF-SDD-08`, `ENF-SDD-09`):** `ed-connector-compile build` emits sorted, deterministic Python and Markdown; `ed-connector-compile check` runs read-only in CI.
4. **CLI & QA Parity (`ENF-SDD-10`, `RFC 0031`):** `ed-connector-compile` supports `--json`, `-V`/`--version`, `build`, `check`, and `status`, with offline `tests/test_compiler.py` covered by `ruff`, `mypy`, and `pytest` in `ci.yml`.
