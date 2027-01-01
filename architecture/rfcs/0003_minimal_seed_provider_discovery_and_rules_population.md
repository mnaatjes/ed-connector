---
title: "RFC 0003: Minimal-Seed Provider Discovery & rules/providers.yaml Population"
tags: ["rfc", "sdd", "onboarding", "providers", "openapi", "ed-connector"]
created_at: "2027-01-01"
last_updated_at: "2027-01-01"
---

# RFC 0003: Minimal-Seed Provider Discovery & `rules/providers.yaml` Population

* **Status:** Draft
* **Date:** 2027-01-01
* **Author:** `@mnaatjes`
* **References:**
  * `architecture/rfcs/0002_spec_driven_provider_registry_pilot.md`
  * `docs/how-to/add_provider_or_endpoint.md`
  * `ed-integration-smoke/architecture/rfcs/0040_spec_driven_codegen_decision_rubric_and_playbook.md`

---

## 1. Context & Scope

`RFC 0002` defines how `tools/ed-connector-compiler` compiles `rules/providers.yaml` into `src/ed_connector/_generated/providers.py` (**Pattern A: Single-Stage Compiler**).

This RFC isolates the **front-end authoring workflow**: how a developer or AI agent goes from **minimal upstream information** to a verified, complete entry in `rules/providers.yaml` without ad-hoc guesswork and **without** introducing a full Multi-Stage Derivation Pipeline (`data/derived/` JSON IRs).

---

## 2. Minimal Human Seed vs. System Derivation

Instead of asking a user to hand-author all transport, auth, envelope, and endpoint fields, the onboarding system requires only **two minimal human seed inputs**:

| Seed Input | Source | System Derivation |
| :--- | :--- | :--- |
| **`archetype`** | Selected from the 5 known API archetypes (`telemetry_sink`, `rpc_gateway`, `async_job_rest`, `query_rest`, `oauth2_rest`) | Auto-populates `auth_mode`, `envelope_kind`, `supports_spool` / `async_poll_path` defaults, and conservative rate-limit defaults (`1.0 req/s`, `burst_capacity: 2`, `max_retries: 3`). |
| **`spec_url` or `docs_url`** | Public OpenAPI spec, JSON Schema, or API docs URL | When `spec_url` is OpenAPI 3.x / JSON Schema, `import-spec` extracts `base_url` (`servers[0].url` or URL origin), `path`, `method`, and `schema_ref` (`$id`) deterministically. |

### Workflow Diagram

```mermaid
flowchart TD
    H["1. Human Finds 2 Seeds: archetype + spec_url/docs_url"] --> C{"2. Formal OpenAPI or JSON Schema?"}
    C -->|"Yes (e.g. Spansh, EDDN)"| I["ed-connector-compile import-spec -> extract base_url, paths, methods, schema_ref"]
    C -->|"No (prose docs e.g. Inara, EDSM, CAPI)"| G["ed-connector-compile add-provider / add-endpoint (guided prompts)"]
    I --> P["3. Apply Archetype Presets (auth_mode, envelope_kind, poll/spool, safe rate defaults)"]
    G --> P
    P --> R["4. HitL Verification: confirm rate limits & base_url against official docs"]
    R --> W["5. Write rules/providers.yaml -> gate.py validate -> build -> check"]
```

---

## 3. Archetype Presets & Derivation Specification

### 3.1 Archetype Preset Mapping (`ARCHETYPE_PRESETS`)

Each `archetype` deterministically supplies the following defaults (all overridable via HitL edits in `rules/providers.yaml`):

| `archetype` | `auth_mode` | `envelope_kind` | `supports_spool` | `async_poll_path` | Default Rate / Retry |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **`telemetry_sink`** | `none` | `eddn_v1` | `true` | `null` | `2.0 req/s`, burst `5`, retries `3`, timeout `30.0s` |
| **`rpc_gateway`** | `body_api_key` | `inara_v1` | `false` | `null` | `0.5 req/s`, burst `2`, retries `3`, timeout `30.0s` |
| **`async_job_rest`** | `none` | `raw` | `false` | `"/results/{job_id}"` | `1.0 req/s`, burst `3`, retries `3`, timeout `30.0s` |
| **`query_rest`** | `query_api_key` | `raw` | `false` | `null` | `1.0 req/s`, burst `3`, retries `3`, timeout `30.0s` |
| **`oauth2_rest`** | `bearer_oauth2` | `raw` | `false` | `null` | `0.5 req/s`, burst `2`, retries `3`, timeout `30.0s` |

