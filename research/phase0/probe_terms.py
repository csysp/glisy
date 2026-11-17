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


_SENTENCE_START = re.compile(r"(?<=[a-z0-9)\"']\.)\s+(?=[A-Z\"])")


def quote_span(text: str, anchor: str, *, begin: str | None = None, elide: bool = False) -> str:
    """Sentence containing ``anchor`` taken from the whole whitespace-collapsed text.

    For pages whose text is hard-wrapped (a block per line) or holds abbreviations such as
    "U.S." that ``sentences`` would split. ``begin`` names the text the quote starts at
    when a heading runs into the sentence.
    """
    flat = normalise(text)
    idx = flat.lower().find(normalise(anchor).lower())
    if idx < 0:
        raise LookupError(f"anchor not found in page text: {anchor!r}")
    starts = [0] + [m.end() for m in _SENTENCE_START.finditer(flat)]
    start = max(x for x in starts if x <= idx)
    later = [x for x in starts if x > idx]
    end = min(later) if later else len(flat)
    out = flat[start:end].strip()
    if begin:
        b = out.lower().find(normalise(begin).lower())
        if b < 0:
            raise LookupError(f"begin marker not found before anchor: {begin!r}")
        out = out[b:]
    return elide_trademarks(out) if elide else out


def quote_between(text: str, begin: str, end: str, *, elide: bool = False) -> str:
    """Verbatim passage of the collapsed text from ``begin`` to the end of ``end``.

    For hard-wrapped PDF text where a sentence runs over lines and page numbers.
    """
    flat = normalise(text)
    low = flat.lower()
    i = low.find(normalise(begin).lower())
    if i < 0:
        raise LookupError(f"begin not found in page text: {begin!r}")
    j = low.find(normalise(end).lower(), i)
    if j < 0:
        raise LookupError(f"end not found after begin: {end!r}")
    out = flat[i : j + len(normalise(end))]
    return elide_trademarks(out) if elide else out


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


def _fetch_from_disk(rec: recorder.Recorder, label: str):
    """Rebuild a ``Fetch`` from a stored sidecar and fixture; ``None`` if not stored."""
    import json

    directory = rec.fixtures_root / rec.family
    sidecar = directory / f"{label}.meta.json"
    if not sidecar.exists():
        return None
    meta = json.loads(sidecar.read_text(encoding="utf-8"))
    fixture = directory / f"{label}.{meta['ext']}"
    body = fixture.read_bytes() if fixture.exists() else b""
    return recorder.Fetch(
        name=label,
        status=meta["status"],
        body=body,
        headers=meta["headers"],
        fixture=fixture.as_posix() if fixture.exists() else None,
        sidecar=sidecar.as_posix(),
        sha256=meta["sha256"],
        url=meta["url"],
    )


def get_page_cached(rec: recorder.Recorder, name: str, url: str, ext: str = "html"):
    """Like ``get_page`` but reuses an already stored fixture chain instead of fetching again.

    Re-running the probe therefore never repeats a request (politeness; ICE is limited to
    one request per page) and the quotes are always rebuilt from the stored bytes.
    """
    from urllib.parse import urljoin

    result = _fetch_from_disk(rec, name)
    if result is None:
        return get_page(rec, name, url, ext)
    hop = 0
    while result.status in (301, 302, 303, 307, 308) and result.headers.get("location"):
        hop += 1
        nxt = _fetch_from_disk(rec, f"{name}_hop{hop}")
        if nxt is None:
            return result
        result = nxt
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
        page = get_page_cached(rec, "fred_legal", FRED_LEGAL_URL)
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


# The "stop" flag was correct when raised and is kept; the owner then decided (relayed by the
# orchestrator; to be entered in docs/DECISIONS.md by plan 01-10, not by this plan).
FRED_OWNER_DECISION = {
    "decision": "accepted risk, same as K14; keep FRED and ALFRED as designed",
    "decided": "2026-11-17",
    "covers": [
        "FRED Services prohibition (p): store, cache or archive FRED content",
        "FRED API prohibition (l): storing, caching or archiving via the FRED API",
    ],
    "relayed_by": "orchestrator",
    "decisions_md_entry": "plan 01-10",
}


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
        owner_decision=FRED_OWNER_DECISION,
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


# -- part: terms ------------------------------------------------------------------
#
# One entry per publisher. ``quotes`` maps a category to (page name, anchor) pairs; the quote
# stored is the whole sentence around the anchor on that page (``span`` pages use
# ``quote_span``). Anchors were chosen after reading the stored fixtures; a page that changes
# makes ``quote_with`` raise instead of recording text that is not on the page.

