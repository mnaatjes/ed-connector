---
title: "Risk Register: ed-connector Architecture & Third-Party API Orchestration"
tags: ["risk", "boehm-up", "ed-connector", "rfc-0001"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
traceability:
  rfcs:
    - "../rfcs/0001_ed_connector_architecture.md"
  use_cases:
    - "../use-cases/0001_ed_connector_use_cases.md"
---

# Risk Register: `ed-connector` Architecture & Third-Party API Orchestration

Risk Exposure is scored using Boehm-UP ($RE = P \times I$, where Probability $P \in [0.1, 1.0]$ and Impact $I \in [1, 10]$).

| ID | Risk Description | $P$ | $I$ | $RE$ | Mitigation Strategy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RISK-01** | **Third-Party Rate-Limit Bans / 429 Storms:** Misconfigured `RateLimitConfig` or bursty concurrent workers trigger HTTP 429/503 bans from `Inara`, `EDSM`, or `Frontier CAPI`. | 0.6 | 8 | **4.8** | Centralize conservative per-provider `RateLimitConfig` & `RetryConfig` defaults in `ProviderRegistry` and isolate clients per provider. |
| **RISK-02** | **OAuth2 Token Expiry & Credential Leakage:** Frontier CAPI bearer tokens expire mid-session or API keys leak into logs/spools. | 0.5 | 9 | **4.5** | Encapsulate token refresh in `CredentialStorePort`, redact `Authorization` / API key headers in logs, and never persist plaintext secrets to unencrypted spool files. |
| **RISK-03** | **Envelope vs. Schema Drift:** Assembled `EDDN` / `Inara` wire envelopes drift from vendor JSON Schemas or `ed-translator` updates. | 0.5 | 7 | **3.5** | Enforce `SchemaValidatorPort` (`JsonSchemaValidatorAdapter`) in CI contract tests (`tests/contract/`) and support `--dry-run` / `validate=True` pre-flight checks. |
| **RISK-04** | **Spansh Async Job Polling Hang / Timeout:** `/api/results/<job>` polling loops indefinitely or blocks worker threads when Spansh queues back up. | 0.4 | 7 | **2.8** | Enforce bounded `max_poll_attempts` and total poll timeout in `QueryProviderUseCase`, raising `ConnectorTimeoutError` cleanly. |
| **RISK-05** | **Hexagonal & Dependency Coupling:** Leaking `ed-transport` or `ed-translator` concrete types into `core/domain/` or importing `jsonschema` as a hard runtime requirement. | 0.3 | 8 | **2.4** | Isolate `ed-translator` and `ed-transport` behind `core/ports/driven/`, keep `NoopSchemaValidatorAdapter` as default, and enforce `.importlinter` + `test_boundaries.py`. |
