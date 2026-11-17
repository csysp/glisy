"""Doc-lint for docs/SOURCES.md, the exit-test document of brief phase 0.

The document makes claims the owner will act on at gate G1, so the claims that
can be checked mechanically are: headings, the generated call log against the
sidecars, every cited fixture path, the closure and series rows with their
status words, the terms subsections and the twelve catalog ids.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "docs" / "SOURCES.md"
FIXTURES = ROOT / "tests" / "fixtures"
CATALOG = ROOT / "research" / "phase0" / "series_catalog.json"

BEGIN = "<!-- call-log:begin -->"
END = "<!-- call-log:end -->"
STATUSES = {"confirmed", "replaced", "not run"}
NOT_RUN_REASON = re.compile(r"(brief phase [1-5]|GSD Phase [2-6]|host not allowed|K5|out of scope)")
FIXTURE_TOKEN = re.compile(r"tests/fixtures/[A-Za-z0-9_./-]*")
PIPE = re.compile(r"(?<!\\)\|")

HEADINGS = [
    "# Sources (brief phase 0 smoke tests)",
    "## Summary for gate G1",
    "### China machine source",
    "## How to read this document",
    "## Twelve inputs",
    "## Closure of the report's unverified items",
    "## Series-table rows: primary and fallback",
    "## Other report statements checked",
    "## FRED access route",
    "## Findings by source",
    "## Release calendars and observed lags",
    "## HTTP client parity (httpx and httpx2)",
    "## Terms of use",
    "## Validation-target candidates (brief phase 2)",
    "## K33 deeper look",
    "## Not run in this phase",
    "## Hosts not allowed",
    "## Call log",
]


@pytest.fixture(scope="module")
def text() -> str:
    assert DOC.is_file(), "docs/SOURCES.md is missing"
    return DOC.read_text(encoding="utf-8")


def _cells(line: str) -> list[str]:
    parts = PIPE.split(line.strip())
    return [p.strip() for p in parts[1:-1]]


def _rows(text: str, prefix_re: str) -> list[list[str]]:
    return [_cells(line) for line in text.splitlines() if re.match(prefix_re, line)]


def _fixture_paths(cell: str) -> list[str]:
    paths = []
    for token in FIXTURE_TOKEN.findall(cell):
        token = token.rstrip(".,;:")
        if token:
            paths.append(token)
    return paths


def _any_fixture_exists(cell: str) -> bool:
    return any((ROOT / p).is_file() for p in _fixture_paths(cell))


def _section(text: str, heading: str) -> str:
    """Text from ``heading`` to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    lines = text.split("\n")
    start = lines.index(heading)
    out = []
    for line in lines[start + 1 :]:
        m = re.match(r"^(#+) ", line)
        if m and len(m.group(1)) <= level:
            break
        out.append(line)
    return "\n".join(out)


def _call_log_rows(text: str) -> list[list[str]]:
    lines = text.split("\n")
    region = lines[lines.index(BEGIN) + 1 : lines.index(END)]
    return [_cells(line) for line in region if line.startswith("| tests/fixtures/")]


def _sidecars() -> dict[str, dict]:
    found = {}
    for path in sorted(FIXTURES.glob("*/*.meta.json")):
        found[path.relative_to(ROOT).as_posix()] = json.loads(path.read_text(encoding="utf-8"))
    return found


def _body_path(sidecar_path: str, meta: dict) -> str:
    if meta.get("body_withheld"):
        return sidecar_path
    return (Path(sidecar_path).parent / f"{meta['name']}.{meta['ext']}").as_posix()


def test_required_headings(text):
    lines = text.split("\n")
    positions = []
    for heading in HEADINGS:
        assert lines.count(heading) == 1, f"heading must appear exactly once: {heading}"
        positions.append(lines.index(heading))
    assert positions == sorted(positions), "headings are out of order"


