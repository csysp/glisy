"""Secret scan for fixtures, sidecars, evidence and documents (D-12).

Usage (from the repository root)::

    uv run --group research python -I research/phase0/scrub_check.py [--tokens-only]
        [--allowlist PATH] [--families NAMES] [--history-families NAMES]
        [--returns-families NAMES] [PATH ...]

Scans raw bytes for three patterns:

``token32``     a 32-character lower-case alphanumeric token, anchored so that
                64-hex SHA-256 and 40-hex hashes do not match
``api_key_eq``  the bytes ``api_key=``
``bearer``      the bytes ``Bearer `` (capital B, trailing space)

``--tokens-only`` checks only ``token32`` (used for prose documents that may
legitimately discuss the other two words).

Output never contains the matched text, only ``HIT <path> offset=<n> pattern=<name>``.
Exit code: 0 clean, 1 an un-allowlisted hit or a BAD-ALLOWLIST entry, 2 usage
problem (a path or family that does not exist, an unreadable explicit allowlist).

Allowlists
----------
Lines are tab-separated: ``<repo-relative path>  <pattern name>  <sha256 of the
matched bytes>  <reason>``; ``#`` starts a comment. An entry suppresses exactly
one kind of hit: the named pattern, in the named file, whose matched bytes have
that SHA-256. Entries are allowed only for publisher-authored text visible in a
fixture BODY (never for a ``.meta.json`` sidecar URL or an evidence field):

* the main file (``research/phase0/scrub_allowlist.txt``) may name any fixture
  body under ``tests/fixtures/``;
* a per-family file ``research/phase0/scrub_allowlist.d/<family>.txt`` may name
  only a fixture body under ``tests/fixtures/<family>/``;
* a brief phase 1 per-family file ``research/phase1/scrub_allowlist.d/<family>.txt``
  may name only a fixture body under ``tests/fixtures_history/<family>/`` (never a
  ``.meta.json`` sidecar, never another family's body, K39, T-2-02).

* a brief phase 2 per-family file ``research/phase2/scrub_allowlist.d/<family>.txt``
  may name only a fixture body under ``tests/fixtures_returns/<family>/`` (never a
  ``.meta.json`` sidecar, never another family's body, D-12, T-3-02).

Any other entry is reported as ``BAD-ALLOWLIST <file> line=<n>`` and fails the run.
With ``--families`` only the named families' files in the first directory are read,
with ``--history-families`` only the named families' files in the second, and with
``--returns-families`` only the named families' files in the third, so one plan's
gate is never decided by another plan's allowlist file. A run with none of the flags
reads every file in all three directories.

History roots (brief phase 1, K39)
----------------------------------
``--history-families NAMES`` mirrors ``--families`` against ``tests/fixtures_history/``
and ``research/phase1/evidence/``. A run with no arguments at all also scans
``tests/fixtures_history``, ``research/phase1/evidence``, ``research/phase1/inputs``,
``research/phase1/results``, ``research/phase1/notebooks``, ``tests/golden`` and
``methodology`` (only the ones that exist).

Returns roots (brief phase 2, D-12)
-----------------------------------
``--returns-families NAMES`` mirrors ``--history-families`` against
``tests/fixtures_returns/`` and ``research/phase2/evidence/``. A run with no arguments
at all also scans ``tests/fixtures_returns``, ``research/phase2/evidence``,
``research/phase2/inputs``, ``research/phase2/results``, ``research/phase2/notebooks``
and ``research/phase2/protocol_sims`` (only the ones that exist).

Standard library only; research tooling, not the ``gli`` package (D-08).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from pathlib import Path, PurePosixPath

TOKEN32 = re.compile(rb"(?<![a-z0-9])[a-z0-9]{32}(?![a-z0-9])")
API_KEY_EQ = b"api_key="
BEARER = b"Bearer "

PATTERNS = ("token32", "api_key_eq", "bearer")

DEFAULT_PATHS = (
    "tests/fixtures",
    "research/phase0/evidence",
    "tests/fixtures_history",
    "research/phase1/evidence",
    "research/phase1/inputs",
    "research/phase1/results",
    "research/phase1/notebooks",
    "tests/golden",
    "methodology",
    "tests/fixtures_returns",
    "research/phase2/evidence",
    "research/phase2/inputs",
    "research/phase2/results",
    "research/phase2/notebooks",
    "research/phase2/protocol_sims",
)
DEFAULT_ALLOWLIST = "research/phase0/scrub_allowlist.txt"
ALLOWLIST_DIR = "research/phase0/scrub_allowlist.d"
FIXTURES = "tests/fixtures"
EVIDENCE = "research/phase0/evidence"
HISTORY_FIXTURES = "tests/fixtures_history"
HISTORY_EVIDENCE = "research/phase1/evidence"
HISTORY_ALLOWLIST_DIR = "research/phase1/scrub_allowlist.d"
RETURNS_FIXTURES = "tests/fixtures_returns"
RETURNS_EVIDENCE = "research/phase2/evidence"
RETURNS_ALLOWLIST_DIR = "research/phase2/scrub_allowlist.d"

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,80}$")


def _valid_name(name: str) -> bool:
    return bool(_NAME_RE.match(name)) and ".." not in name


def _relpath(path: Path) -> str:
    try:
        return PurePosixPath(Path(os.path.relpath(path, Path.cwd())).as_posix()).as_posix()
    except ValueError:
        return path.as_posix()


def find_hits(data: bytes, tokens_only: bool):
    """Yield ``(offset, pattern, matched_bytes)`` for every hit in ``data``."""
    for match in TOKEN32.finditer(data):
        yield match.start(), "token32", match.group(0)
    if tokens_only:
        return
    for pattern, needle in (("api_key_eq", API_KEY_EQ), ("bearer", BEARER)):
        start = 0
        while True:
            index = data.find(needle, start)
            if index < 0:
                break
            yield index, pattern, needle
            start = index + 1


def iter_files(path: Path):
    if path.is_dir():
        for child in sorted(path.rglob("*")):
            if child.is_file():
                yield child
    else:
        yield path


def read_allowlist(path: Path, owner: str | None, root: str = FIXTURES):
    """Parse one allowlist file.

    ``owner`` is the family the file belongs to, or ``None`` for the main file.
    ``root`` is the fixture root the file may name bodies under (``tests/fixtures``,
    ``tests/fixtures_history`` for a brief phase 1 file, or ``tests/fixtures_returns``
    for a brief phase 2 file).
    Returns ``(entries, bad_lines)``; entries is a set of
    ``(relative path, pattern, sha256)`` for valid lines only.
    """
    entries: set[tuple[str, str, str]] = set()
    bad: list[int] = []
    if not path.is_file():
        return entries, bad
    prefix = f"{root}/{owner}/" if owner else f"{root}/"
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = raw.rstrip("\n").split("\t")
        if len(fields) < 4 or not all(f.strip() for f in fields[:4]):
            bad.append(number)
            continue
        entry_path, pattern, digest = (f.strip() for f in fields[:3])
        normalized = PurePosixPath(entry_path).as_posix()
        if (
            pattern not in PATTERNS
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
            or ".." in PurePosixPath(normalized).parts
            or not normalized.startswith(prefix)
            or normalized.endswith(".meta.json")
        ):
            bad.append(number)
            continue
        entries.add((normalized, pattern, digest))
    return entries, bad


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Secret scan (D-12); output never shows matched text.")
    parser.add_argument("--tokens-only", action="store_true", help="check only the 32-character token pattern")
    parser.add_argument("--allowlist", help=f"main allowlist file (default {DEFAULT_ALLOWLIST})")
    parser.add_argument("--families", help="comma-separated families to scan instead of the default paths")
    parser.add_argument(
        "--history-families",
        help="comma-separated brief phase 1 history families (tests/fixtures_history and research/phase1/evidence)",
    )
    parser.add_argument(
        "--returns-families",
        help="comma-separated brief phase 2 returns families (tests/fixtures_returns and research/phase2/evidence)",
    )
    parser.add_argument("paths", nargs="*", help="files or directories to scan")
    args = parser.parse_args(argv)

    families = [f.strip() for f in (args.families or "").split(",") if f.strip()]
    history_families = [f.strip() for f in (args.history_families or "").split(",") if f.strip()]
    returns_families = [f.strip() for f in (args.returns_families or "").split(",") if f.strip()]
    for name in families + history_families + returns_families:
        if not _valid_name(name):
            print(f"scrub check: invalid family name {name!r}", file=sys.stderr)
            return 2

    targets: list[Path] = []
    for raw in args.paths:
        path = Path(raw)
        if not path.exists():
            print(f"scrub check: path does not exist: {raw}", file=sys.stderr)
            return 2
        targets.append(path)
    for names, fixtures_root, evidence_root in (
        (families, FIXTURES, EVIDENCE),
        (history_families, HISTORY_FIXTURES, HISTORY_EVIDENCE),
        (returns_families, RETURNS_FIXTURES, RETURNS_EVIDENCE),
    ):
        for name in names:
            found = False
            for candidate in (Path(fixtures_root) / name, Path(evidence_root) / f"{name}.jsonl"):
                if candidate.exists():
                    targets.append(candidate)
                    found = True
            if not found:
                print(f"scrub check: no fixtures or evidence for family: {name}", file=sys.stderr)
                return 2
    scoped = bool(families or history_families or returns_families)
    if not scoped and not args.paths:
        targets = [Path(p) for p in DEFAULT_PATHS if Path(p).exists()]

    if args.allowlist:
        main_path = Path(args.allowlist)
        if not main_path.is_file():
            print(f"scrub check: allowlist does not exist: {args.allowlist}", file=sys.stderr)
            return 2
    else:
        main_path = Path(DEFAULT_ALLOWLIST)

    allowed: set[tuple[str, str, str]] = set()
    bad_total = 0
    allowlists: list[tuple[Path, str | None, str]] = [(main_path, None, FIXTURES)]
    for directory, root, names in (
        (Path(ALLOWLIST_DIR), FIXTURES, families),
        (Path(HISTORY_ALLOWLIST_DIR), HISTORY_FIXTURES, history_families),
        (Path(RETURNS_ALLOWLIST_DIR), RETURNS_FIXTURES, returns_families),
    ):
        if names:
            allowlists += [(directory / f"{name}.txt", name, root) for name in names]
        elif not scoped and directory.is_dir():
            allowlists += [(p, p.stem, root) for p in sorted(directory.glob("*.txt"))]
    for path, owner, root in allowlists:
        entries, bad = read_allowlist(path, owner, root)
        allowed |= entries
        for number in bad:
            print(f"BAD-ALLOWLIST {_relpath(path)} line={number}")
            bad_total += 1

    scanned = 0
    hits = 0
    for target in targets:
        for file in iter_files(target):
            scanned += 1
            data = file.read_bytes()
            rel = _relpath(file)
            for offset, pattern, matched in find_hits(data, args.tokens_only):
                key = (rel, pattern, hashlib.sha256(matched).hexdigest())
                if key in allowed:
                    print(f"ALLOWED {rel} offset={offset} pattern={pattern}")
                    continue
                print(f"HIT {rel} offset={offset} pattern={pattern}")
                hits += 1
    print(f"scrub check: {scanned} files scanned, {hits} hits")
    return 1 if (hits or bad_total) else 0


if __name__ == "__main__":
    sys.exit(main())