---

## 4. Clean-Room Bootstrap & CLI Commands

### 4.1 `ed-connector-compile import-spec`

* **Inputs:** `--provider <id> --archetype <archetype> --spec <path-or-url> [--endpoint <id>] [--dry-run] [--json]`
* **Behavior:**
  1. **OpenAPI (`openapi.json` / `.yaml`):** Reads `servers[0].url` (or `spec_url` origin) for `base_url`; filters `paths` to `GET` and `POST` operations; derives deterministic `endpoint_id` from `operationId` (normalized to `snake_case`) or fallback `f"{method.lower()}_{slug}"` (stripping `{}` params and replacing non-alphanumerics with `_`).
  2. **JSON Schema (`*.json`):** Reads `$id` for `schema_ref` and proposes a `telemetry_sink` endpoint entry (`--endpoint` required if `$id` filename is ambiguous).
  3. **Non-Destructive Merge:** Applies `ARCHETYPE_PRESETS` without overwriting any existing HitL-locked `requests_per_second`, `burst_capacity`, or custom overrides in `rules/providers.yaml`. Under `--dry-run`, prints the proposed YAML diff without writing.

### 4.2 `ed-connector-compile add-provider` & `add-endpoint`

* **`add-provider`:** Supports both interactive prompts and non-interactive flags (`--provider`, `--archetype`, `--base-url`, `--docs-url`, `--rps`, `--burst`, `--dry-run`, `--json`) for offline `pytest` testing. Validates `base_url` scheme (`http://` or `https://`) and `rps > 0`.
* **`add-endpoint`:** Reads the parent provider's `archetype` from `rules/providers.yaml`, skips all provider-level prompts, and accepts/prompts only `--provider`, `--endpoint`, `--path`, `--method` (`GET`/`POST`), and (for `telemetry_sink`) `--schema-ref`, plus `--dry-run` and `--json`.

### 4.3 Clean-Room Verification Against Legacy Code

When bootstrapping the initial 5 providers (`eddn`, `inara`, `spansh`, `edsm`, `capi`), `rules/providers.yaml` MUST be populated from upstream specs (`ed-translator/schemas/` + official API docs) and diffed against legacy `provider.py` / `envelope.py` / `orchestrate.py` to catch stale URLs or rate limits before switching runtime code to `_generated/providers.py`.

---

## 5. Directory Topology of Affected Files

```text
ed-connector/
├── docs/
│   └── how-to/
│       └── add_provider_or_endpoint.md     # Diataxis user guide (seed gathering + CLI usage)
├── rules/
│   └── providers.yaml                      # Target HitL-locked provider & endpoint registry
└── tools/
    └── ed-connector-compiler/              # uv workspace package (excluded from .whl)
        ├── pyproject.toml                  # Declares `ed-connector-compile` CLI entrypoint
        ├── src/
        │   └── ed_connector_compiler/
        │       ├── __init__.py
        │       ├── presets.py              # ARCHETYPE_PRESETS mapping (5 API archetypes)
        │       ├── discovery.py            # OpenAPI / JSON Schema parser & non-destructive YAML merger
        │       ├── gate.py                 # Validates rules/providers.yaml schema & archetype invariants
        │       ├── synthesizer.py          # Renders _generated/providers.py + supported_providers.md
        │       └── cli.py                  # Guided CLI: import-spec, add-provider, add-endpoint, build, check, status
        └── tests/
            ├── test_discovery_and_cli.py   # Offline tests for presets, import-spec, add-provider, add-endpoint (--dry-run)
            └── test_compiler.py            # Tests gate.py validation, synthesizer determinism, and check drift mode
```
