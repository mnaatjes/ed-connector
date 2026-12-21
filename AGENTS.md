# AGENTS.md — `ed-connector`

Third-party *Elite Dangerous* API orchestration and connector client (`EDDN`, `Inara`, `Spansh`, `EDSM`, `Frontier CAPI`) built on `ed-translator` and `ed-transport`.

## 1. Scope & Fleet Dependencies

* **`ed-translator`:** Bidirectional schema/enum/unit translation (`to_vendor()`, `from_vendor()`).
* **`ed-transport`:** Resilient HTTP dispatch, token-bucket rate limiting, retries, offline spooling, and fleet logging (`create_transport_client()`, `create_async_transport_client()`, `configure_fleet_logging()`).
* **`ed-connector` Ownership:** Per-provider registry (base URLs, auth headers, `RateLimitConfig`, `RetryConfig`, `SpoolConfig`), Frontier CAPI OAuth2 token lifecycle, and outbound/inbound orchestration.

## 2. Verification & Quality Gates

```bash
uv run python scripts/verify.py
```

## 3. Architectural Invariants

* Hexagonal boundaries enforced by `.importlinter` and `tests/architecture/test_boundaries.py`.
* `core/domain/` dataclasses require `__post_init__`; driving ports inherit `DrivingPort`; use cases start with an imperative verb and end with `UseCase`.
