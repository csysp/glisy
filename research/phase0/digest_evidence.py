"""Read-only compact printer of the latest evidence records per family.

Usage::

    uv run --group research python -I research/phase0/digest_evidence.py \
        --family fred [--family ecb ...] [--kind fact] [--kind route ...]

Prints one line per latest record, ``family kind name | key=value; ...``, each
line capped at 300 characters. Fixtures are shown as paths. Always pass
``--family`` when other plans are recording at the same time, so that only the
named evidence files are opened. This script never writes a file.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from recorder import load_evidence  # noqa: E402

LINE_CAP = 300
SKIP_KEYS = {"kind", "family", "name"}


def _one_line(value) -> str:
    text = str(value).replace("\r", " ").replace("\n", " ")
    return " ".join(text.split())


def format_record(rec: dict, cap: int = LINE_CAP) -> str:
    """``family kind name | key=value; ...`` capped at ``cap`` characters."""
    head = f"{rec['family']} {rec['kind']} {rec['name']}"
    parts = [f"{k}={_one_line(v)}" for k, v in sorted(rec.items()) if k not in SKIP_KEYS]
    line = f"{head} | " + "; ".join(parts)
    if len(line) > cap:
        line = line[: cap - 3] + "..."
    return line


def collect(families: list[str] | None, kinds: list[str] | None) -> list[dict]:
    """Latest records, opening one evidence file per named family only."""
    latest: dict = {}
    if families:
        for family in families:
            latest.update(load_evidence(family))
    else:
        latest.update(load_evidence())
    records = [latest[key] for key in sorted(latest)]
    if kinds:
        records = [r for r in records if r["kind"] in kinds]
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--family", action="append", help="evidence family (repeatable)")
    parser.add_argument("--kind", action="append", help="record kind (repeatable)")
    args = parser.parse_args(argv)
    for rec in collect(args.family, args.kind):
        print(format_record(rec))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
