---
title: "EdConnector API Reference"
tags: ["reference", "api", "ed-connector", "diataxis"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
---

# `EdConnector` API Reference

## Public Exports (`ed_connector`)

* `create_connector(*, translator=None, transport=None, credentials=None, validator=None, validate_contracts=False, software_name="ed-connector", software_version="0.1.0") -> EdConnector`
* `EdConnector`:
  * `dispatch(source, provider, endpoint, *, buffered=False, validate=False) -> dict[str, Any]`
  * `query(provider, endpoint, *, path="", params=None, json=None, poll=True) -> dict[str, Any]`
  * `drain_spool(batch_size=50) -> int`
  * `supported_providers() -> tuple[ProviderId, ...]`
* **Domain Models & Exceptions:** `ProviderId`, `ProviderPolicy`, `DEFAULT_PROVIDER_POLICIES`, `ConnectorError`, `UnknownProviderError`, `ConnectorValidationError`, `ConnectorTimeoutError`.
