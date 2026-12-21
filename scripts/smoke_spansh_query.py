#!/usr/bin/env python3
"""Out-of-band read-only live smoke probe querying Spansh /system/{id64} via EdConnector."""

from __future__ import annotations

import json
import sys

from ed_connector import create_connector

SOL_ID64 = 10477373803


def main() -> int:
    connector = create_connector()
    result = connector.query(
        "spansh",
        "get_system_id64_response",
        path=f"/system/{SOL_ID64}",
        poll=False,
    )
    print(json.dumps(result, indent=2)[:800])
    return 0


if __name__ == "__main__":
    sys.exit(main())
