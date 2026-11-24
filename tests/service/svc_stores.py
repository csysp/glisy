"""Stores for the verify, replay and read-operation tests (plan 04-15): build once, copy, damage a copy.

Offline: the store is filled from the recorded history by ``gli backfill`` under a fake clock;
nothing here opens a socket. ``damage`` works through a raw ``sqlite3`` connection that drops the
guard triggers of the tables it touches, runs its statements, and recreates each trigger from its
original ``sqlite_master`` text, so only the targeted check has anything to find.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import sqlite3
from collections.abc import Iterable
from pathlib import Path

from svc_support import FakeClock

from gli import cli

METHODOLOGY = "methodology/gli-v1.0.toml"
BACKFILL_NOW = dt.datetime(2026, 12, 1, 12, 0, 0, tzinfo=dt.UTC)
_BUILT: dict[str, Path] = {}


def context(clock: FakeClock | None = None, *, env=None, transport=None) -> cli.Context:
    clock = clock or FakeClock(BACKFILL_NOW)
    return cli.Context(
        now=clock.now,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        transport=transport,
        env=env or {},
        stdout=io.StringIO(),
        stderr=io.StringIO(),
    )


def run_cli(verb_args: Iterable[str], db: Path, repo_root: Path, *, clock: FakeClock | None = None):
    """Run ``gli <verb_args> --db DB --methodology FILE``; returns ``(exit code, stdout, stderr)``."""
    ctx = context(clock)
    args = [*verb_args, "--db", str(db), "--methodology", str(repo_root / METHODOLOGY)]
    code = cli.main(args, ctx=ctx)
    return code, ctx.stdout.getvalue(), ctx.stderr.getvalue()


def backfill_store(tmp_path_factory, repo_root: Path) -> Path:
    """One store of the final prints 2026-07 to 2026-09, built once per test session."""
    if "backfill" not in _BUILT:
        db = tmp_path_factory.mktemp("svc-verify-store") / "gli.db"
        code, _out, err = run_cli(
            ["backfill", "--policy", "latest", "--recorded-history", str(repo_root), "--from", "2026-07", "--to", "2026-09"],
            db,
            repo_root,
        )
        assert code == 0, err
        _BUILT["backfill"] = db
    return _BUILT["backfill"]


def copy_store(source: Path, target: Path) -> Path:
    """A copy through the sqlite backup API (a consistent snapshot, whatever the WAL holds)."""
    src = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return target


def file_digest(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def damage(db: Path, statements: Iterable[str | tuple[str, tuple]], *, keep_triggers: Iterable[str] = ()) -> None:
    """Run ``statements`` on ``db`` with every guard trigger dropped, then recreate the triggers.

    ``keep_triggers`` names triggers that stay dropped (a deliberately dropped trigger).
    """
    raw = sqlite3.connect(db, isolation_level=None)
    try:
        triggers = raw.execute("SELECT name, sql FROM sqlite_master WHERE type = 'trigger'").fetchall()
        for name, _sql in triggers:
            raw.execute(f'DROP TRIGGER "{name}"')
        for item in statements:
            sql, params = (item, ()) if isinstance(item, str) else item
            raw.execute(sql, params)
        keep = set(keep_triggers)
        for name, sql in triggers:
            if name not in keep:
                raw.execute(sql)
    finally:
        raw.close()


def findings(stdout: str) -> list[dict]:
    """The finding lines of ``gli verify --json`` output (every line but the summary)."""
    docs = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    return [d for d in docs if not d.get("summary")]


def summary(stdout: str) -> dict:
    docs = [json.loads(line) for line in stdout.splitlines() if line.strip()]
    return next(d for d in docs if d.get("summary"))
