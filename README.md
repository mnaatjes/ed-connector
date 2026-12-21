# ed-connector

[![Version](https://img.shields.io/badge/version-v0.2.0-blue.svg)](CHANGELOG.md)

Third-party *Elite Dangerous* API orchestration and connector client (`EDDN`, `Inara`, `Spansh`, `EDSM`, `Frontier CAPI`) built on `ed-translator` (`v0.5.0`) and `ed-transport` (`v0.3.0`).

## Capabilities

* **Sync & Async Facades:** `EdConnector` (`create_connector()`) and `AsyncEdConnector` (`create_async_connector()`).
* **Per-Provider Client Isolation:** Lazy `TransportClient` / `AsyncTransportClient` pools wired with each provider's `RateLimitConfig` and `RetryConfig` (`DEFAULT_PROVIDER_POLICIES`).
* **Bidirectional Orchestration:** Translates payloads via `ed-translator`, wraps provider wire envelopes (`EDDN`, `Inara`), polls Spansh async jobs (`/results/<job>`) with bounded timeouts, and dispatches/spools via `ed-transport`.
* **Credentials & OAuth2:** `EnvCredentialStoreAdapter` and `OAuthRefreshCredentialAdapter` with zero secret persistence in offline spools.
* **Contract Validation:** `NoopSchemaValidatorAdapter` (default production), `EnvelopeContractValidatorAdapter`, and optional Draft-07 `JsonSchemaValidatorAdapter` (`ed-connector[validation]`).

## Quickstart

```python
from ed_connector import create_connector

connector = create_connector(validate_contracts=True)
sol = connector.query("spansh", "get_system_id64_response", path="/system/10477373803", poll=False)
```

## Verification & Live Smoke Probe

```bash
# Run offline quality & hexagonal boundary gates
uv run python scripts/verify.py

# Run live read-only Spansh smoke probe (Sol)
uv run python scripts/smoke_spansh_query.py
```

## Documentation

* **Agent Manifest:** [AGENTS.md](AGENTS.md)
* **API Reference:** [docs/reference/connector_api.md](docs/reference/connector_api.md)
* **Credentials Guide:** [docs/how-to/configure_providers_and_credentials.md](docs/how-to/configure_providers_and_credentials.md)
* **Architecture & ADRs:** [architecture/adr/](architecture/adr/)