FRED_API_PAGES = [
    ("fred_api_terms", "https://fred.stlouisfed.org/docs/api/terms_of_use.html", "html"),
    ("fred_api_errors", "https://fred.stlouisfed.org/docs/api/fred/errors.html", "html"),
    ("fred_legal", FRED_LEGAL_URL, "html"),
]

PUBLISHERS: list[dict] = [
    {
        "key": "fred_api",
        "publisher": "FRED API (Federal Reserve Bank of St. Louis)",
        "pages": FRED_API_PAGES,
        "quotes": {
            "private_use": [
                ("fred_api_terms", "Before using data series owned by third parties for anything other than your own personal use"),
            ],
            "automated_access": [
                ("fred_api_errors", ("429 Too Many Requests", "429 error code.")),
                ("fred_api_errors", "Our API has rate limiting"),
                ("fred_api_terms", ("Use an unreasonable amount of bandwidth", "web services.")),
            ],
            "caching": [
                ("fred_legal", "Use the FRED API in connection with storing, caching, or archiving"),
            ],
            "redistribution": [
                ("fred_api_terms", "Remove, obscure, or alter any proprietary rights notices"),
                ("fred_api_terms", ('Place the following notice prominently on your application', 'Bank of St. Louis."')),
            ],
            "other": [
                ("fred_api_terms", "Attempt to cloak or conceal your identity or your application's identity"),
                ("fred_api_terms", ("Your FRED API implementation must use this key", "an invalid key.")),
            ],
        },
        "private_repo_fixtures": "appears forbidden",
        "private_repo_anchor": ("fred_legal", "Use the FRED API in connection with storing, caching, or archiving"),
        "flag": "stop",
        "extra": {"owner_decision": FRED_OWNER_DECISION},
        "note": (
            "The older API terms page (docs/api/terms_of_use.html) carries no storing/caching or "
            "AI-development clause; the current legal page does (API prohibitions (k) and (l)). "
            "Same finding and same owner decision as the fred record; the rate limit is 120 "
            "requests per minute (errors page). The API key must be kept out of repo, image and logs."
        ),
    },
    {
        "key": "ecb",
        "publisher": "European Central Bank (website and Data Portal API)",
        "pages": [
            ("ecb_disclaimer", "https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html", "html"),
            ("ecb_api_help", "https://data.ecb.europa.eu/help/api/data", "html"),
        ],
        "quotes": {
            "private_use": [
                ("ecb_disclaimer", "users of this website may make free use of the information obtained directly from it"),
            ],
            "automated_access": [
                ("ecb_api_help", "All the data stored in the ECB Data Portal can be retrieved using the query string below"),
            ],
            "caching": [
                ("ecb_api_help", "Developers who update their local databases with data stored in the ECB Data Portal"),
            ],
            "redistribution": [
                ("ecb_disclaimer", "When such information is distributed or reproduced, it must appear accurately"),
                ("ecb_disclaimer", "If the information is modified by the user"),
                ("ecb_disclaimer", "Where the information is incorporated in documents that are sold"),
            ],
            "other": [],
        },
        "private_repo_fixtures": "permitted",
        "private_repo_anchor": ("ecb_disclaimer", "users of this website may make free use of the information obtained directly from it"),
        "flag": "none",
        "note": (
            "Free use with conditions: cite the ECB as source; state modifications explicitly "
            "(growth rates are named as an example, so any index built on ECB levels must say it is "
            "modified). The API help page anticipates local databases. The ECB site discloses that "
            "some content may be drafted with AI tools; not a use restriction."
        ),
    },
    {
        "key": "boj",
        "publisher": "Bank of Japan (Time-Series Data Search and its API)",
        "pages": [
            ("boj_notice", "https://www.stat-search.boj.or.jp/info/notice_en.html", "html"),
            ("boj_api_notice", "https://www.stat-search.boj.or.jp/info/api_notice_en.pdf", "pdf"),
        ],
        "quotes": {
            "private_use": [
                ("boj_notice", "The information included in this site may be copied or reproduced with the exceptions below"),
            ],
            "automated_access": [
                ("boj_api_notice", ("Excessive access frequency", "operation of the API")),
                ("boj_api_notice", ("The Bank may limit access", "load status of the API.")),
            ],
            "caching": [],
            "redistribution": [
                ("boj_notice", "When copying or reproducing, the source, the Bank of Japan, should be explicitly credited"),
                ("boj_notice", "(1) The copying or reproduction of the content for commercial purposes"),
                ("boj_api_notice", ('"This service uses the API provided by', 'does not guarantee the content of the service."')),
            ],
            "other": [
                ("boj_api_notice", ("If a user releases a service which uses the API", "provided below.")),
                ("boj_api_notice", ("In releasing any service which uses the API", "use of the API.")),
                ("boj_api_notice", ("The Bank reserves the right to suspend the API", "without prior notice.")),
                ("boj_notice", "The contents of the site may not be altered or erased without the prior permission"),
            ],
        },
        "private_repo_fixtures": "permitted",
        "private_repo_anchor": ("boj_notice", "The information included in this site may be copied or reproduced with the exceptions below"),
        "flag": "raise_at_g1",
        "note": (
            "Credit and notify rule: the API notice asks that 'a user releases a service which uses "
            "the API' notify the Research and Statistics Department by e-mail (subject line given) "
            "and display the quoted credit line. 'Release' is not defined. On the wording, a private "
            "service for one owner that is not released to others sits outside the literal trigger; "
            "the owner may still choose to credit and notify. Listed at G1 as a low-priority "
            "question, not a stop. Commercial copying is excluded from the free reuse rule."
        ),
    },
    {
        "key": "bis",
        "publisher": "Bank for International Settlements (Data Portal and website)",
        "pages": [
            ("bis_legal", "https://data.bis.org/help/legal", "html"),
            ("bis_terms", "https://www.bis.org/terms_conditions.htm", "html"),
        ],
        "quotes": {
            "private_use": [
                ("bis_legal", "The use of the statistics is unrestricted, provided that"),
                ("bis_terms", "Users may download, display, print out, photocopy or redistribute any BIS Material for non-commercial purposes"),
            ],
            "automated_access": [],
            "caching": [],
            "redistribution": [
                ("bis_legal", "if the statistics are reproduced, the BIS must be cited"),
                ("bis_legal", "if the statistics will be used in a commercial publication or product"),
                ("bis_terms", "Users may use the statistics published in the BIS Data Portal in accordance with the terms"),
            ],
            "other": [
                ("bis_legal", "your use of the statistics must not be potentially misleading"),
                ("bis_legal", "nothing in these statistics shall be construed as containing any investment recommendation"),
            ],
        },
        "private_repo_fixtures": "permitted",
        "private_repo_anchor": ("bis_legal", "The use of the statistics is unrestricted, provided that"),
        "flag": "none",
        "note": (
            "www.bis.org was reachable in this run (the plan text expected 'not reviewed: host not "
            "allowed'); https://www.bis.org/terms_conditions.htm answered 301 to "
            "https://www.bis.org/about/terms-conditions, which is the stored final page "
            "(fixture bis_terms_hop1)."
        ),
    },
    {
        "key": "treasury",
        "publisher": "U.S. Department of the Treasury, Bureau of the Fiscal Service (Fiscal Data)",
        "pages": [
            ("treasury_home", "https://fiscaldata.treasury.gov/", "html"),
            ("treasury_api_docs", "https://fiscaldata.treasury.gov/api-documentation/", "html"),
        ],
        "quotes": {
            "private_use": [
                ("treasury_api_docs", "The data is offered free, without restriction"),
            ],
            "automated_access": [
                ("treasury_api_docs", "Our API is open, meaning that it does not require a user account"),
                ("treasury_api_docs", "To begin using our API, you can type the GET, R, or Python request below"),
            ],
            "caching": [],
            "redistribution": [
                ("treasury_api_docs", "The data is offered free, without restriction"),
            ],
            "other": [],
        },
        "private_repo_fixtures": "permitted",
        "private_repo_anchor": ("treasury_api_docs", "The data is offered free, without restriction"),
        "flag": "none",
        "note": (
            "The 'License and Authorization' section of the API documentation page grants free "
            "use including redistribution, commercial or not. No attribution requirement or rate "
            "limit is stated on the pages read. The footer links to a Privacy Policy on "
            "fiscal.treasury.gov, a host outside the allowed list, not followed."
        ),
    },
    {
        "key": "nyfed",
        "publisher": "Federal Reserve Bank of New York (website, Markets Data APIs)",
        "pages": [
            ("nyfed_home", "https://www.newyorkfed.org/", "html"),
            ("nyfed_terms", "https://www.newyorkfed.org/privacy/termsofuse", "html"),
            ("nyfed_op_policies", "https://www.newyorkfed.org/markets/op_policies", "html"),
        ],
        "quotes": {
            "private_use": [
                ("nyfed_terms", "grants you a non-exclusive license, subject to the Terms, to use, copy, and distribute Content for your personal or business purposes"),
            ],
            "automated_access": [
                ("nyfed_terms", "Access the Content, manually or through an automated process or device"),
            ],
            "caching": [
                ("nyfed_terms", "Download, store, and use Content in any format or media"),
            ],
            "redistribution": [
                ("nyfed_terms", "When you copy or distribute any Content, you must include any copyright notice"),
                ("nyfed_terms", "If you distribute the Content, you must make the Content available with the same permissions"),
                ("nyfed_terms", "If you use or distribute reference rate data or related information posted to the website"),
            ],
            "other": [
                ("nyfed_terms", "You must not state or imply that the New York Fed endorses your use"),
                ("nyfed_terms", "You must avoid using or accessing the Website in a manner that has or could have the effect of disabling"),
            ],
        },
        "private_repo_fixtures": "permitted",
        "private_repo_anchor": ("nyfed_terms", "Download, store, and use Content in any format or media"),
        "flag": "none",
        "note": (
            "Terms of Use are permissive (automated access and storing are listed as permitted). "
            "Conditions: keep source identifiers, no implied endorsement, redistribution on the same "
            "terms, and a notice and disclaimer for reference-rate data. Whether the reverse repo "
            "operations series counts as 'reference rate data' is not stated. The Statements and "
            "Operating Policies page (nyfed_op_policies) was read and has nothing on reuse."
        ),
    },
    {
        "key": "fed_board",
        "publisher": "Board of Governors of the Federal Reserve System",
        "pages": [
            ("fed_disclaimer", "https://www.federalreserve.gov/disclaimer.htm", "html"),
        ],
        "quotes": {
            "private_use": [
                ("fed_disclaimer", "Unless otherwise indicated, information on Board's website is in the public domain"),
            ],
            "automated_access": [],
            "caching": [
                ("fed_disclaimer", "Unless otherwise indicated, information on Board's website is in the public domain"),
            ],
            "redistribution": [
                ("fed_disclaimer", "Please cite to the Board as the source of the information"),
                ("fed_disclaimer", "permission to copy and distribute such photo, graphic, or material must be obtained from the non-Board source"),
            ],
            "other": [],
        },
        "private_repo_fixtures": "permitted",
        "private_repo_anchor": ("fed_disclaimer", "Unless otherwise indicated, information on Board's website is in the public domain"),
        "flag": "none",
        "note": "Public domain unless otherwise indicated; citation requested. Nothing on automated access.",
    },
    {
        "key": "ice",
        "publisher": "Intercontinental Exchange (ICE Futures U.S.): website terms and product page",
        "pages": [
            ("ice_product_page", "https://www.ice.com/products/1216", "html"),
            ("ice_website_terms", "https://www.ice.com/privacy-security-center/terms-of-use", "html"),
        ],
        "span_pages": {"ice_product_page"},
        "elide": True,
        "quotes": {
            "private_use": [
                ("ice_website_terms", "we hereby grant you a limited license to access and use this Website"),
            ],
            "automated_access": [
                ("ice_website_terms", "The foregoing license does not include use of any data mining, robots"),
                ("ice_website_terms", "spiders, robots, avatars, agents, tools or other devices or mechanisms to navigate"),
            ],
            "caching": [
                ("ice_website_terms", "systematic retrieval to create collections, compilations, databases or directories"),
            ],
            "redistribution": [
                ("ice_product_page", "is strictly prohibited without the express written consent of ICE Futures U.S."),
                ("ice_product_page", "is the exclusive property of ICE Futures U.S., Inc."),
            ],
            "other": [
                ("ice_website_terms", "unless ICE, its applicable affiliate, and/or the applicable Third Party Provider give you prior written permission"),
                ("ice_product_page", "are trademarks and service marks of ICE Futures U.S., Inc."),
            ],
        },
        "begin": {
            "is the exclusive property of ICE Futures U.S., Inc.": "The U.S. Dollar Index, together with all rights",
            "is strictly prohibited without the express written consent of ICE Futures U.S.": "Any use whatsoever of the U.S. Dollar Index",
            "are trademarks and service marks of ICE Futures U.S., Inc.": "The designations",
        },
        "private_repo_fixtures": "appears forbidden",
        "private_repo_anchor": ("ice_website_terms", "systematic retrieval to create collections, compilations, databases or directories"),
        "flag": "raise_at_g1",
        "note": (
            "Known ICE claims (RESEARCH terms table), listed at G1, not decided here: (1) the product "
            "page claims the dollar index formulation, components, weightings and methods of "
            "calculation as the exclusive property of ICE Futures U.S. and prohibits 'any use "
            "whatsoever' of them without written consent; (2) the website licence is personal and "
            "non-commercial and excludes data mining, robots and similar extraction, and bars "
            "spiders, robots and other tools. ALSO FLAGGED FOR THE OWNER: the Permissible Use clause "
            "bars collecting, copying, downloading or compiling site content into collections or "
            "databases without prior written permission, which appears to reach stored copies of "
            "ICE pages, including the ICE fixtures kept in this repository (these two pages and the "
            "rulebook PDF recorded earlier). Two requests were made to www.ice.com in this plan, one "
            "per page, no retry, no other ICE request."
        ),
    },
]


