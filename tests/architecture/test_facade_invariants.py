"""Standardized facade compliance tests (FAC-01, FAC-03, FAC-10)."""

from __future__ import annotations

from pathlib import Path

import ed_connector


def test_facade_invariants_fac01_fac03_fac10() -> None:
    """FAC-01, FAC-03, FAC-10: __all__ sorted, AsyncEdConnector lifecycle, no cli_health."""
    assert "__version__" in ed_connector.__all__
    assert list(ed_connector.__all__) == sorted(ed_connector.__all__)
    assert hasattr(ed_connector.AsyncEdConnector, "aclose")
    assert hasattr(ed_connector.AsyncEdConnector, "__aenter__")
    assert hasattr(ed_connector.AsyncEdConnector, "__aexit__")
    cli_health = Path(ed_connector.__file__).parent / "adapters" / "driving" / "cli_health.py"
    assert not cli_health.exists()
