---
title: "How to Configure Providers & Credentials"
tags: ["how-to", "credentials", "providers", "ed-connector"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
---

# How to Configure Providers & Credentials

`EnvCredentialStoreAdapter` reads provider credentials from environment variables without persisting secrets to disk or offline spools:

| Provider | Environment Variables |
| :--- | :--- |
| **EDDN** | `ED_EDDN_UPLOADER_ID` |
| **Inara** | `ED_INARA_API_KEY`, `ED_INARA_COMMANDER` |
| **Frontier CAPI** | `ED_CAPI_TOKEN` |
| **EDSM** | `ED_EDSM_API_KEY` |

For custom credential backends (such as OAuth2 token refresh stores), implement `CredentialStorePort` and pass it to `create_connector(credentials=...)`.
