---
title: "RFC 0003: Frontier CAPI OAuth2 PKCE Login & Encrypted Token Store"
tags: ["rfc", "oauth2", "pkce", "capi", "security", "ed-connector"]
created_at: "2027-01-01"
last_updated_at: "2027-01-01"
---

# RFC 0003: Frontier CAPI OAuth2 PKCE Login & Encrypted Token Store

* **Status:** Draft
* **Date:** 2027-01-01
* **Author:** `@mnaatjes`
* **Supersedes:** Gap 1 of `architecture/rfcs/0002_oauth2_pkce_and_extended_provider_gaps.md`

---

## 1. Context & Problem Statement

`OAuthRefreshCredentialAdapter` currently exposes a refresh callback hook for Frontier Companion API (`capi`) tokens, but `ed-connector` lacks:

1. An interactive browser + localhost callback OAuth2 **PKCE** (`S256`) login flow to acquire initial Frontier `access_token` and `refresh_token` credentials.
2. An encrypted local token store to persist refresh tokens safely across application restarts.

Because `capi` uses `auth_mode: bearer_oauth2` (declared in `rules/providers.yaml`), credential acquisition and storage remain runtime adapter responsibilities outside the Spec-Driven codegen pipeline.

---

## 2. Proposed Architecture

### 2.1 Interactive PKCE Flow (`CapiPkceAuthAdapter`)

1. Generate a cryptographically random `code_verifier` and `S256` `code_challenge` plus random `state`.
2. Bind an ephemeral `127.0.0.1:<port>` HTTP callback listener.
3. Open the Frontier authorization URL (`https://auth.frontierstore.net/auth`) in the user's browser or emit the URL for headless display.
4. Exchange the returned authorization `code` + `code_verifier` at `https://auth.frontierstore.net/token` for `access_token`, `refresh_token`, and `expires_in`.

### 2.2 Encrypted Token Store (`EncryptedTokenStoreAdapter`)

- Persist tokens under XDG config/data paths (`platformdirs`) using authenticated encryption (Fernet / AES-GCM) keyed from OS keyring (`keyring`) or a caller-supplied passphrase/key provider.
- Never store plaintext `access_token` or `refresh_token` values in `rules/providers.yaml`, `.env` files, or logs.

---

## 3. Acceptance Criteria

1. Unit tests verify PKCE `code_challenge` generation, `state` mismatch rejection, and token exchange using a local mock HTTP server.
2. Unit tests verify encrypted token round-trip persistence and rejection of tampered ciphertext.
3. `lint-imports` boundaries keep HTTP/crypto/keyring dependencies in `adapters/driven/`, never `core/domain/`.
