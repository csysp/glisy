"""The `gli` command line entry point (D-04, D-16).

`main(argv)` returns an int exit code: 0 ok, 1 failure, 2 usage. Verbs live one per
module in `gli.commands`; each module exposes `register(subparsers)` and is found
by name, so a later plan adds a verb by adding a file and never edits this one.
"""

from __future__ import annotations

import argparse
import importlib
import pkgutil
import sys
from collections.abc import Sequence

import gli
from gli import commands


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gli")
    parser.add_argument("--version", action="version", version=f"gli {gli.__version__}")
    subparsers = parser.add_subparsers(dest="command")
    for info in sorted(pkgutil.iter_modules(commands.__path__), key=lambda i: i.name):
        module = importlib.import_module(f"{commands.__name__}.{info.name}")
        register = getattr(module, "register", None)
        if register is None:
            raise ImportError(f"{module.__name__} has no register(subparsers)")
        register(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(None if argv is None else list(argv))
    func = getattr(args, "func", None)
    if args.command is None or func is None:
        parser.print_usage(sys.stderr)
        return 2
    try:
        return int(func(args))
    except Exception as exc:  # noqa: BLE001 - never echo the text: it can carry a URL with a key (D-30)
        print(f"gli: {args.command} failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
