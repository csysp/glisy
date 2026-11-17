"""Render the call-log tables of docs/SOURCES.md from the fixture sidecars.

Usage::

    uv run --group research python -I research/phase0/render_call_log.py          # rewrite
    uv run --group research python -I research/phase0/render_call_log.py --check  # compare only

Reads every ``tests/fixtures/<family>/*.meta.json`` (sorted by family, then name)
and writes one markdown table per family between the lines
``<!-- call-log:begin -->`` and ``<!-- call-log:end -->`` in ``docs/SOURCES.md``.
Sidecars hold no secrets (the recorder strips them before writing), so nothing
here can print one. Exit codes: 0 ok, 1 ``--check`` found a difference, 2 a
marker (or the document) is missing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
DOC = ROOT / "docs" / "SOURCES.md"
BEGIN = "<!-- call-log:begin -->"
END = "<!-- call-log:end -->"
HEADER = "| Fixture | URL (secrets removed) | HTTP | Fetched (UTC) | SHA-256 (first 12) | Client | Body |"
DIVIDER = "|---|---|---|---|---|---|---|"


def cell(text) -> str:
    """One table cell: a pipe would split the row, a newline would end it."""
    return str(text).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def sidecars() -> list[tuple[str, str, Path, dict]]:
    """``(family, name, sidecar path, parsed sidecar)`` sorted by family then name."""
    found = []
    for path in sorted(FIXTURES.glob("*/*.meta.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        found.append((path.parent.name, path.name[: -len(".meta.json")], path, meta))
    found.sort(key=lambda item: (item[0], item[1]))
    return found


def render_rows(path: Path, meta: dict) -> str:
    withheld = bool(meta.get("body_withheld"))
    if withheld:
        fixture = path.relative_to(ROOT).as_posix()
    else:
        fixture = (path.parent / f"{meta['name']}.{meta['ext']}").relative_to(ROOT).as_posix()
    body = "withheld (D-02)" if withheld else "stored"
    return "| " + " | ".join(
        cell(value)
        for value in (
            fixture,
            meta["url"],
            meta["status"],
            meta["fetched_utc"],
            str(meta["sha256"])[:12],
            meta["client"],
            body,
        )
    ) + " |"


def render() -> str:
    """The text between the markers, without the marker lines themselves."""
    by_family: dict[str, list[str]] = {}
    for family, _name, path, meta in sidecars():
        by_family.setdefault(family, []).append(render_rows(path, meta))
    blocks = []
    for family in sorted(by_family):
        rows = by_family[family]
        blocks.append("\n".join([f"### {family}", "", HEADER, DIVIDER, *rows]))
    return "\n\n".join(blocks)


def split_document(text: str) -> tuple[str, str, str] | None:
    """``(before incl. begin marker line, region, after from end marker)`` or None."""
    lines = text.split("\n")
    if BEGIN not in lines or END not in lines:
        return None
    b = lines.index(BEGIN)
    e = lines.index(END)
    if e < b:
        return None
    return "\n".join(lines[: b + 1]), "\n".join(lines[b + 1 : e]), "\n".join(lines[e:])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if the region differs, write nothing")
    args = parser.parse_args(argv)
    if not DOC.is_file():
        print(f"missing document: {DOC.relative_to(ROOT)}", file=sys.stderr)
        return 2
    text = DOC.read_text(encoding="utf-8")
    parts = split_document(text)
    if parts is None:
        print(f"markers {BEGIN} / {END} not found in {DOC.relative_to(ROOT)}", file=sys.stderr)
        return 2
    before, region, after = parts
    wanted = "\n" + render() + "\n"
    if args.check:
        if region.strip("\n") != render():
            print("call log is out of date: run render_call_log.py without --check", file=sys.stderr)
            return 1
        return 0
    DOC.write_text(before + wanted + after, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