def _page_for(rec, name, url, ext, cache: dict):
    if name not in cache:
        cache[name] = get_page_cached(rec, name, url, ext)
    return cache[name]


def build_publisher_record(rec: recorder.Recorder, spec: dict) -> dict:
    pages: dict[str, recorder.Fetch] = {}
    texts: dict[str, str] = {}
    refs: list[dict] = []
    for name, url, ext in spec["pages"]:
        result = _page_for(rec, name, url, ext, pages)
        if result.status != 200:
            raise RuntimeError(f"{spec['key']}: {name} answered {result.status}")
        texts[name] = page_text(result.body, result.headers.get("content-type", ""))
        refs.append(page_ref(result))
    elide = bool(spec.get("elide"))
    span_pages = spec.get("span_pages", set())
    begins = spec.get("begin", {})

    def one(name: str, anchor) -> str:
        if isinstance(anchor, tuple):
            return quote_between(texts[name], anchor[0], anchor[1], elide=elide)
        if name in span_pages:
            return quote_span(texts[name], anchor, begin=begins.get(anchor), elide=elide)
        return quote_with(texts[name], anchor, elide=elide)

    quotes: dict[str, list[str]] = {}
    for category, items in spec["quotes"].items():
        out: list[str] = []
        for name, anchor in items:
            quote = one(name, anchor)
            if quote not in out:
                out.append(quote)
        quotes[category] = out
    basis = one(*spec["private_repo_anchor"])
    extra = dict(spec.get("extra", {}))
    if elide:
        extra["elided_trademark"] = True
    return _terms_record(
        rec,
        spec["key"],
        publisher=spec["publisher"],
        pages=refs,
        quotes=quotes,
        status="reviewed",
        private_repo_fixtures=spec["private_repo_fixtures"],
        private_repo_basis=basis,
        flag=spec["flag"],
        note=spec["note"],
        **extra,
    )


