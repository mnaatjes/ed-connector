---
title: "How to Compile and Verify the Provider Registry"
tags: ["how-to", "sdd", "cli", "providers", "ed-connector-compile"]
created_at: "2027-01-01"
last_updated_at: "2027-01-01"
---

# How to Compile and Verify the Provider Registry

Use `ed-connector-compile` to validate `rules/providers.yaml` and regenerate `src/ed_connector/_generated/providers.py` and `docs/reference/derived/supported_providers.md`.

## Prerequisites

Install the workspace tool package into the local virtual environment:

```bash
uv sync --all-extras --all-packages --locked
```

## 1. Edit `rules/providers.yaml`

Update `rules/providers.yaml` under `providers.<provider_id>` and `endpoints.<endpoint_id>`. Every provider requires an `archetype` (`telemetry_sink`, `rpc_gateway`, `async_job_rest`, `query_rest`, or `oauth2_rest`) and a `base_url`:

- `telemetry_sink` endpoints require `schema_ref`.
- `async_job_rest` providers require `async_poll_path`.

## 2. Build Generated Artifacts

Run `build` to validate `rules/providers.yaml` and write the generated files:

```bash
uv run ed-connector-compile build
```

## 3. Check for Drift

Run `check` (exit `0` when in sync, exit `1` on drift, exit `2` on validation error):

```bash
uv run ed-connector-compile check
```

## 4. Inspect Status or Machine-Readable Output

Use `status`, `--json`, or `-V`/`--version`:

```bash
uv run ed-connector-compile --json status
uv run ed-connector-compile --version
```

## 5. Run Full Quality Gates

Before committing changes to `rules/providers.yaml` or `tools/ed-connector-compiler/`, run the repository verification suite:

```bash
uv run python scripts/verify.py
```
