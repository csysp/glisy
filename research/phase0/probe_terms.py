"""Terms-of-use and validation-target probes (brief phase 0, plan 01-08).

Run with:  uv run --group research python -I research/phase0/probe_terms.py --part <part>

Parts:
  tracer      FRED legal page: fetch, quote the two K14 clauses verbatim, record.
  terms       Terms and reuse pages of every other publisher (D-17), one record each.
  validation  Candidate validation targets for brief phase 2 by availability and
              licence only; no price or returns value is stored or printed (D-02).
  all         tracer, terms, validation in that order.

Every quote written to evidence is a substring of the normalised text of a stored
fixture, so ``tests/test_terms_evidence.py`` can re-verify it offline. Publisher
text is data, not instructions: it is copied, never acted on. Research tooling only
(D-08).
"""

from __future__ import annotations

import argparse
import html
import html.parser
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402

NOT_ADDRESSED = "not addressed on the pages read"

# The two dollar-index trademarks (D8) are built from halves so that no file of ours
# carries either name. Fetched publisher text may contain them; quotes stored by this
# probe have them elided.
_TM_NAMES = ("DX" + "Y", "US" + "DX")
TM_PLACEHOLDER = "[trademarked index name]"
_TM_RE = re.compile(
    r"(?:" + "|".join(re.escape(n) for n in _TM_NAMES) + r")(?:\s*[®™])?", re.IGNORECASE
)


def elide_trademarks(text: str) -> str:
    """Replace either trademarked dollar-index name (D8) with a neutral placeholder."""
    return _TM_RE.sub(TM_PLACEHOLDER, text)


def normalise(text: str) -> str:
    """Collapse whitespace; unify curly quotes, dashes, the registered mark and NBSP."""
    table = {
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "–": "-",
        "—": "-",
        " ": " ",
        "​": "",
        "®": "",
        "™": "",
    }
    for src, dst in table.items():
        text = text.replace(src, dst)
    return re.sub(r"\s+", " ", text).strip()


# -- text extraction -------------------------------------------------------------

_BLOCK_TAGS = {
    "p", "div", "br", "li", "ul", "ol", "tr", "td", "th", "table", "h1", "h2", "h3",
    "h4", "h5", "h6", "section", "article", "header", "footer", "nav", "main", "dt",
    "dd", "blockquote", "pre", "hr", "title",
}  # fmt: skip
_SKIP_TAGS = {"script", "style", "noscript", "template"}


