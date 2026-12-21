---
title: "RFC 0002: Frontier CAPI OAuth2 PKCE, Auto-Refresh Retry, & Extended Provider Gaps"
tags: ["rfc", "gaps", "oauth2", "capi", "eddn", "edsm", "ed-connector"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
status: "draft"
---

# RFC 0002: Frontier CAPI OAuth2 PKCE, Auto-Refresh Retry, & Extended Provider Gaps

## 1. Context & Problem Statement

`ed-connector` (`v0.2.0`) provides `EdConnector`, `AsyncEdConnector`, per-provider `RateLimitConfig` client pools, `OAuthRefreshCredentialAdapter`, and `JsonSchemaValidatorAdapter`. To achieve full drop-in EDMC third-party API parity, four scoped gaps remain inside `ed-connector`.

## 2. Identified Gaps

1. **Interactive Frontier CAPI OAuth2 PKCE Login & Encrypted Token Store:**
   * `OAuthRefreshCredentialAdapter` currently provides a refresh callback hook, but no interactive browser + localhost callback PKCE flow to acquire initial Frontier OAuth2 tokens or persist encrypted refresh tokens locally.
2. **Automatic 401 Retry-with-Refresh in Use Cases:**
   * `Submit*UseCase` and `Get*UseCase` do not yet catch HTTP `401 Unauthorized`, invoke `CredentialStorePort.refresh_credentials(provider)`, and retry the request once automatically.
3. **Extended Wire Envelopes & Contract Schemas (`EDDN`, `EDSM`, `CAPI`):**
   * Once `ed-translator` adds `EDDN` `commodity`, `outfitting`, `shipyard`, `navroute`, `fssdiscoveryscan`, `fssbodysignals`, plus `EDSM` and `CAPI` mappers, `EnvelopeBuilder` and `tests/contract/` must add corresponding `$schemaRef` envelopes and Draft-07 contract assertions.
4. **PEP 561 `py.typed` Marker:**
   * Add `src/ed_connector/py.typed` so downstream host applications get native `mypy` type checking.
