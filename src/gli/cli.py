"""Argparse dispatcher for the gli verbs (D-06).

Only the standard library is imported at module load, so ``gli latest --json`` has a fast
cold start: a verb module (and pandas, numpy, httpx2 behind it) is imported only after
the verb is chosen. Each verb module provides ``<prefix>_arguments(parser)`` and
``<prefix>_main(args, ctx) -> int``. Every verb takes its clock, sleep and transport only
from the ``Context`` so tests inject a fake clock and never wait.

Exit codes: 0 ok, 1 fault or verify mismatch, 2 a run completed with connector failures,
3 no print yet for the requested period (the operation verbs; ``latest`` answers 0 with a message),
4 the single-run lock is held, 64 usage error (argparse's own 2 is never used).
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, TextIO

from gli import __version__

EXIT_OK = 0
EXIT_FAULT = 1  # a fault, or a verify mismatch
EXIT_PARTIAL = 2  # a run completed with connector failures
EXIT_NO_PRINT = 3  # no print yet for an explicit period (DECISIONS K150); equals errors.EXIT_CODE["no_print_yet"]
EXIT_BUSY = 4  # the single-run lock is held
EXIT_USAGE = 64  # usage error

# verb -> (module, prefix). The module is imported only when the verb runs.
VERBS: dict[str, tuple[str, str]] = {
    "run": ("gli.runner", "run"),
    "verify": ("gli.verify", "verify"),
    "backfill": ("gli.backfill", "backfill"),
    "override": ("gli.override", "override"),
    "latest": ("gli.readops", "latest"),
    "status": ("gli.readops", "status"),
    "canary": ("gli.canary", "canary"),
    # generated from the operations registry (plan 05-13, D-06)
    "history": ("gli.opscli", "history"),
    "components": ("gli.opscli", "components"),
    "explain": ("gli.opscli", "explain"),
    "recompute": ("gli.opscli", "recompute"),
    "methodology": ("gli.opscli", "methodology"),
    # the process entry points (plan 05-14)
    "serve": ("gli.serve", "serve"),
    "mcp": ("gli.serve", "mcp"),
}


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class Context:
    """Injected collaborators. Tests replace ``now``, ``sleep``, ``monotonic`` and ``transport``."""

    now: Callable[[], datetime] = _utc_now
    sleep: Callable[[float], None] = time.sleep
    monotonic: Callable[[], float] = time.monotonic
    transport: Any = None  # an httpx2 transport for tests; None means the real network
    env: Mapping[str, str] = field(default_factory=lambda: os.environ)
    stdout: TextIO = field(default_factory=lambda: sys.stdout)
    stderr: TextIO = field(default_factory=lambda: sys.stderr)


class _Parser(argparse.ArgumentParser):
    """Usage errors exit 64, never argparse's default 2 (2 means a partial run)."""

    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        sys.stderr.write(f"{self.prog}: error: {message}\n")
        raise SystemExit(EXIT_USAGE)


def _build_parser(env: Mapping[str, str]) -> tuple[_Parser, dict[str, argparse.ArgumentParser]]:
    parser = _Parser(prog="gli", description="Global Liquidity Index service (GLI v1.0).")
    parser.add_argument("--version", action="store_true", help="print the package version and exit")
    sub = parser.add_subparsers(dest="verb", metavar="VERB")
    verb_parsers: dict[str, argparse.ArgumentParser] = {}
    for verb in VERBS:
        vp = sub.add_parser(verb, help=f"gli {verb}")
        vp.add_argument("--db", default=env.get("GLI_DB", "gli.db"), help="SQLite store path (env GLI_DB)")
        vp.add_argument(
            "--methodology",
            default=env.get("GLI_METHODOLOGY", "methodology/gli-v1.0.toml"),
            help="methodology file (env GLI_METHODOLOGY)",
        )
        vp.add_argument("--json", action="store_true", help="machine-readable output")
        verb_parsers[verb] = vp
    return parser, verb_parsers


def main(argv: Sequence[str] | None = None, *, ctx: Context | None = None) -> int:
    ctx = ctx or Context()
    args_in = list(sys.argv[1:] if argv is None else argv)
    parser, verb_parsers = _build_parser(ctx.env)

    # Pick the verb first (cheap), import only its module, let it add its own arguments to
    # that verb's sub-parser, then parse the whole command line.
    verb = next((a for a in args_in if a in VERBS), None)
    module: Any = None
    if verb is not None:
        module_name, prefix = VERBS[verb]
        try:
            module = importlib.import_module(module_name)
        except ModuleNotFoundError as exc:
            if exc.name != module_name:
                ctx.stderr.write(f"gli: failed ({type(exc).__name__})\n")
                return EXIT_FAULT
            ctx.stderr.write(f"gli: {verb} is not available in this build\n")
            return EXIT_FAULT
        except Exception as exc:  # a verb module that fails to import; never print the message
            ctx.stderr.write(f"gli: failed ({type(exc).__name__})\n")
            return EXIT_FAULT
        add = getattr(module, f"{prefix}_arguments", None)
        if add is not None:
            add(verb_parsers[verb])

    try:
        args = parser.parse_args(args_in)
    except SystemExit as exc:  # --help exits 0, usage errors exit 64
        code = exc.code
        return code if isinstance(code, int) else EXIT_OK
    if args.version:
        ctx.stdout.write(f"gli {__version__}\n")
        return EXIT_OK
    if args.verb is None:
        parser.print_help(sys.stderr)
        return EXIT_USAGE

    _, prefix = VERBS[args.verb]
    try:
        return int(getattr(module, f"{prefix}_main")(args, ctx))
    except Exception as exc:  # never print the message: it may carry a URL with a key
        ctx.stderr.write(f"gli: failed ({type(exc).__name__})\n")
        return EXIT_FAULT


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