def record_pboc(rec: recorder.Recorder) -> dict:
    """Open question 5: search the home pages and footers before concluding."""
    cache: dict = {}
    home = _page_for(rec, "pbc_home", "https://www.pbc.gov.cn/", "html", cache)
    en_home = _page_for(rec, "pbc_en_home", "https://www.pbc.gov.cn/en/3688006/index.html", "html", cache)
    legal = _page_for(rec, "pbc_terms_1", "https://www.pbc.gov.cn/rmyh/109345/index.html", "html", cache)
    for result in (home, en_home, legal):
        if result.status != 200:
            raise RuntimeError(f"pboc page answered {result.status}: {result.url}")
    legal_text = page_text(legal.body, legal.headers.get("content-type", ""))
    en_text = page_text(en_home.body, en_home.headers.get("content-type", ""))
    quotes = {
        "private_use": [],
        "automated_access": [],
        "caching": [],
        "redistribution": [
            quote_with(legal_text, "版权均属中国人民银行所有"),
        ],
        "other": [
            quote_with(legal_text, "其它商业性网站不得链接本网"),
            quote_with(legal_text, "英文版仅供参考"),
            quote_with(en_text, "The English translation may only be used as a reference"),
        ],
    }
    footer_links = [
        {"text": t, "href": h}
        for t, h in links_of(home.body)
        if "法律声明" in t or "网站地图" in t or "English" in t
    ]
    return _terms_record(
        rec,
        "pboc",
        publisher="People's Bank of China (www.pbc.gov.cn)",
        pages=[page_ref(home), page_ref(en_home), page_ref(legal)],
        quotes=quotes,
        status="reviewed",
        private_repo_fixtures="not addressed",
        private_repo_basis=NOT_ADDRESSED,
        flag="raise_at_g1",
        note=(
            "A legal notice exists (the Chinese home page footer link 法律声明 opens a pop-up page, "
            "/rmyh/109345/index.html) but it covers only copyright ownership, a credit line for "
            "media and sites the PBOC has permitted, a bar on commercial sites linking, and "
            "trademarks. It says nothing on private non-commercial use, automated access or "
            "caching. The English home page footer carries no terms, only a note that the English "
            "text is a reference translation. Question for G1: use official statistics without an "
            "explicit licence?"
        ),
        searched_pages=[page_ref(home), page_ref(en_home), page_ref(legal)],
        search_terms=["版权", "声明", "免责", "使用条款", "网站声明", "Copyright", "Terms", "Disclaimer", "Legal"],
        footer_links_found=footer_links,
        not_followed=[
            {"source": "footer iframe", "url": "https://www.chinamoney.com.cn/chinese/bklprchrtspbc/", "reason": "host not on the allowed list; a rates widget, not a terms page"},
            {"source": "footer iframe", "url": "https://yield.chinabond.com.cn/cbweb-pbc-web/pbc/showIndex?locale=cn_ZH", "reason": "host not on the allowed list; a yield-curve widget, not a terms page"},
        ],
    )