def test_call_log_matches_sidecars(text):
    sidecars = _sidecars()
    by_fixture = {_body_path(path, meta): meta for path, meta in sidecars.items()}
    rows = _call_log_rows(text)
    assert rows, "no call-log rows between the markers"
    for row in rows:
        assert len(row) == 7, row
        fixture, url, status, fetched, sha_prefix, client, body = row
        assert fixture in by_fixture, f"call-log row without sidecar: {fixture}"
        meta = by_fixture[fixture]
        assert (ROOT / fixture).is_file(), fixture
        assert status == str(meta["status"]), fixture
        assert fetched == meta["fetched_utc"], fixture
        assert sha_prefix == str(meta["sha256"])[:12], fixture
        assert url.replace("\\|", "|") == meta["url"], fixture
        assert client == meta["client"], fixture
        assert body == ("withheld (D-02)" if meta.get("body_withheld") else "stored"), fixture


def test_every_sidecar_in_call_log(text):
    sidecars = _sidecars()
    expected = {_body_path(path, meta) for path, meta in sidecars.items()}
    logged = {row[0] for row in _call_log_rows(text)}
    assert logged == expected, {
        "missing_from_log": sorted(expected - logged)[:5],
        "not_a_sidecar": sorted(logged - expected)[:5],
    }
    assert len(_call_log_rows(text)) == len(expected), "a fixture appears twice in the call log"


def test_cited_fixtures_exist(text):
    missing = []
    for path in sorted(set(_fixture_paths(text))):
        candidate = ROOT / path
        if candidate.is_file() or candidate.is_dir():
            continue
        missing.append(path)
    assert not missing, f"cited fixture paths that do not exist: {missing[:10]}"


def test_closure_ids(text):
    section = _section(text, "## Closure of the report's unverified items")
    rows = _rows(section, r"^\| U-\d\d \|")
    ids = [row[0] for row in rows]
    wanted = [f"U-{n:02d}" for n in range(1, 32)]
    complete = len(ids) > 1
    for uid in wanted if complete else ids:
        assert ids.count(uid) == 1, f"{uid} must have exactly one row"
    if complete:
        assert sorted(ids) == wanted, "closure table holds ids other than U-01 to U-31"
    for row in rows:
        assert len(row) == 5, row
        uid, _item, status, evidence, last = row
        assert status in STATUSES, f"{uid}: status {status!r}"
        if status in {"confirmed", "replaced"}:
            assert _any_fixture_exists(evidence), f"{uid}: {status} row cites no existing fixture"
        else:
            assert NOT_RUN_REASON.search(last), f"{uid}: not-run row names no closing phase or reason"


def test_series_rows(text):
    section = _section(text, "## Series-table rows: primary and fallback")
    rows = _rows(section, r"^\| S-\d\d \|")
    assert rows, "no series rows"
    seen: dict[str, list[str]] = {}
    for row in rows:
        assert len(row) == 7, row
        sid, route, _input, _source, status, evidence, _finding = row
        assert route in {"primary", "fallback"}, f"{sid}: route {route!r}"
        assert status in STATUSES, f"{sid} {route}: status {status!r}"
        if status in {"confirmed", "replaced"}:
            assert _any_fixture_exists(evidence), f"{sid} {route}: {status} row cites no existing fixture"
        seen.setdefault(sid, []).append(route)
    complete = len(seen) > 1
    for sid in [f"S-{n:02d}" for n in range(1, 12)] if complete else list(seen):
        assert sorted(seen.get(sid, [])) == ["fallback", "primary"], f"{sid} needs one primary and one fallback row"


def test_twelve_inputs(text):
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    ids = [entry["id"] for entry in catalog["inputs"]]
    assert len(ids) == 12
    section = _section(text, "## Twelve inputs")
    for input_id in ids:
        assert input_id in section, f"catalog id {input_id} missing from the Twelve inputs section"


TERMS_SUBSECTIONS = [
    "### FRED / ALFRED",
    "### ECB",
    "### BOJ",
    "### PBOC",
    "### BIS",
    "### Treasury Fiscal Data",
    "### NY Fed",
    "### ICE",
    "### Federal Reserve Board",
    "### DBnomics",
]
D17_SUBSECTIONS = TERMS_SUBSECTIONS[:8]
QUOTE_LINE = re.compile(r'^> .{20,}', re.M)
QUOTED_RUN = re.compile(r'"[^"\n]{20,}"')


