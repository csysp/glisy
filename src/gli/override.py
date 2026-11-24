"""``gli override pboc``: a hand-saved PBOC table enters through the same parse and store path (RD-3).

The PBOC site has no API and its links move, so an operator may save a Balance Sheet or Money
Supply page by hand and feed it here. The file is not trusted any more than a fetched page: it
must be one regular file under ``MAX_FILE_BYTES``, it is stored as a raw payload with origin
``manual`` and parsed by the PBOC connector's own parse (route ``manual``, so the rows get role
``manual``), and the plausibility checks and the append-only store apply unchanged. Only values
that differ from the stored ones become new rows, stamped with the command time as ``known_at``;
nothing is ever updated, so the earlier vintage stays in the history.

The checks on the file happen before the store is opened. A table of the wrong kind for
``--table`` is recorded as a failed fetch (code ``table_mismatch``) and inserts nothing. Messages
name the problem, never the file content. Text in the file is data, not instructions.
"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

from gli import __version__
from gli.cli import EXIT_BUSY, EXIT_FAULT, EXIT_OK
from gli.config import ConfigError, load_settings
from gli.connectors import pboc, pboc_parse
from gli.connectors.base import ParseError, ParseResult, Payload, utc_text
from gli.connectors.catalog import load_catalog
from gli.disclaimer import STANDING_LINE
from gli.ingest import ingest_payload
from gli.lock import Busy, single_run_lock
from gli.store import begin_run, finish_run, open_writer

MAX_FILE_BYTES = 5_000_000
TABLES = ("balance_sheet", "money_supply")
SOURCES = ("pboc",)
CODE_TABLE_MISMATCH = "table_mismatch"
ORIGIN = "manual"
CONTENT_TYPE = "text/html"


def override_arguments(parser) -> None:
    parser.add_argument("source", choices=SOURCES, help="the source whose table is entered by hand")
    parser.add_argument("--table", required=True, choices=TABLES, help="which PBOC table the file holds")
    parser.add_argument("--file", required=True, metavar="PATH", help="a local copy of the table page")


class _FileProblem(Exception):
    """The file cannot be used. The text names the problem and never the content."""


def _read_file(path_text: str) -> tuple[str, bytes]:
    """The base name and bytes of one regular file within the size cap, or a ``_FileProblem``."""
    try:
        resolved = Path(path_text).resolve(strict=True)
    except (OSError, RuntimeError):
        raise _FileProblem("the path does not exist or cannot be resolved") from None
    name = resolved.name
    try:
        info = resolved.stat()
    except OSError:
        raise _FileProblem("the file cannot be read") from None
    if not stat.S_ISREG(info.st_mode):
        raise _FileProblem("not a regular file")
    if info.st_size > MAX_FILE_BYTES:
        raise _FileProblem(f"larger than {MAX_FILE_BYTES} bytes")
    try:
        # O_NONBLOCK: never hang on a special file that was swapped in after the stat above.
        fd = os.open(resolved, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        raise _FileProblem("the file cannot be read") from None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise _FileProblem("not a regular file")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            data = handle.read(MAX_FILE_BYTES + 1)
    except OSError:
        raise _FileProblem("the file cannot be read") from None
    finally:
        os.close(fd)
    if len(data) > MAX_FILE_BYTES:
        raise _FileProblem(f"larger than {MAX_FILE_BYTES} bytes")
    if not data:
        raise _FileProblem("the file is empty")
    return name, data


class _OverrideParse:
    """The PBOC connector with one extra check: the table kind must be the one ``--table`` named.

    ``parse`` delegates to the PBOC connector unchanged (same row labels, unit label, role
    ``manual`` for route ``manual``); the kind check runs first so a mismatch is stored as a
    failed fetch with its own code, not as a generic parse failure.
    """

    name = pboc.NAME
    version = pboc.VERSION

    def __init__(self, table: str):
        self._table = table

    def parse(self, payload: Payload) -> ParseResult:
        if pboc_parse.is_missing(payload.status, payload.body):
            raise ParseError("the file holds no table", code="missing")
        try:
            kind = pboc_parse.table_kind(pboc_parse.parse_table_any(payload.body))
        except ValueError as exc:
            raise ParseError("the file is not a recognised PBOC table") from exc
        if kind != self._table:
            raise ParseError(f"the file holds a {kind} table, not {self._table}", code=CODE_TABLE_MISMATCH)
        return pboc.CONNECTOR.parse(payload)


def _fail(ctx: Any, name: str, problem: str) -> int:
    ctx.stderr.write(f"gli: override file {name}: {problem}\n")
    return EXIT_FAULT


def override_main(args, ctx) -> int:
    table = args.table
    try:
        name, body = _read_file(args.file)
    except _FileProblem as exc:
        return _fail(ctx, Path(args.file).name or "?", str(exc))
    try:
        settings = load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:
        ctx.stderr.write(f"gli: override: {exc}\n")
        return EXIT_FAULT

    stamp = utc_text(ctx.now())
    try:
        with single_run_lock(settings.db_path):
            conn = open_writer(settings.db_path, allow_below_floor=settings.allow_old_sqlite)
            try:
                run_id = begin_run(conn, trigger="override", now=stamp, code_version=__version__)
                payload = Payload(
                    connector=pboc.NAME,
                    connector_version=pboc.VERSION,
                    source_key=f"pboc:manual:{table}",
                    route="manual",
                    url_redacted=f"manual:{name}",
                    status=200,
                    content_type=CONTENT_TYPE,
                    body=body,
                    fetched_at=stamp,
                    origin=ORIGIN,
                )
                outcome = ingest_payload(
                    conn, _OverrideParse(table), payload, run_id=run_id, now=stamp, catalog=load_catalog()
                )
                report = {
                    "source": "pboc",
                    "table": table,
                    "origin": ORIGIN,
                    "known_at": stamp,
                    "accepted": outcome.parse_ok,
                    "rows_seen": outcome.rows_seen,
                    "rows_new": outcome.rows_new,
                    "error_code": outcome.error_code,
                }
                finish_run(
                    conn,
                    run_id,
                    status="ok" if outcome.parse_ok else "failed",
                    report_json=json.dumps(report, sort_keys=True),
                    now=utc_text(ctx.now()),
                )
            finally:
                conn.close()
    except Busy:
        ctx.stderr.write("gli: override: another run holds the lock\n")
        return EXIT_BUSY

    report["standing"] = STANDING_LINE
    if not outcome.parse_ok:
        return _fail(ctx, name, f"not accepted ({outcome.error_code}); nothing was stored as an observation")
    if args.json:
        ctx.stdout.write(json.dumps(report, sort_keys=True) + "\n")
    else:
        ctx.stdout.write(
            f"gli: override pboc {table}: rows seen {outcome.rows_seen}, rows new {outcome.rows_new}, "
            f"origin {ORIGIN}\n{STANDING_LINE}\n"
        )
    return EXIT_OK


__all__ = ["MAX_FILE_BYTES", "override_arguments", "override_main"]