def record_dbnomics(rec: recorder.Recorder) -> dict:
    return _terms_record(
        rec,
        "dbnomics",
        publisher="DBnomics (api.db.nomics.world), fallback only",
        pages=[],
        quotes={},
        status="not reviewed",
        private_repo_fixtures="not addressed",
        private_repo_basis=NOT_ADDRESSED,
        flag="none",
        note=(
            "Not reviewed: DBnomics is a fallback only, and its provider block points to the "
            "publisher's own terms (the ECB terms for the ECB mirror). The licence of the DBnomics "
            "service itself was not found on the allowed hosts."
        ),
    )


def part_terms() -> int:
    """Build every publisher record from the stored fixtures; fetch only what is missing.

    ICE pages were requested once each with ``max_attempts=1`` and are never refetched: the
    cached chain is always used, so re-running this part makes no ICE request.
    """
    with recorder.Recorder("terms") as rec:
        for spec in PUBLISHERS:
            if spec["key"] == "ice":
                continue
            build_publisher_record(rec, spec)
            print(f"terms: recorded {spec['key']}")
        record_pboc(rec)
        print("terms: recorded pboc")
        record_dbnomics(rec)
        print("terms: recorded dbnomics")
    with recorder.Recorder("terms", max_attempts=1) as ice_rec:
        ice = next(s for s in PUBLISHERS if s["key"] == "ice")
        build_publisher_record(ice_rec, ice)
        print("terms: recorded ice")
    return 0


