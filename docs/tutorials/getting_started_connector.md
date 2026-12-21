---
title: "Getting Started with EdConnector"
tags: ["tutorial", "ed-connector", "quickstart", "diataxis"]
created_at: "2026-12-21"
last_updated_at: "2026-12-21"
---

# Getting Started with `EdConnector`

## 1. Create a Connector

```python
from ed_connector import create_connector

connector = create_connector(validate_contracts=True)
print(connector.supported_providers())
```

## 2. Dispatch an Outbound Event

```python
connector.dispatch(
    {
        "event": "FSDJump",
        "timestamp": "2026-12-21T18:00:00Z",
        "StarSystem": "Sol",
        "StarPos": [0, 0, 0],
    },
    provider="eddn",
    endpoint="journal",
    validate=True,
)
```

## 3. Query a Third-Party Endpoint

```python
route = connector.query(
    "spansh",
    "post_route_response",
    path="/route",
    json={"from": "Sol", "to": "Colonia"},
)
```
