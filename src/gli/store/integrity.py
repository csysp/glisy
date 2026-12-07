"""Integrity checks that do not trust the guard triggers (T-4-12).

Triggers stop ordinary statements but not DROP, so ``gli verify`` compares the live
``sqlite_master`` with the schema built from the same DDL, recomputes the SHA-256 of every
stored payload and checks every stored methodology body against its key. Each finding is a
dict with ``table`` (the object or table named), ``problem`` and, for row-level checks,
``key``.
"""

from __future__ import annotations

import hashlib
import sqlite3
import zlib
from typing import Any

from gli.store import schema

Finding = dict[str, Any]


def _normalise(sql: str | None) -> str:
    return " ".join((sql or "").split())


def _objects(conn: sqlite3.Connection) -> dict[tuple[str, str], tuple[str, str]]:
    """{(type, name): (tbl_name, normalised sql)} for every non-internal object."""
    found: dict[tuple[str, str], tuple[str, str]] = {}
    for kind, name, tbl_name, sql in conn.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite\\_%' ESCAPE '\\'"
    ):
        found[(kind, name)] = (tbl_name, _normalise(sql))
    return found


def expected_schema() -> set[tuple[str, str, str, str]]:
    """Normalised (type, name, tbl_name, sql) rows of a store built from the DDL."""
    memory = sqlite3.connect(":memory:", isolation_level=None)
    try:
        for statement in schema.DDL:
            memory.execute(statement)
        return {(k, n, t, s) for (k, n), (t, s) in _objects(memory).items()}
    finally:
        memory.close()


def schema_problems(conn: sqlite3.Connection) -> list[Finding]:
    """Compare the live store with the DDL: missing, extra and changed objects, version drift."""
    expected = {(k, n): (t, s) for k, n, t, s in expected_schema()}
    live = _objects(conn)
    findings: list[Finding] = []
    for (kind, name), definition in sorted(expected.items()):
        if (kind, name) not in live:
            findings.append({"table": name, "problem": f"missing {kind}"})
        elif live[(kind, name)] != definition:
            findings.append({"table": name, "problem": "changed definition"})
    for _kind, name in sorted(set(live) - set(expected)):
        findings.append({"table": name, "problem": "unexpected object"})
    version = int(conn.execute("PRAGMA user_version").fetchone()[0])
    if version != schema.SCHEMA_VERSION:
        findings.append(
            {
                "table": "(store)",
                "problem": f"schema version {version} differs from {schema.SCHEMA_VERSION}",
            }
        )
    return findings


def payload_problems(conn: sqlite3.Connection) -> list[Finding]:
    """Recompute the SHA-256 of each decompressed payload and compare it with its key."""
    findings: list[Finding] = []
    for key, body, size in conn.execute("SELECT sha256, body, size FROM raw_payload ORDER BY sha256"):
        try:
            data = zlib.decompress(body)
        except (zlib.error, TypeError):
            findings.append(
                {"table": "raw_payload", "key": key, "problem": "payload cannot be decompressed"}
            )
            continue
        if hashlib.sha256(data).hexdigest() != key:
            findings.append(
                {"table": "raw_payload", "key": key, "problem": "payload hash differs from key"}
            )
        elif len(data) != size:
            findings.append(
                {"table": "raw_payload", "key": key, "problem": "payload size differs from record"}
            )
    return findings


def methodology_problems(
    conn: sqlite3.Connection,
    file_bytes: bytes | None = None,
    *,
    version: str | None = None,
) -> list[Finding]:
    """Check each stored methodology body against its key and, optionally, against a file.

    With ``file_bytes`` alone the file must be one of the stored bodies. With ``version`` as
    well, the file must equal the stored body of that version.
    """
    findings: list[Finding] = []
    stored: dict[str, tuple[str, bytes]] = {}
    for key, ver, body in conn.execute("SELECT sha256, version, body FROM methodology ORDER BY sha256"):
        stored[key] = (ver, bytes(body))
        if hashlib.sha256(bytes(body)).hexdigest() != key:
            findings.append(
                {"table": "methodology", "key": key, "problem": "stored body hash differs from key"}
            )
    if file_bytes is not None:
        digest = hashlib.sha256(file_bytes).hexdigest()
        if version is not None:
            matches = [(k, b) for k, (v, b) in stored.items() if v == version]
            if not matches:
                findings.append(
                    {"table": "methodology", "key": digest, "problem": f"version {version} is not stored"}
                )
            for key, body in matches:
                if body != file_bytes:
                    findings.append(
                        {
                            "table": "methodology",
                            "key": key,
                            "problem": "file differs from the stored body",
                        }
                    )
        elif digest not in stored or stored[digest][1] != file_bytes:
            findings.append(
                {
                    "table": "methodology",
                    "key": digest,
                    "problem": "file differs from the stored body (no stored body has its hash)",
                }
            )
    return findings