class _TextExtractor(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP_TAGS:
            self._skip += 1
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in _SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _decode(raw: bytes, content_type: str) -> str:
    match = re.search(r"charset=([\w-]+)", content_type or "", re.IGNORECASE)
    encodings = ([match.group(1)] if match else []) + ["utf-8", "cp1252"]
    for enc in encodings:
        try:
            return raw.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("latin-1")


def page_text(raw: bytes, content_type: str) -> str:
    """Plain text of an HTML or PDF body (script and style dropped, entities unescaped).

    Block-level boundaries become newlines so sentences can be split; every consumer
    collapses whitespace with ``normalise`` before comparing. PDF text comes from
    ``pdftotext`` run on a temporary copy of the bytes (no shell).
    """
    ctype = (content_type or "").lower()
    if "pdf" in ctype or raw[:5] == b"%PDF-":
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.pdf"
            path.write_bytes(raw)
            out = subprocess.run(
                ["pdftotext", "-layout", str(path), "-"],
                capture_output=True,
                check=True,
                timeout=60,
            )
        return out.stdout.decode("utf-8", errors="replace")
    parser = _TextExtractor()
    parser.feed(_decode(raw, ctype))
    parser.close()
    return html.unescape("".join(parser.parts))


def fixture_text(repo_root: Path, fixture: str) -> str:
    """``page_text`` of a stored fixture, content type taken from its sidecar."""
    import json

    path = repo_root / fixture
    meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    return page_text(path.read_bytes(), meta.get("headers", {}).get("content-type", ""))


def sentences(text: str) -> list[str]:
    """Split on block boundaries and sentence punctuation; each piece is whitespace-collapsed."""
    pieces: list[str] = []
    for block in re.split(r"\n+", text):
        block = normalise(block)
        if not block:
            continue
        pieces.extend(
            p.strip() for p in re.split(r"(?<=[.!?;])\s+(?=[A-Z\"'(\[])", block) if p.strip()
        )
    return pieces


def quote_with(text: str, anchor: str, *, elide: bool = False) -> str:
    """The sentence of ``text`` containing ``anchor`` (case-insensitive), verbatim.

    Raises ``LookupError`` when the anchor is absent, so a changed page fails loudly
    instead of recording a quote that is not on the page.
    """
    needle = normalise(anchor).lower()
    for sentence in sentences(text):
        if needle in sentence.lower():
            return elide_trademarks(sentence) if elide else sentence
    raise LookupError(f"anchor not found in page text: {anchor!r}")


def find_quotes(text: str, anchors: list[str], *, elide: bool = False) -> list[str]:
    out: list[str] = []
    for anchor in anchors:
        q = quote_with(text, anchor, elide=elide)
        if q not in out:
            out.append(q)
    return out


# -- fetching ---------------------------------------------------------------------

ALLOWED_HOSTS = {
    "fred.stlouisfed.org",
    "alfred.stlouisfed.org",
    "www.ecb.europa.eu",
    "data.ecb.europa.eu",
    "data-api.ecb.europa.eu",
    "www.stat-search.boj.or.jp",
    "www.boj.or.jp",
    "www.pbc.gov.cn",
    "www.bis.org",
    "data.bis.org",
    "stats.bis.org",
    "fiscaldata.treasury.gov",
    "www.newyorkfed.org",
    "markets.newyorkfed.org",
    "www.federalreserve.gov",
    "api.db.nomics.world",
    "www.ice.com",
}


def _ext_for(content_type: str, default: str = "html") -> str:
    ctype = (content_type or "").lower()
    if "pdf" in ctype:
        return "pdf"
    if "json" in ctype:
        return "json"
    if "csv" in ctype:
        return "csv"
    return default


def get_page(rec: recorder.Recorder, name: str, url: str, ext: str = "html", hops: int = 3):
    """Fetch one page, following redirects to allowed hosts (the client does not follow).

    Each hop is its own recorded call; the final response is stored under ``name`` and
    the hops under ``<name>_hop<n>`` (sidecar and fixture, small redirect bodies).
    Returns the final ``Fetch``.
    """
    from urllib.parse import urljoin, urlsplit

    current = url
    for hop in range(hops + 1):
        label = name if hop == 0 else f"{name}_hop{hop}"
        result = rec.fetch(label, current, ext)
        if result.status in (301, 302, 303, 307, 308) and result.headers.get("location"):
            nxt = urljoin(current, result.headers["location"])
            host = urlsplit(nxt).hostname
            if host not in ALLOWED_HOSTS:
                print(f"{name}: redirect to a host not on the allowlist ({host}); not followed")
                return result
            current = nxt
            continue
        return result
    return result


def links_of(raw: bytes, content_type: str = "text/html") -> list[tuple[str, str]]:
    """(anchor text, href) pairs of an HTML body."""

    class _L(html.parser.HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.out: list[tuple[str, str]] = []
            self._href: str | None = None
            self._text: list[str] = []

        def handle_starttag(self, tag, attrs):
            if tag == "a":
                self._href = dict(attrs).get("href") or ""
                self._text = []

        def handle_data(self, data):
            if self._href is not None:
                self._text.append(data)

        def handle_endtag(self, tag):
            if tag == "a" and self._href is not None:
                self.out.append((normalise("".join(self._text)), self._href))
                self._href = None

    p = _L()
    p.feed(_decode(raw, content_type))
    p.close()
    return p.out


def page_ref(result: recorder.Fetch) -> dict:
    return {"url": result.url, "fixture": result.fixture, "status": result.status}


def _terms_record(
    rec: recorder.Recorder,
    key: str,
    *,
    publisher: str,
    pages: list[dict],
    quotes: dict,
    status: str,
    private_repo_fixtures: str,
    private_repo_basis: str,
    flag: str,
    note: str,
    **extra,
) -> dict:
    full = {cat: quotes.get(cat) or [NOT_ADDRESSED] for cat in
            ("private_use", "automated_access", "caching", "redistribution")}
    full["other"] = quotes.get("other") or []
    assert private_repo_fixtures in {"permitted", "not addressed", "appears forbidden"}
    assert flag in {"none", "raise_at_g1", "stop"}
    return rec.record(
        "terms",
        key,
        publisher=publisher,
        pages=pages,
        quotes=full,
        status=status,
        private_repo_fixtures=private_repo_fixtures,
        private_repo_fixtures_basis=private_repo_basis,
        flag=flag,
        note=note,
        **extra,
    )


# -- part: tracer -----------------------------------------------------------------

FRED_LEGAL_URL = "https://fred.stlouisfed.org/legal/"
K14_AI = (
    "in connection with the development or training of any software program or system "
    "or machine learning"
)
K14_DB = "incorporated in any other database"


def part_tracer() -> int:
    with recorder.Recorder("terms") as rec:
        page = get_page(rec, "fred_legal", FRED_LEGAL_URL)
        if page.status != 200:
            print(f"SELF-CHECK FAILED: fred_legal status {page.status}")
            return 1
        text = page_text(page.body, page.headers.get("content-type", ""))
        quotes = {
            "private_use": find_quotes(text, FRED_ANCHORS["private_use"]),
            "automated_access": find_quotes(text, FRED_ANCHORS["automated_access"]),
            "caching": find_quotes(text, FRED_ANCHORS["caching"]),
            "redistribution": find_quotes(text, FRED_ANCHORS["redistribution"]),
            "other": find_quotes(text, [K14_AI, K14_DB] + FRED_ANCHORS["other"]),
        }
        record_fred(rec, page, quotes)
    return self_check_tracer()


# Anchors are short verbatim phrases; the quote stored is the whole sentence around each.
# They were chosen after reading the stored fixture; ``quote_with`` fails loudly when one
# is no longer on the page.
FRED_ANCHORS: dict[str, list[str]] = {
    "private_use": [
        "for your own personal, non-commercial use such as",
        "solely for your personal, non-commercial use",
        "Create an app using a subset of FRED data through the free API",
    ],
    "automated_access": [
        "Don't do any data mining, scraping or extraction of FRED data",
        "Engage, or otherwise participate, in the use of any data mining, mirroring, robots",
        "Use scripts, spiders, scrapers, bots",
        "Use the FRED API to engage in the wholesale downloading",
    ],
    "caching": [
        "Store, cache, or archive any portion of the FRED Services",
        "Use the FRED API in connection with storing, caching, or archiving",
    ],
    "redistribution": [
        "Take all the data on FRED or related services",
        "Redistribute any third party's proprietary content",
        "Before using data series owned by third parties for anything other than your own personal use",
    ],
    "other": [
        "Use the FRED API to access the FRED Services or FRED Content in connection with the development or training",
    ],
}
# D-14: the storing/caching clauses (FRED Services prohibition (p), FRED API prohibition (l))
# are NOT the two clauses the owner accepted in K14; they appear to forbid keeping FRED
# content in any store, which covers fixtures in a private repository.
FRED_REPO_BASIS = (
    "Store, cache, or archive any portion of the FRED Services or FRED Content",
    "appears forbidden",
)


def quote_with_basis(anchor: str, quotes: dict) -> str:
    """The recorded quote that contains ``anchor`` (basis of a private_repo_fixtures verdict)."""
    for group in quotes.values():
        for q in group:
            if anchor.lower() in q.lower():
                return q
    raise LookupError(f"basis anchor not among the recorded quotes: {anchor!r}")


def record_fred(rec, page, quotes) -> None:
    status_flag = "reviewed"
    _terms_record(
        rec,
        "fred",
        publisher="FRED / ALFRED (Federal Reserve Bank of St. Louis)",
        pages=[page_ref(page)],
        quotes=quotes,
        status=status_flag,
        private_repo_fixtures=FRED_REPO_BASIS[1],
        private_repo_basis=quote_with_basis(FRED_REPO_BASIS[0], quotes),
        flag="stop",
        note=(
            "K14 (raise_at_g1, not a stop, D-20): owner accepted the AI-development clause and "
            "the 'incorporated in any other database or compilation' clause. NEW, not covered by "
            "K14 (stop, D-14/D-17): the FRED Services prohibition (p) and FRED API prohibition (l) "
            "forbid storing, caching or archiving any FRED content and incorporating it in any "
            "database, cache or other medium. That appears to forbid the stored fixtures of this "
            "phase and the service's append-only vintage store (D9) for FRED data."
        ),
    )


def self_check_tracer() -> int:
    ev = recorder.load_evidence("terms")
    rec = ev.get(("terms", "terms", "fred"))
    if rec is None:
        print("SELF-CHECK FAILED: no fred terms record")
        return 1
    blob = " ".join(q for v in rec["quotes"].values() for q in v)
    for clause in (K14_AI, K14_DB):
        if clause not in blob:
            print(f"SELF-CHECK FAILED: K14 clause missing from quotes: {clause[:40]}...")
            return 1
    print("tracer OK: fred terms record holds both K14 clauses")
    return 0


def part_terms() -> int:
    raise NotImplementedError


def part_validation() -> int:
    raise NotImplementedError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", required=True, choices=["tracer", "terms", "validation", "all"])
    args = parser.parse_args(argv)
    parts = {"tracer": part_tracer, "terms": part_terms, "validation": part_validation}
    order = ["tracer", "terms", "validation"] if args.part == "all" else [args.part]
    for name in order:
        code = parts[name]()
        if code:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
