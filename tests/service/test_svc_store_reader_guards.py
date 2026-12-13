"""The store connection guards fail a test when one of them is removed (T-4-14, T-tnb-06, T-tnb-07).

``open_reader`` has two independent read-only guards, the file level ``mode=ro`` and the connection
level ``PRAGMA query_only``. Each alone refuses an ordinary write, so a test that only tries a write
cannot tell which guard is gone. These tests make each one observable on its own. The 0600 creation
mode lives in ``_create_private_file`` and ``open_writer``; it sits here because the guards of the
store connection belong together, and it is pinned with the umask set to 0 so that neither a changed
mode nor a removed call can hide behind the umask of the test process.

Standard library, pytest and ``gli.store`` only.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import stat
from pathlib import Path

import pytest

from gli.store import open_reader, open_writer


def digest(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def probe_store(tmp_path: Path) -> Path:
    """A store with one probe table holding one row, written through the writer and closed."""
    db = tmp_path / "gli.db"
    writer = open_writer(db)
    try:
        writer.execute("CREATE TABLE gli_probe (x INTEGER NOT NULL)")
        writer.execute("INSERT INTO gli_probe (x) VALUES (1)")
    finally:
        writer.close()
    return db


def test_the_reader_is_read_only_by_file_and_by_pragma(tmp_path):
    db = probe_store(tmp_path)
    before = digest(db)

    # Phase A, the file level. Exists for the mutation "remove ?mode=ro from the reader URI": with the
    # pragma switched off again, only the read-only open of the file still refuses the write.
    reader = open_reader(db)
    try:
        reader.execute("PRAGMA query_only=OFF")
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("INSERT INTO gli_probe (x) VALUES (2)")
        assert reader.execute("SELECT COUNT(*) FROM gli_probe").fetchone()[0] == 1
    finally:
        reader.close()
    assert digest(db) == before

    # Phase B, the pragma. Exists for the mutation "remove PRAGMA query_only=ON": a read-only file still
    # accepts a write to the temp schema, only the pragma refuses it.
    reader = open_reader(db)
    try:
        assert reader.execute("PRAGMA query_only").fetchone()[0] == 1
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("CREATE TEMP TABLE gli_scratch (x INTEGER)")
    finally:
        reader.close()
    assert digest(db) == before


def test_the_store_and_its_sidecars_are_created_private_whatever_the_umask(tmp_path):
    # Exists for the mutations "creation mode 0600 changed to 0666" and "private-file call removed": under
    # umask 0 nothing but the explicit mode keeps the three files private.
    modes: dict[str, int] = {}
    old = os.umask(0)
    try:
        writer = open_writer(tmp_path / "private.db")
        try:
            for path in sorted(tmp_path.iterdir()):
                if path.name.startswith("private.db"):
                    modes[path.name] = stat.S_IMODE(path.stat().st_mode)
        finally:
            writer.close()
    finally:
        os.umask(old)
    assert modes == {"private.db": 0o600, "private.db-wal": 0o600, "private.db-shm": 0o600}
