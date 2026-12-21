# AGENTS.md — `ed-connector`

Third-party *Elite Dangerous* API orchestration and connector client (`EDDN`, `Inara`, `Spansh`, `EDSM`, `Frontier CAPI`) built on `ed-translator` (`v0.5.0`) and `ed-transport` (`v0.3.0`).

## 1. Runtime Facade (`src/ed_connector/`)

* **Import:** `from ed_connector import ConnectorError, ConnectorTimeoutError, ConnectorValidationError, EdConnector, ProviderId, ProviderPolicy, UnknownProviderError, create_connector`
* **Instantiate:** `connector = create_connector(validate_contracts=False, software_name="ed-connector", software_version="0.1.0")`
* **Methods:**
  * `connector.dispatch(source: Any, provider: str, endpoint: str, *, buffered: bool = False, validate: bool = False) -> dict[str, Any]` — translates via `ed-translator.to_vendor()`, wraps provider wire envelope (`EDDN` `$schemaRef`/`header`/`message`, `Inara` `header`/`events[]`), optionally validates via `SchemaValidatorPort`, and dispatches via `ed-transport`.
  * `connector.query(provider: str, endpoint: str, *, path: str = "", params: dict[str, Any] | None = None, json: Any = None, poll: bool = True) -> dict[str, Any]` — queries via `ed-transport`, polls Spansh `/results/<job>` up to bounded attempts (`ConnectorTimeoutError` on timeout), and translates via `ed-translator.from_vendor()`.
  * `connector.drain_spool(batch_size: int = 50) -> int` — flushes offline buffered requests.
  * `connector.supported_providers() -> tuple[ProviderId, ...]` — returns `(EDDN, INARA, SPANSH, EDSM, CAPI)`.

## 2. Environment Credentials (`EnvCredentialStoreAdapter`)

* **EDDN:** `ED_EDDN_UPLOADER_ID`
* **Inara:** `ED_INARA_API_KEY`, `ED_INARA_COMMANDER`
* **Frontier CAPI:** `ED_CAPI_TOKEN`
* **EDSM:** `ED_EDSM_API_KEY`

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