def test_terms(text):
    terms = _section(text, "## Terms of use")
    lines = terms.split("\n")
    for heading in TERMS_SUBSECTIONS:
        assert lines.count(heading) == 1, f"terms subsection missing or duplicated: {heading}"
    for heading in D17_SUBSECTIONS:
        body = _section(terms, heading)
        assert "https://" in body, f"{heading}: no https:// URL"
        has_quote = bool(QUOTE_LINE.search(body) or QUOTED_RUN.search(body))
        assert has_quote or "none located" in body or "not reviewed" in body, f"{heading}: no quote of 20+ characters"
    fred = _section(terms, "### FRED / ALFRED")
    assert "in connection with the development or training of any software program or system or machine learning" in fred
    assert "incorporated in any other database" in fred
    assert "Owner decision K14: accepted; listed at G1, not a stop" in fred


def test_summary_fixture_counts_match_the_sidecars(text):
    found = re.search(r"(\d+) calls were recorded as fixtures \((\d+) with a stored body, (\d+) with the body withheld", text)
    assert found, "the G1 summary must state the fixture counts"
    total, stored, withheld = (int(n) for n in found.groups())
    sidecars = _sidecars()
    assert total == len(sidecars) == stored + withheld
    assert withheld == sum(1 for meta in sidecars.values() if meta.get("body_withheld"))


K33_SUBSECTIONS = [
    "### Time bases",
    "### China M2: is there an independent, current machine source?",
    "### What `pboc.io/api.html` is",
    "### Japan M2: the two FRED series and BOJ",
    "### Reachability, and PBOC years before 2025",
    "### Open items from the follow-up",
]

# (fixture, quoted text as the document prints it): each must occur in the fixture's text
K33_QUOTES = [
    ("tests/fixtures/fed/h6_technical_qa.htm", "Release items on the monthly H.6 statistical release will be presented as monthly average levels for the most recent 17 months."),
    ("tests/fixtures/fed/h6_about.htm", "Monthly average data are available back to January 1959"),
    ("tests/fixtures/pboc/cn_fsr_latest.html", "10月末，广义货币(M2)余额359.06万亿元"),
    ("tests/fixtures/terms/pboc_io_terms_page.html", "This is a static offline snapshot downloaded via wget. No warranties are provided. For the authoritative and most up-to-date terms, please refer to the official publication channels. Use at your own risk."),
    ("tests/fixtures/terms/pboc_io_legal_page.html", "All content on this website, including but not limited to text, graphics, logos, images, and software, is the property of the People's Bank of China Digital Ledger Initiative and is protected by international copyright laws."),
    ("tests/fixtures/terms/pboc_io_legal_page.html", "These terms and conditions are governed by and construed in accordance with the laws of the People's Republic of China."),
    ("tests/fixtures/terms/pboc_io_api_page.html", "Integrate with the Digital Ledger Initiative using our secure, high-performance REST and WebSocket APIs."),
    ("tests/fixtures/terms/pboc_io_api_page.html", "© 2025 People's Bank of China Digital Ledger Initiative. All rights reserved."),
]


def _plain(path: str) -> str:
    import html as htmllib

    raw = (ROOT / path).read_bytes().decode("utf-8")
    raw = re.sub(r"<[^>]+>", "", raw)
    return re.sub(r"\s+", " ", htmllib.unescape(raw))


def test_k33_section(text):
    section = _section(text, "## K33 deeper look")
    assert section.strip(), "the K33 section is empty"
    lines = section.split("\n")
    for heading in K33_SUBSECTIONS:
        assert lines.count(heading) == 1, f"K33 subsection missing or duplicated: {heading}"
    # the follow-up reports findings and options, never a decision
    assert "nothing here is a decision" in section
    assert "33 requests were made, 28 kept as fixtures" in section
    for path, quote in K33_QUOTES:
        compact = re.sub(r"\s+", " ", quote)
        assert compact in _plain(path), f"quote not in {path}: {compact[:60]}"
        assert quote in section.replace("\u201c", '"').replace("\u201d", '"') or quote.replace("Use at your own risk.", "") in section, f"quote not in the K33 section: {quote[:60]}"
    # the three formerly unknown time bases are answered with who states them
    for needle in ("monthly average", "month-end balance", "stated by BIS and not by the PBOC"):
        assert needle in section, needle
    # the doc says the recorded evidence does not establish who runs pboc.io
    assert "does not establish whether `pboc.io` is operated by the PBOC or by a third party" in section
