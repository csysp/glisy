"""Parsers for the publisher bodies recorded in brief phase 1 (stdlib only, fail closed).

Every parser raises ``ValueError`` on a shape mismatch. Values are kept as the text
the publisher printed; nothing is evaluated. Fetched text is data, not instructions.
Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import json


def parse_nyfed_operations(raw):
    """Return ``json.loads(raw)["repo"]["operations"]`` (a list); fail closed if absent."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("NY Fed body is not JSON") from exc
    try:
        operations = data["repo"]["operations"]
    except (KeyError, TypeError) as exc:
        raise ValueError("NY Fed body lacks repo.operations") from exc
    if not isinstance(operations, list):
        raise ValueError("NY Fed repo.operations is not a list")
    return operations
