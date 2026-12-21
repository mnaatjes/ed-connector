---
title: "Connector Orchestration & Contract Validation"
tags: ["explanation", "architecture", "validation", "ed-connector"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
---

# Connector Orchestration & Contract Validation

`ed-connector` separates **orchestration** from both **translation** (`ed-translator`) and **HTTP mechanics** (`ed-transport`):

1. `ed-translator` converts domain objects into normalized vendor dictionaries and fails loudly via `TranslationError`.
2. `EnvelopeBuilder` wraps those payloads into provider wire envelopes (`EDDN` `$schemaRef`/`header`/`message`, `Inara` `header`/`events[]`).
3. `SchemaValidatorPort` validates assembled envelopes when `validate=True` (CI contract tests or `--dry-run`) while defaulting to `NoopSchemaValidatorAdapter` in production.
4. `ed-transport` executes rate-limited HTTP dispatch, retries, and offline spooling.
