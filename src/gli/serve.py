"""The two process entry points: ``gli serve`` (REST, MCP over Streamable HTTP, scheduler) and ``gli mcp`` (stdio).

``gli serve`` runs uvicorn programmatically with one worker. It binds ``127.0.0.1`` unless told otherwise
(D11; the container passes ``0.0.0.0`` behind a loopback-only publish), logs through one stderr handler
that redacts secrets, turns the access log off, and runs the in-process scheduler unless ``--no-scheduler``
(D-08). Before anything else it asserts the SQLite floor (D-01, RO-4) and creates or migrates the store
under the single-run lock, waiting while another run holds it, so readers always find a file (research
Pitfall 8).

Only the standard library is imported at module load: the cold start of other verbs never pays for the
web stack, and the web libraries are imported inside the entry points. The MCP SDK is reached only
through ``gli.mcp_server`` (D10).
"""

from __future__ import annotations

import argparse
import logging
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING, Any

from gli.cli import EXIT_BUSY, EXIT_FAULT

if TYPE_CHECKING:
    from gli.cli import Context
    from gli.config import Settings

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
MIN_TICK_MINUTES = 1.0
MAX_TICK_MINUTES = 1440.0
LOCK_ATTEMPTS = 30
LOCK_WAIT_S = 2.0
HANDLER_MARK = "_gli_serve"

log = logging.getLogger("gli.serve")


# ---------------------------------------------------------------------------
# arguments
# ---------------------------------------------------------------------------


def _port(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a whole number from 1 to 65535") from None
    if not 1 <= value <= 65535:
        raise argparse.ArgumentTypeError("must be a whole number from 1 to 65535")
    return value


def _tick_minutes(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a number of minutes") from None
    if not MIN_TICK_MINUTES <= value <= MAX_TICK_MINUTES:
        raise argparse.ArgumentTypeError(f"must be from {MIN_TICK_MINUTES:g} to {MAX_TICK_MINUTES:g} minutes")
    return value


def serve_arguments(parser) -> None:
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"address to bind (default {DEFAULT_HOST}, loopback only)")
    parser.add_argument("--port", type=_port, default=DEFAULT_PORT, help=f"port to listen on (default {DEFAULT_PORT})")
    parser.add_argument("--no-scheduler", action="store_true", help="do not run the in-process scheduler")
    parser.add_argument(
        "--tick-minutes",
        type=_tick_minutes,
        default=None,
        help="scheduler tick in minutes (default GLI_TICK_MINUTES, else 15)",
    )


# ---------------------------------------------------------------------------
# shared start-up helpers
# ---------------------------------------------------------------------------


def _configure_logging(ctx: Context) -> None:
    """One stderr handler on the root logger at WARNING, then secret redaction on every handler.

    Runs before any module that logs is imported (the MCP SDK configures logging when it is built, and on
    stdio nothing but the protocol may reach stdout).
    """
    from gli import redact

    root = logging.getLogger()
    for handler in list(root.handlers):
        if getattr(handler, HANDLER_MARK, False):
            root.removeHandler(handler)
    handler = logging.StreamHandler(ctx.stderr)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    setattr(handler, HANDLER_MARK, True)
    root.addHandler(handler)
    root.setLevel(logging.WARNING)
    logging.getLogger("mcp").setLevel(logging.WARNING)
    redact.install_log_redaction()


def _load_settings(args: Any, ctx: Context) -> Settings | None:
    from gli.config import ConfigError, load_settings

    try:
        return load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:  # the text names variables, never values
        ctx.stderr.write(f"gli: {exc}\n")
        return None


def _prepare_store(settings: Settings, ctx: Context) -> int | None:
    """Assert the SQLite floor, then create or migrate the store under the single-run lock.

    Returns None when serving can go on, else the exit code. A held lock (a host-cron ``gli run``) is
    waited out: up to ``LOCK_ATTEMPTS`` tries ``LOCK_WAIT_S`` apart through ``ctx.sleep``; after that
    serving goes on when the store file already exists and stops with exit 4 when it does not.
    """
    from gli.lock import Busy, single_run_lock
    from gli.store.db import (
        MIN_SQLITE,
        SqliteTooOld,
        StoreVersionError,
        assert_sqlite_floor,
        open_writer,
    )

    try:
        assert_sqlite_floor(allow_below_floor=settings.allow_old_sqlite)
    except SqliteTooOld:
        have = ".".join(str(part) for part in sqlite3.sqlite_version_info)
        floor = ".".join(str(part) for part in MIN_SQLITE)
        ctx.stderr.write(f"gli: SQLite {have} is older than the required {floor}\n")
        return EXIT_FAULT
    for attempt in range(1, LOCK_ATTEMPTS + 1):
        try:
            with single_run_lock(settings.db_path):
                open_writer(settings.db_path, allow_below_floor=settings.allow_old_sqlite).close()
            return None
        except Busy:
            if attempt < LOCK_ATTEMPTS:
                ctx.sleep(LOCK_WAIT_S)
        except StoreVersionError as exc:  # the text names schema versions only
            ctx.stderr.write(f"gli: {exc}\n")
            return EXIT_FAULT
    if Path(settings.db_path).is_file():
        return None
    ctx.stderr.write("gli: the store could not be created because another run holds the single-run lock\n")
    return EXIT_BUSY


# ---------------------------------------------------------------------------
# gli serve
# ---------------------------------------------------------------------------


def _scheduler_class() -> Any:
    """The scheduler class; a function so tests can substitute a stand-in."""
    from gli.scheduler import Scheduler

    return Scheduler


def _run_server(config: Any) -> None:
    """Run uvicorn until it is stopped; module-level so tests replace it and never bind a socket."""
    import uvicorn

    uvicorn.Server(config).run()


def serve_main(args, ctx: Context) -> int:
    _configure_logging(ctx)
    settings = _load_settings(args, ctx)
    if settings is None:
        return EXIT_FAULT
    failed = _prepare_store(settings, ctx)
    if failed is not None:
        return failed

    import uvicorn

    from gli import api, webhook
    from gli.operations import Ops

    def after_run(report: Any) -> None:
        webhook.notify_after_run(report, settings, ctx)

    ops = Ops(settings, ctx, after_run=after_run)
    scheduler = None
    if not args.no_scheduler:
        minutes = settings.tick_minutes if args.tick_minutes is None else args.tick_minutes
        scheduler = _scheduler_class()(
            settings=settings,
            ctx=ctx,
            tick_seconds=minutes * 60,
            notify=after_run,
            notify_fault=lambda code: webhook.notify_run_fault(code, settings, ctx),
        )
    app = api.build_app(ops, scheduler=scheduler)
    config = uvicorn.Config(
        app,
        host=args.host,
        port=args.port,
        workers=1,
        log_config=None,
        access_log=False,
        server_header=False,
        proxy_headers=False,
        lifespan="on",
    )
    state = "off" if scheduler is None else "on"
    ctx.stderr.write(f"gli serve: listening on http://{args.host}:{args.port} (scheduler {state})\n")
    _run_server(config)
    return 0


__all__ = ["serve_arguments", "serve_main"]