def _vfact(rec: recorder.Recorder, name: str, **fields) -> dict:
    """A fact record without the recorder's ``value_as_published`` field (D-02: no value exists here)."""
    return rec.record("fact", name, **fields)


# -- part: validation -------------------------------------------------------------
#
# D-02: no price or returns value may be stored, printed, logged or analysed here. The three
# FRED pages and the ALFRED page show (or may show) index values, so they are fetched with
# ``withhold_body=True``: only a sidecar is written, and the named metadata fields are taken
# from the bytes in memory. Every extracted string passes ``value_guard`` (no decimal or
# comma-grouped number may appear in it), so a value cannot reach an evidence record.

WITHHELD_REASON = "D-02: page shows index values; metadata extracted in memory only"
FRED_EQUITY_PAGES = [
    ("sp500", "SP500"),
    ("nasdaqcom", "NASDAQCOM"),
    ("djia", "DJIA"),
]
# a decimal number or a comma-grouped number: what a price or index level looks like
_VALUE_RE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+")
_DATE_RANGE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})\s+to\s+(\d{4}-\d{2}-\d{2})")
OBS_MARKERS = (b"<generic:Obs", b"<Obs", b"OBS_VALUE", b"<g:Obs", b'"observations"')


def value_guard(text: str | None) -> str | None:
    """``text`` unchanged, or ``None`` if it contains something shaped like a value."""
    if text is None:
        return None
    return None if _VALUE_RE.search(text) else text


def _after_label(lines: list[str], label: str) -> str | None:
    """The line after the last line equal to ``label`` (a label never follows a label)."""
    found = None
    for i, line in enumerate(lines[:-1]):
        nxt = lines[i + 1]
        if line == label and not nxt.endswith(":"):
            found = nxt
    return found


