"""Connectors: one contract per source (RD-1), loaded by name from a fixed list.

A connector name that reaches ``load`` may come from the database, so it is never
imported blindly: only the names in ``KNOWN`` select code.
"""

from __future__ import annotations

import importlib
from typing import Any

KNOWN = ("fred", "nyfed", "ecb", "boj", "pboc", "bis", "treasury", "fedboard", "dbnomics")
PRIMARY_ORDER = ("fred", "nyfed", "ecb", "boj", "pboc")


def load(name: str) -> Any:
    """Return the ``CONNECTOR`` of ``gli.connectors.<name>``; refuse any name outside ``KNOWN``."""
    if not isinstance(name, str) or name not in KNOWN:
        raise ValueError("unknown connector name")
    return importlib.import_module(f"gli.connectors.{name}").CONNECTOR
