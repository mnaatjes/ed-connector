---
title: "How-To: Add a Third-Party Provider or Endpoint"
tags: ["how-to", "providers", "endpoints", "sdd", "ed-connector"]
created_at: "2027-01-01"
last_updated_at: "2027-01-01"
---

# How-To: Add a Third-Party Provider or Endpoint

This guide explains how to gather the minimal upstream facts for a third-party Elite Dangerous API and add it to `rules/providers.yaml` using `ed-connector-compile` (`RFC 0002`, `RFC 0003`).

---

## 1. Gather the Two Minimal Seeds

Before running the CLI, find **two pieces of information** from the provider's documentation:

### Step 1A: Locate the Contract or Docs URL (`spec_url` / `docs_url`)

1. Check if the provider publishes a machine-readable contract:
   * **OpenAPI / Swagger:** Check `<host>/openapi.json`, `<host>/swagger.json`, or their GitHub repo.
   * **JSON Schema:** Check the provider's `schemas/` repository for `$id` URLs (e.g., `EDDN`).
   * **Local fleet cache:** Check `ed-translator/schemas/` for already-staged contracts.
2. If no formal spec exists, record the provider's official API documentation URL (`docs_url`) and note the **base URL** (scheme + host, e.g. `https://inara.cz`).

### Step 1B: Identify the API Archetype (`archetype`)

Match the API to one of the five supported archetypes:

| Archetype | When to Choose | Examples |
| :--- | :--- | :--- |
| **`telemetry_sink`** | Outbound fire-and-forget `POST` with a JSON Schema `$schemaRef` envelope; no API key. | `eddn` |
| **`rpc_gateway`** | Single `POST` URL where the API key and operation live inside the JSON body (`header` + `events[]`). | `inara` |
| **`async_job_rest`** | `POST` returns `{"job": id}` and you poll `GET /results/{job_id}` until complete. | `spansh` |
| **`query_rest`** | Synchronous `GET`/`POST` endpoints with optional query/form API key. | `edsm` |
| **`oauth2_rest`** | Authenticated `GET` endpoints using `Authorization: Bearer <token>` headers. | `capi` |

---

## 2. Populate `rules/providers.yaml`

### Option A: From an OpenAPI Spec or JSON Schema (`import-spec`)

```bash
uv run ed-connector-compile import-spec \
  --provider spansh \
  --archetype async_job_rest \
  --spec ../ed-translator/schemas/spansh/openapi.json
```

This extracts `base_url`, endpoint `path`s, and HTTP `method`s automatically while applying `async_job_rest` defaults.

### Option B: Guided Interactive Prompts (`add-provider` / `add-endpoint`)

* **New provider:**

  ```bash
  uv run ed-connector-compile add-provider
  ```

* **New endpoint on an existing provider** *(inherits `archetype`, `base_url`, rate limits, and auth automatically)*:

  ```bash
  uv run ed-connector-compile add-endpoint --provider inara
  ```

---

## 3. Verify Rate Limits & Compile

1. Open `rules/providers.yaml` and confirm `requests_per_second` and `burst_capacity` match the provider's published rate limits (never guess higher than documented limits).
2. Rebuild `_generated/providers.py` and `docs/reference/derived/supported_providers.md`:

   ```bash
   uv run ed-connector-compile build
   ```

3. Run the offline drift and verification gates before committing:

   ```bash
   uv run ed-connector-compile check && uv run python scripts/verify.py
   ```
