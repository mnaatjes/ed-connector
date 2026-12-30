# Context & Developer Guide: `ed-connector`

Third-party Elite Dangerous API orchestration and connector client built on ed-translator and ed-transport

## Tooling & Verification Commands

```bash
.venv/bin/ruff check .
.venv/bin/mypy src/ scripts/ tests/
.venv/bin/lint-imports
.venv/bin/pytest
```

## Public Surfaces & Availability

* **Python Interpreter:** `.venv/bin/python` (`Python >=3.13`)
* **Facade (`__all__`):** 14 exports (`AsyncEdConnector, ConnectorError, ConnectorTimeoutError, ConnectorValidationError, DEFAULT_PROVIDER_POLICIES, EdConnector`, ...)
* **CLI:** None
* **MCP:** None

## Key Documentation Paths

* `docs/explanation/connector_orchestration_and_validation.md`
* `docs/how-to/configure_providers_and_credentials.md`
* `docs/reference/connector_api.md`
* `docs/reference/hexagonal_rules.md`
* `docs/tutorials/getting_started_connector.md`
* `architecture/adr/0001_ed_connector_architecture.md`
* `architecture/adr/0002_per_provider_clients_async_facade_and_contract_validation.md`
* `architecture/designs/0001_ed_connector_sdd.md`
* `architecture/designs/0002_connector_v020_sdd.md`
* `architecture/rfcs/0001_ed_connector_architecture.md`