def extract_fred_metadata(raw: bytes, content_type: str) -> dict:
    """Named metadata of a FRED series page, from bytes in memory (nothing is stored).

    Returns only: title, source, units, frequency, release, copyright status label, the
    sentences of the series notes about the history FRED carries, the sentences of the notes
    that state copyright, reproduction or permission, and an observation range when the page
    prints one as two ISO dates. ``guard_dropped`` counts strings withheld by ``value_guard``.
    """
    text = page_text(raw, content_type)
    lines = [normalise(line) for line in text.split("\n") if normalise(line)]
    title_match = re.search(rb"<title>(.*?)</title>", raw, re.S)
    title = None
    if title_match:
        title = normalise(html.unescape(title_match.group(1).decode("utf-8", "replace")))
        title = title.split(" | ")[0]
    notes: list[str] = []
    if "Notes:" in lines:
        start = len(lines) - 1 - lines[::-1].index("Notes:")
        for line in lines[start + 1 :]:
            if line.startswith("Suggested Citation"):
                break
            notes.append(line)
    note_sentences = sentences("\n".join(notes))
    history = [s for s in note_sentences if re.search(r"history", s, re.I) and re.search(r"year", s, re.I)]
    licence = [
        s
        for s in note_sentences
        if re.search(r"copyright|reproduc|prohibit|permission", s, re.I)
    ]
    status_label = next(
        (l for l in lines if re.match(r"^(Copyrighted|Public Domain): ", l)), None
    )
    range_match = _DATE_RANGE_RE.search(text)
    fields = {
        "title": title,
        "source": _after_label(lines, "Source:"),
        "units": _after_label(lines, "Units:"),
        "frequency": _after_label(lines, "Frequency:"),
        "release": _after_label(lines, "Release:"),
        "copyright_status_label": status_label,
        "observation_range_stated": list(range_match.groups()) if range_match else None,
    }
    dropped = 0
    out: dict = {}
    for key, value in fields.items():
        if isinstance(value, str):
            kept = value_guard(value)
            dropped += kept is None and 1 or 0
            out[key] = kept
        else:
            out[key] = value
    for key, items in (("history_statements", history), ("licence_text", licence)):
        kept_items = [s for s in items if value_guard(s) is not None]
        dropped += len(items) - len(kept_items)
        out[key] = kept_items
    out["guard_dropped"] = dropped
    return out


def parse_fm_equity_keys(raw: bytes) -> list[dict]:
    """Series keys of the ECB FM dataset whose INSTRUMENT_FM code is EI (equity index)."""
    import csv
    import io

    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    return [
        {"key": r["KEY"], "freq": r["FREQ"], "ref_area": r["REF_AREA"], "provider": r["PROVIDER_FM"]}
        for r in rows
        if r.get("INSTRUMENT_FM") == "EI"
    ]


def parse_dbnomics_search(raw: bytes) -> list[dict]:
    import json

    docs = json.loads(raw)["results"]["docs"]
    return [
        {
            "provider_code": d.get("provider_code"),
            "code": d.get("code"),
            "name": d.get("name"),
            "nb_series": d.get("nb_series"),
            "indexed_at": d.get("indexed_at"),
        }
        for d in docs
    ]


def _time_range(raw: bytes) -> list[str] | None:
    """Start and end period of an SDMX content constraint, if it states them."""
    text = raw.decode("utf-8", "replace")
    found = re.findall(r"(?:StartPeriod|EndPeriod)[^>]*>\s*(\d{4}(?:-\d{2}){0,2})", text)
    return found[:2] or None


