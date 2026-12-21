# AGENTS.md — `ed-connector`

Third-party *Elite Dangerous* API orchestration and connector client (`EDDN`, `Inara`, `Spansh`, `EDSM`, `Frontier CAPI`) built on `ed-translator` (`v0.5.0`) and `ed-transport` (`v0.3.0`).

## 1. Runtime Facade (`src/ed_connector/`)

* **Import:** `from ed_connector import AsyncEdConnector, ConnectorError, ConnectorTimeoutError, ConnectorValidationError, EdConnector, JsonSchemaValidatorAdapter, OAuthRefreshCredentialAdapter, ProviderId, ProviderPolicy, UnknownProviderError, create_async_connector, create_connector`
* **Instantiate:** `connector = create_connector()` (sync) or `async with create_async_connector() as connector:` (async); per-provider `RateLimitConfig` & `RetryConfig` are isolated per `ProviderId`.
* **Methods:**
  * `dispatch` / `dispatch_async(source, provider, endpoint, *, buffered=False, validate=False) -> dict[str, Any]`
  * `query` / `query_async(provider, endpoint, *, path="", params=None, json=None, poll=True) -> dict[str, Any]`
  * `drain_spool` / `drain_spool_async(batch_size=50, *, provider=None) -> int`
  * `supported_providers() -> tuple[ProviderId, ...]` — returns `(EDDN, INARA, SPANSH, EDSM, CAPI)`.

## 2. Environment Credentials & Scripts

* **EDDN:** `ED_EDDN_UPLOADER_ID`
* **Inara:** `ED_INARA_API_KEY`, `ED_INARA_COMMANDER`
* **Frontier CAPI:** `ED_CAPI_TOKEN`, `ED_CAPI_REFRESH_TOKEN` (`OAuthRefreshCredentialAdapter`)
* **EDSM:** `ED_EDSM_API_KEY`
* **Live Read-Only Smoke Probe:** `uv run python scripts/smoke_spansh_query.py`

## 3. Verification & Quality Gates

```bash
uv run python scripts/verify.py
```

## 4. Architectural Invariants (Do Not Violate)

* **Port Isolation:** `ed-translator` and `ed-transport` are imported strictly inside `adapters/driven/` and `bootstrap/`, never in `core/`.
* **Hexagonal Boundaries:** Enforced by `.importlinter` (5 contracts) and `tests/architecture/test_boundaries.py`:
  * `core/domain/` dataclasses require `__post_init__`; domain exceptions must directly inherit `DomainError`.
  * Port names must end with `Port` without technology keywords (`Http`, `Sql`, etc.), and every driven port requires a matching `Fake*Adapter` in `tests/doubles/`.
  * Use cases must start with an imperative verb (`Submit`, `Get`, `Process`, etc.) and end with `UseCase`.
* **Docs Index:** See `docs/reference/connector_api.md` (API), `docs/how-to/configure_providers_and_credentials.md` (credentials), and `architecture/adr/0001_ed_connector_architecture.md`.
