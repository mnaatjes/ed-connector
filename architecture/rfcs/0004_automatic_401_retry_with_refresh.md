---
title: "RFC 0004: Automatic 401 Retry-with-Refresh in Connector Use Cases"
tags: ["rfc", "oauth2", "retry", "orchestrate", "ed-connector"]
created_at: "2027-01-01"
last_updated_at: "2027-01-01"
---

# RFC 0004: Automatic 401 Retry-with-Refresh in Connector Use Cases

* **Status:** Draft
* **Date:** 2027-01-01
* **Author:** `@mnaatjes`
* **Supersedes:** Gap 2 of `architecture/rfcs/0002_oauth2_pkce_and_extended_provider_gaps.md`

---

## 1. Context & Problem Statement

`SubmitProviderEventUseCase` and `GetProviderQueryUseCase` (along with their async counterparts) read credentials via `CredentialStorePort.get_credentials(provider)`, but do not currently handle expired OAuth2 bearer tokens (`HTTP 401 Unauthorized`) transparently.

When an upstream API (such as Frontier `capi`) rejects an expired `bearer_token` with `401`, callers must currently catch the failure and trigger a refresh manually.

---

## 2. Proposed Architecture

### 2.1 Bounded Single-Retry Refresh Flow

In `src/ed_connector/core/use_cases/orchestrate.py` (and async use cases):

1. Check `PROVIDER_SPECS[provider].auth_mode` (from `_generated/providers.py`).
2. Execute the outbound `post` / `get` call.
3. If `RemoteTransportPort` raises an authentication/401 error (dedicated `ConnectorAuthError` with `status_code == 401`) and `auth_mode == AuthMode.BEARER_OAUTH2`:
   - Invoke `self._credentials.refresh_credentials(provider)` once.
   - Rebuild the `Authorization: Bearer <token>` header from the refreshed credentials.
   - Retry the transport request **at most once**.
4. If the retry still returns `401` (or `refresh_credentials` fails), propagate `ConnectorAuthError` without looping.

---

## 3. Acceptance Criteria

1. Unit tests verify `401` -> `refresh_credentials` -> single retry succeeds for both sync and async `Submit*` / `Get*` use cases.
2. Unit tests verify a second `401` raises `ConnectorAuthError` without infinite refresh loops.
3. Non-OAuth providers (`auth_mode != bearer_oauth2`) do not trigger `refresh_credentials` on `401`.