def part_validation() -> int:
    repo = Path(".").resolve()
    with recorder.Recorder("validation") as rec:
        summary: list[dict] = []

        # 1. FRED series pages, body withheld
        for sid, series in FRED_EQUITY_PAGES:
            result = rec.fetch(
                f"fred_page_{sid}",
                f"https://fred.stlouisfed.org/series/{series}",
                "html",
                withhold_body=True,
                withheld_reason=WITHHELD_REASON,
            )
            meta = extract_fred_metadata(result.body, result.headers.get("content-type", ""))
            _vfact(rec, 
                f"validation_candidate_{sid}",
                statement=(
                    f"FRED series page for {series}: availability, history statement and licence "
                    "text only; page body withheld, no value stored or read (D-02)"
                ),
                fixture=None,
                series=series,
                url=result.url,
                status=result.status,
                sidecar=result.sidecar,
                **meta,
            )
            summary.append(
                {
                    "candidate": f"FRED {series}",
                    "available": result.status == 200,
                    "history": meta["history_statements"] or "no history statement found on the page",
                    "licence": meta["licence_text"] or meta["copyright_status_label"],
                    "note": (
                        "history is as stated on the FRED page (or absent); the licence text is the "
                        "index owner's notice on that page. Whether the stated history suffices for "
                        "brief phase 2 is that phase's pre-registration decision"
                    ),
                }
            )
            print(f"validation: {series} status {result.status}, {len(meta['history_statements'])} history statement(s), guard dropped {meta['guard_dropped']}")

        # 2. ALFRED, body withheld
        alfred = rec.fetch(
            "alfred_series_sp500",
            "https://alfred.stlouisfed.org/series?seid=SP500",
            "html",
            withhold_body=True,
            withheld_reason=WITHHELD_REASON,
        )
        _vfact(rec, 
            "validation_candidate_alfred_sp500",
            statement="ALFRED series page for SP500: status only; body withheld (D-02)",
            fixture=None,
            series="SP500",
            url=alfred.url,
            status=alfred.status,
            sidecar=alfred.sidecar,
        )
        summary.append(
            {
                "candidate": "ALFRED SP500 (vintages)",
                "available": alfred.status == 200,
                "history": f"series page answered HTTP {alfred.status}",
                "licence": None,
                "note": "no ALFRED vintages for SP500 if the page is absent",
            }
        )
        print(f"validation: ALFRED SP500 status {alfred.status}")

        # 3. ECB FM dataset, keys only, plus availability for at most two equity keys
        keys_fetch = get_page_cached(
            rec,
            "ecb_fm_serieskeys",
            "https://data-api.ecb.europa.eu/service/data/FM?detail=serieskeysonly&format=csvdata",
            "csv",
        )
        equity = parse_fm_equity_keys(keys_fetch.body)
        availability = []
        for n, key in enumerate(("FM.M.US.USD.DS.EI.S_PCOMP.HSTA", "FM.M.U2.EUR.DS.EI.DJES50I.HSTA"), 1):
            if key not in {e["key"] for e in equity}:
                continue
            av = get_page_cached(
                rec,
                f"ecb_fm_availability_{n}",
                f"https://data-api.ecb.europa.eu/service/availableconstraint/{key.replace('FM.', 'FM/', 1)}",
                "xml",
            )
            clean = av.status == 200 and not any(m in av.body for m in OBS_MARKERS)
            if av.status == 200 and not clean:
                fixture = repo / av.fixture
                fixture.unlink()
                raise RuntimeError("availability response carries observation values; fixture removed (D-02)")
            availability.append(
                {
                    "key": key,
                    "status": av.status,
                    "fixture": av.fixture,
                    "time_range": _time_range(av.body) if clean else None,
                }
            )
        _vfact(rec, 
            "validation_candidate_ecb_fm",
            statement=(
                "ECB FM dataset series keys with INSTRUMENT_FM code EI (equity index). The "
                "serieskeysonly response has no title column, so titles were not available; "
                "keys, frequency and area only"
            ),
            fixture=keys_fetch.fixture,
            equity_index_series=equity,
            n_equity_index_series=len(equity),
            availability=availability,
            history_length=(
                "see availability[].time_range"
                if any(a["time_range"] for a in availability)
                else "history length not determined without loading values"
            ),
        )
        summary.append(
            {
                "candidate": "ECB FM equity-index series (provider DS)",
                "available": bool(equity),
                "history": (
                    [a["time_range"] for a in availability if a["time_range"]]
                    or "history length not determined without loading values (the availableconstraint "
                    "endpoint answered HTTP " + "/".join(str(a["status"]) for a in availability) + ")"
                ),
                "licence": "ECB website copyright terms (see terms record ecb); third-party index terms of the provider DS are not stated on the ECB pages read",
                "note": "includes a US composite, an euro area index and a Japan index; instrument code EI not verified against the ECB codelist",
            }
        )
        print(f"validation: ECB FM {len(equity)} EI series, {len(availability)} availability call(s)")

        # 4. DBnomics search (dataset documents, not observations)
        search = get_page_cached(
            rec,
            "dbnomics_search_equity",
            "https://api.db.nomics.world/v22/search?q=stock%20market%20index&limit=10",
            "json",
        )
        docs = parse_dbnomics_search(search.body)
        equity_like = [d for d in docs if re.search(r"stock|equit|share|nasdaq|s&p|dow", d["name"] or "", re.I)]
        _vfact(rec, 
            "validation_candidate_dbnomics",
            statement=(
                "DBnomics search 'stock market index', first 10 dataset documents: provider, "
                "dataset code, name, number of series and last indexed date (no observations)"
            ),
            fixture=search.fixture,
            datasets=docs,
        )
        summary.append(
            {
                "candidate": "DBnomics search 'stock market index'",
                "available": search.status == 200,
                "history": "not stated in search results",
                "licence": "inherits provider terms; DBnomics own terms not reviewed (see terms record dbnomics)",
                "note": (
                    f"{len(equity_like)} of the {len(docs)} hits look like an equity index dataset by name; "
                    "the hits are listed in validation_candidate_dbnomics"
                ),
            }
        )
        print(f"validation: DBnomics {len(docs)} dataset documents")

        _vfact(rec, 
            "validation_targets_summary",
            statement=(
                "Candidate validation targets for brief phase 2 by availability, stated history "
                "and licence text only. No recommendation is binding; the choice belongs to brief "
                "phase 2 pre-registration (D-02)"
            ),
            fixture=None,
            candidates=summary,
        )
    return 0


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
