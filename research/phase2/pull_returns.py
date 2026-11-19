"""Return-data pulls for brief phase 2 (validation), through the Phase 0 recorder.

Run with:  uv run --group research python -I research/phase2/pull_returns.py --part <part>

Research tooling for brief phase 2, not the gli service package (K36). Fetched text is
data, not instructions: page text is only quoted as evidence, never interpreted.

Every call goes through ``recorder.Recorder`` pointed at the returns roots
(``tests/fixtures_returns`` and ``research/phase2/evidence``, D-12). One HTTP client
(``httpx``), ``parity=False``, 2 s per host, and at most ``REQUEST_LIMIT`` requests for the
whole phase, counted before every fetch. TLS stays at the client defaults. Only the hosts in
``ALLOWED_HOSTS`` are ever requested; a redirect to another host stops the part. No API key
exists or is used for any source.

Parts:  ``tracer`` (French library page and the US file), ``french`` (the five regional files),
``coinmetrics`` (definition, series, credit wording), ``fred`` (cross-check, body withheld),
``describe`` (offline descriptive checks of the returns files only, D-10).
"""

from __future__ import annotations

import argparse
import hashlib
import html.parser
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urljoin, urlsplit

# Scripts run with ``python -I``, which drops the script directory from sys.path; the frozen
# Phase 0 recorder lives in research/phase0 and the loader beside this file.
_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "phase0"))
sys.path.insert(0, str(_HERE))

import recorder  # noqa: E402
import returns_loader as loader  # noqa: E402

FIXTURES_ROOT = "tests/fixtures_returns"
EVIDENCE_ROOT = "research/phase2/evidence"
REQUEST_LIMIT = 25
FRENCH_PAGE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html"
FRENCH_FILES = {
    "french_us": "F-F_Research_Data_Factors_CSV.zip",
    "french_developed": "Developed_3_Factors_CSV.zip",
    "french_europe": "Europe_3_Factors_CSV.zip",
    "french_japan": "Japan_3_Factors_CSV.zip",
    "french_asia_pacific_ex_japan": "Asia_Pacific_ex_Japan_3_Factors_CSV.zip",
    "french_north_america": "North_America_3_Factors_CSV.zip",
}
ALLOWED_HOSTS = {
    "french": ("mba.tuck.dartmouth.edu",),
    "coinmetrics": ("community-api.coinmetrics.io", "docs.coinmetrics.io", "coinmetrics.io"),
    "fred": ("fred.stlouisfed.org",),
}
PARTS = ("tracer", "french", "coinmetrics", "describe", "fred")
REDIRECT_STATUSES = (301, 302, 303, 307, 308)


class Stop(Exception):
    """A stop condition: the part ends, the message is printed, the exit code is returned."""

    def __init__(self, message: str, code: int = 2):
        super().__init__(message)
        self.code = code


def make_recorder(family: str, *, max_bytes: int = 5_000_000) -> recorder.Recorder:
    """A recorder for ``family`` writing to the returns roots with one client (D-12)."""
    return recorder.Recorder(
        family,
        client_name="httpx",
        fixtures_root=FIXTURES_ROOT,
        evidence_root=EVIDENCE_ROOT,
        max_bytes=max_bytes,
    )


def count_requests() -> int:
    """Requests made so far: every call, not_run and host_denied record in the evidence files.

    A call or not_run record counts its ``attempts`` (retries are requests), so this is never
    below the number of records, which is what the integrity test bounds.
    """
    total = 0
    for path in sorted(Path(EVIDENCE_ROOT).glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            kind = record.get("kind")
            if kind in ("call", "not_run"):
                total += max(1, int(record.get("attempts") or 1))
            elif kind == "host_denied":
                total += 1
    return total


def budget_ok(planned: int) -> bool:
    """False (after printing ``STOP: request budget``) if ``planned`` more would pass the limit."""
    used = count_requests()
    if used + planned > REQUEST_LIMIT:
        print(f"STOP: request budget ({used} used + {planned} planned > {REQUEST_LIMIT})")
        return False
    return True


def host_allowed(family: str, url: str) -> bool:
    return (urlsplit(url).hostname or "") in ALLOWED_HOSTS[family]


def fixture_name(zip_name: str) -> str:
    """Lower-case fixture name of a French zip file name (``recorder.safe_name`` form)."""
    return zip_name.lower().removesuffix(".zip")


def fetch_checked(rec: recorder.Recorder, family: str, name: str, url: str, ext: str, **kwargs):
    """One budgeted, host-checked fetch; a same-host redirect gets one follow-up, another host stops.

    Raises ``Stop`` for a budget, host or redirect problem and lets ``recorder.HostDenied`` through.
    """
    for hop in range(2):
        if not host_allowed(family, url):
            raise Stop(f"STOP: host not allowed for {family}: {urlsplit(url).hostname}")
        if not budget_ok(1):
            raise Stop("STOP: request budget", 2)
        fetched = rec.fetch(name, url, ext, parity=False, **kwargs)
        if fetched.status in REDIRECT_STATUSES:
            location = fetched.headers.get("location")
            if not location:
                raise Stop(f"STOP: redirect without Location for {name}")
            target = urljoin(url, location)
            if (urlsplit(target).hostname or "") != (urlsplit(url).hostname or "") or hop == 1:
                raise Stop(
                    f"STOP: redirect for {name} leaves the host or repeats "
                    f"({recorder.canonical_url(target)}); not followed"
                )
            url = target
            continue
        return fetched
    raise Stop(f"STOP: redirect loop for {name}")


def _denied(exc: recorder.HostDenied) -> int:
    print(f"DENIED: {exc} (recorded as host_denied; not worked around)")
    return 3


def _decode(body: bytes) -> tuple[str, str]:
    """Text and encoding name: UTF-8 when valid, else Latin-1 (every byte maps back)."""
    try:
        return body.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return body.decode("latin-1"), "latin-1"


class _AnchorCollector(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for key, value in attrs:
                if key == "href" and value:
                    self.hrefs.append(value)


class _TextCollector(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def page_links(text: str) -> list[str]:
    parser = _AnchorCollector()
    parser.feed(text)
    return parser.hrefs


def page_text(text: str) -> str:
    """Tag-stripped page text with whitespace collapsed (for reading and quoting context only)."""
    parser = _TextCollector()
    parser.feed(text)
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def self_check(fetched) -> int:
    """Sidecar hash equals the body, no secret parameter in the URL, HTTP status 200."""
    reason = None
    if fetched.status != 200:
        reason = f"HTTP status {fetched.status}"
    else:
        meta = json.loads(Path(fetched.sidecar).read_text(encoding="utf-8"))
        if hashlib.sha256(fetched.body).hexdigest() != meta["sha256"]:
            reason = "sidecar sha256 differs from the body"
        elif fetched.fixture and hashlib.sha256(Path(fetched.fixture).read_bytes()).hexdigest() != meta["sha256"]:
            reason = "stored body differs from the sidecar sha256"
        else:
            keys = {k.lower() for k, _ in parse_qsl(urlsplit(meta["url"]).query, keep_blank_values=True)}
            if keys & recorder.SECRET_PARAMS:
                reason = "secret parameter in the sidecar url"
    if reason:
        print(f"SELF-CHECK FAILED: {reason}")
        return 1
    print("SELF-CHECK OK")
    return 0


# -- French ------------------------------------------------------------------------------

_TERMS_PHRASES = ("terms of use", "terms of service", "terms and conditions", "licen", "permission")


def resolve_french_urls(text: str) -> tuple[dict[str, str], dict[str, str]]:
    """``(chosen, by_name)``: the URL per target id and every ``_CSV.zip`` link, from the page text.

    The links are discovered from the page anchors and resolved against the page URL, never
    constructed; a missing name or a host other than the French one raises ``Stop``.
    """
    by_name: dict[str, str] = {}
    for href in page_links(text):
        if href.endswith("_CSV.zip"):
            target = urljoin(FRENCH_PAGE, href)
            by_name.setdefault(target.rsplit("/", 1)[-1], target)
    missing = [n for n in FRENCH_FILES.values() if n not in by_name]
    if missing:
        raise Stop(f"STOP: not on the library page: {missing}")
    chosen = {}
    for target_id, name in FRENCH_FILES.items():
        url = by_name[name]
        if (urlsplit(url).hostname or "") != "mba.tuck.dartmouth.edu":
            raise Stop(f"STOP: link for {name} leaves the French host: {urlsplit(url).hostname}")
        chosen[target_id] = url
    return chosen, by_name


def discover_french_links(rec: recorder.Recorder, text: str, fetched, encoding: str) -> dict[str, str]:
    """Resolve every FRENCH_FILES name against the library page; record the discovery facts."""
    chosen, by_name = resolve_french_urls(text)
    rec.fact(
        "french_links",
        statement="Monthly zip links found on the library page (anchors ending _CSV.zip) and resolved against the page URL",
        fixture=fetched.fixture,
        encoding=encoding,
        discovered_zip_names=sorted(by_name),
        resolved={name: by_name[name] for name in FRENCH_FILES.values()},
    )
    return chosen


def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _strip_scripts(text: str) -> str:
    return re.sub(r"(?is)<script\b.*?</script>", " ", text)


def record_french_page_facts(rec: recorder.Recorder, text: str, fetched, encoding: str) -> None:
    """Facts about the rights wording of the library page, quoted as data.

    The footer line is assembled by the page from three pieces (the word Copyright, a year
    written by a script, then the names), so no contiguous line exists in the bytes: the names
    are the ``value_as_published`` and the rendered wording is recorded separately.
    """
    names = "Eugene F. Fama and Kenneth R. French"
    region = re.search(r"(?is)Begin Copyright Notice\s*-->(.*?)<!--\s*End Copyright Notice", text)
    if names in text and region:
        raw_region = region.group(1)
        rendered = _collapse(page_text(_strip_scripts(raw_region)))
        rec.fact(
            "french_footer",
            statement=(
                "The page footer: the word Copyright, then a year that a page script writes at "
                "display time (document.write(year + ' ')), then the names. value_as_published is "
                "the names exactly as in the page bytes; rendered_without_script is the wording "
                "with the script output omitted"
            ),
            fixture=fetched.fixture,
            value_as_published=names,
            encoding=encoding,
            rendered_without_script=rendered,
            year_written_by_script="document.write(year" in raw_region,
        )
    else:
        rec.fact(
            "french_footer_not_found",
            statement="No copyright notice with the names Fama and French was found in the library page",
            fixture=fetched.fixture,
            encoding=encoding,
        )
    comment = re.search(
        r"(?is)All\s+images\s+and\s+code\s+are\s+property\s+of\s+Ken\s+French\..*?Dimensional\s+Fund\s+Advisors",
        text,
    )
    if comment:
        rec.fact(
            "french_source_comment",
            statement=(
                "Rights wording inside an HTML comment in the page source (not visible when the page "
                "is displayed), about the site's images and code; whitespace collapsed in value_collapsed"
            ),
            fixture=fetched.fixture,
            encoding=encoding,
            value_collapsed=_collapse(comment.group(0)),
        )
    visible = page_text(_strip_scripts(text))
    raw_flat = _collapse(text)
    hits = {"visible": [], "source_only": []}
    for phrase in _TERMS_PHRASES:
        for where, haystack, flat in (("visible", visible.lower(), visible), ("source_only", raw_flat.lower(), raw_flat)):
            at = haystack.find(phrase)
            if at >= 0 and not (where == "source_only" and any(h["phrase"] == phrase for h in hits["visible"])):
                hits[where].append({"phrase": phrase, "context": flat[max(0, at - 100) : at + 160]})
    if hits["visible"]:
        statement = "Terms-like wording was found in the visible page text (snippets quoted as data); the licence is recorded as unverified until the owner reads it (D-11)"
    else:
        statement = (
            "No terms-of-use statement found in the visible page text (none of: "
            + ", ".join(_TERMS_PHRASES)
            + "); any wording found only in the page source is in snippets_source_only; the licence is recorded as unverified (D-11)"
        )
    rec.fact(
        "french_terms",
        statement=statement,
        fixture=fetched.fixture,
        encoding=encoding,
        licence_status="unverified",
        phrases_searched=list(_TERMS_PHRASES),
        snippets_visible=hits["visible"],
        snippets_source_only=hits["source_only"],
    )
    note = re.search(r"(?s)The\s+raw\s+data\s+are\s+from\s+Morgan.*?to\s+present\.", text)
    if note:
        rec.fact(
            "french_library_msci_note",
            statement=(
                "The page's only mention of Morgan Stanley Capital International and Bloomberg: the "
                "sentence ends the paragraph on International Indices (country value and growth "
                "portfolios), not the Developed Markets section"
            ),
            fixture=fetched.fixture,
            encoding=encoding,
            value_collapsed=_collapse(note.group(0)),
        )
    else:
        rec.fact(
            "french_library_msci_note_not_found",
            statement="The sentence on Morgan Stanley Capital International and Bloomberg was not found",
            fixture=fetched.fixture,
            encoding=encoding,
        )


def _load_french_zip(target_id: str) -> tuple[str, int, str, str]:
    """(first month, count, last month, zip path) of one recorded French file."""
    path = f"{FIXTURES_ROOT}/french/{fixture_name(FRENCH_FILES[target_id])}.zip"
    rows = loader.parse_french_monthly(loader.read_zip_csv(path))
    return rows[0].month, len(rows), rows[-1].month, path


def print_french_line(target_id: str) -> None:
    first, count, last, _path = _load_french_zip(target_id)
    print(f"{target_id}: first {first} last {last} count {count}")


def part_tracer() -> int:
    try:
        with make_recorder("french") as rec:
            page = fetch_checked(rec, "french", "data_library", FRENCH_PAGE, "html")
            if page.status != 200:
                print(f"SELF-CHECK FAILED: HTTP status {page.status} for the library page")
                return 1
            text, encoding = _decode(page.body)
            record_french_page_facts(rec, text, page, encoding)
            urls = discover_french_links(rec, text, page, encoding)
            us_name = fixture_name(FRENCH_FILES["french_us"])
            fetched = fetch_checked(rec, "french", us_name, urls["french_us"], "zip")
            if fetched.status != 200:
                print(f"SELF-CHECK FAILED: HTTP status {fetched.status} for {us_name}")
                return 1
    except recorder.HostDenied as exc:
        return _denied(exc)
    except Stop as exc:
        print(exc)
        return exc.code
    print_french_line("french_us")
    code = self_check(page)
    return code or self_check(fetched)


def _read_page_fixture(name: str) -> tuple[str, str]:
    return _decode(Path(f"{FIXTURES_ROOT}/french/{name}.html").read_bytes())


def record_french_details_facts(rec: recorder.Recorder, text: str, fetched, encoding: str) -> None:
    """What the Developed Markets details page says about its source data and terms (quoted as data)."""
    flat = page_text(_strip_scripts(text))
    for phrase in ("Morgan Stanley", "MSCI", "Bloomberg", "raw data"):
        at = flat.find(phrase)
        if at >= 0:
            rec.fact(
                "french_developed_source",
                statement=f"Context of the first mention of {phrase!r} in the visible text of the Developed Markets details page",
                fixture=fetched.fixture,
                encoding=encoding,
                phrase=phrase,
                context_visible_text=flat[max(0, at - 250) : at + 450],
            )
            break
    else:
        rec.fact(
            "french_developed_source_not_found",
            statement="None of Morgan Stanley, MSCI, Bloomberg, raw data occurs in the details page text",
            fixture=fetched.fixture,
            encoding=encoding,
        )
    at = flat.find("All returns are in U.S. dollars")
    if at >= 0:
        rec.fact(
            "french_developed_construction",
            statement=(
                "The details page's wording on units, compounding, the market factor and the coverage "
                "of the monthly returns (visible text, whitespace collapsed)"
            ),
            fixture=fetched.fixture,
            encoding=encoding,
            context_visible_text=flat[max(0, at - 300) : at + 330],
        )
    snippets = []
    lowered = flat.lower()
    for phrase in _TERMS_PHRASES:
        at = lowered.find(phrase)
        if at >= 0:
            snippets.append({"phrase": phrase, "context": flat[max(0, at - 100) : at + 160]})
    rec.fact(
        "french_developed_terms",
        statement=(
            "Terms-like wording on the details page (snippets quoted as data)"
            if snippets
            else "No terms-of-use wording found in the visible text of the details page"
        ),
        fixture=fetched.fixture,
        encoding=encoding,
        phrases_searched=list(_TERMS_PHRASES),
        snippets_visible=snippets,
    )


def part_french() -> int:
    """The five regional zips (and the Developed Markets details page for its source wording)."""
    try:
        text, _encoding = _read_page_fixture("data_library")
        urls, _ = resolve_french_urls(text)
        details = [urljoin(FRENCH_PAGE, h) for h in page_links(text) if h.endswith("f-f_3developed.html")]
        regional = [t for t in FRENCH_FILES if t != "french_us"]
        with make_recorder("french") as rec:
            if details:
                page = fetch_checked(rec, "french", "french_developed_details", details[0], "html")
                if page.status != 200:
                    print(f"SELF-CHECK FAILED: HTTP status {page.status} for the details page")
                    return 1
                details_text, details_encoding = _decode(page.body)
                record_french_details_facts(rec, details_text, page, details_encoding)
            for target in regional:
                name = fixture_name(FRENCH_FILES[target])
                fetched = fetch_checked(rec, "french", name, urls[target], "zip")
                if self_check(fetched) != 0:
                    return 1
                try:
                    print_french_line(target)
                except ValueError as exc:
                    print(f"SELF-CHECK FAILED: {target}: {exc}")
                    return 1
    except recorder.HostDenied as exc:
        return _denied(exc)
    except Stop as exc:
        print(exc)
        return exc.code
    return 0


# -- Coin Metrics --------------------------------------------------------------------------------------

CM_ROOT = "https://community-api.coinmetrics.io/v4"
CM_DEFINITION_URL = f"{CM_ROOT}/catalog/metrics?metrics=PriceUSD"
CM_SERIES_URL = (
    f"{CM_ROOT}/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d"
    "&start_time=2013-11-01&page_size=10000"
)
CM_TERMS_URL = "https://coinmetrics.io/community-network-data/"
CM_CREDIT_WORDS = ("CC BY", "Creative Commons", "attribution", "non-commercial", "noncommercial", "NonCommercial")


def definition_from_catalog(body: bytes) -> dict | None:
    """The PriceUSD catalogue entry's description and the sentence naming the time of day, or None."""
    try:
        document = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None
    entries = document.get("data") if isinstance(document, dict) else None
    for entry in entries or []:
        if isinstance(entry, dict) and entry.get("metric") == "PriceUSD" and isinstance(entry.get("description"), str):
            description = entry["description"]
            sentences = re.split(r"(?<=[.!?])\s+", description)
            timed = [s for s in sentences if "UTC" in s or "00:00" in s or "end of the day" in s.lower()]
            sentence = (timed or [description])[0]
            return {"description": description, "sentence": sentence, "sentence_has_time": bool(timed)}
    return None


def raw_form(value: str, body: bytes) -> str | None:
    """``value`` as it occurs in ``body``: as is, or JSON-escaped; None if it occurs in neither form."""
    if value.encode("utf-8") in body:
        return value
    escaped = json.dumps(value)[1:-1]
    return escaped if escaped.encode("utf-8") in body else None


def record_definition_facts(rec: recorder.Recorder, body: bytes, fetched) -> bool:
    found = definition_from_catalog(body)
    if not found:
        return False
    rec.fact(
        "priceusd_definition",
        statement=(
            "Coin Metrics catalogue entry for PriceUSD: value_as_published is the sentence that states "
            "the time the daily value refers to (the whole description when no sentence names a time); "
            "description_full is the whole description"
        ),
        fixture=fetched.fixture,
        value_as_published=raw_form(found["sentence"], body),
        sentence_decoded=found["sentence"],
        sentence_names_a_time=found["sentence_has_time"],
        description_full=found["description"],
    )
    return True


def credit_sentence(text: str) -> str | None:
    """A tag-free span of the raw page that holds the licence or credit wording, or None."""
    for match in re.finditer(r"[^<>]{0,300}", text):
        span = match.group(0)
        if any(word.lower() in span.lower() for word in CM_CREDIT_WORDS):
            cleaned = span.strip()
            if cleaned:
                return cleaned
    return None


def record_credit_facts(rec: recorder.Recorder, text: str, fetched, encoding: str, source_name: str) -> bool:
    span = credit_sentence(text)
    if not span:
        return False
    rec.fact(
        "coinmetrics_credit",
        statement=(
            f"Licence or credit wording for Coin Metrics Community data, first tag-free span of {source_name} "
            "that holds one of the credit words, exactly as in the page bytes"
        ),
        fixture=fetched.fixture,
        value_as_published=span,
        encoding=encoding,
        credit_words=list(CM_CREDIT_WORDS),
    )
    return True


def record_credit_not_found(rec: recorder.Recorder, reason: str, location: str | None = None) -> None:
    """The Coin Metrics credit stays unverified: why, and where a redirect pointed (never followed)."""
    rec.fact(
        "coinmetrics_credit_not_found",
        statement=(
            "The Coin Metrics credit and licence wording for Community data was not found: the terms page "
            "request did not yield it. The credit stays unverified (K29) and the owner must decide"
        ),
        reason=reason,
        redirect_location=location,
    )


def terms_followup_url(text: str, base: str) -> str | None:
    """A link on the page whose href or text names terms, licence or attribution, on an allowed host."""
    collector = _AnchorCollector()
    collector.feed(text)
    for href in collector.hrefs:
        target = urljoin(base, href)
        if host_allowed("coinmetrics", target) and re.search(r"terms|licen|attribution", target, re.I):
            return target
    return None


def part_coinmetrics() -> int:
    try:
        with make_recorder("coinmetrics", max_bytes=5_000_000) as rec:
            # (a) the PriceUSD definition
            fetched = fetch_checked(rec, "coinmetrics", "priceusd_definition", CM_DEFINITION_URL, "json")
            defined = fetched.status == 200 and record_definition_facts(rec, fetched.body, fetched)
            print(f"priceusd_definition: status {fetched.status} recorded {defined}")
            if not defined:
                raise Stop("STOP: the PriceUSD definition was not found in the catalogue response; inspect the fixture")
            # (b) the series, following next_page_url only on the same host
            pages, rows, url, name = 0, 0, CM_SERIES_URL, "priceusd_btc_1d"
            first_date = last_date = None
            while url:
                pages += 1
                fetched = fetch_checked(rec, "coinmetrics", name, url, "json")
                if fetched.status != 200:
                    raise Stop(f"STOP: series page {pages} returned HTTP {fetched.status}")
                pairs = loader.parse_priceusd(fetched.body)
                rows += len(pairs)
                first_date = first_date or pairs[0][0]
                last_date = pairs[-1][0]
                nxt = json.loads(fetched.body).get("next_page_url")
                if nxt and not host_allowed("coinmetrics", nxt):
                    raise Stop("STOP: next_page_url leaves the Coin Metrics hosts")
                url, name = nxt, f"priceusd_btc_1d_{pages + 1}"
            rec.fact(
                "priceusd_series",
                statement="PriceUSD daily for btc from the community API: pages, rows, first and last date stamped",
                fixture="tests/fixtures_returns/coinmetrics/priceusd_btc_1d.json",
                pages=pages,
                rows=rows,
                first_date=first_date,
                last_date=last_date,
            )
            print(f"priceusd_btc_1d: pages {pages} rows {rows} first {first_date} last {last_date}")
            # (c) the credit and licence wording, at most two pages
            try:
                terms = fetch_checked(rec, "coinmetrics", "coinmetrics_terms", CM_TERMS_URL, "html")
            except Stop as exc:
                record_credit_not_found(rec, str(exc))
                raise
            text, encoding = _decode(terms.body)
            credited = terms.status == 200 and record_credit_facts(rec, text, terms, encoding, "coinmetrics_terms")
            print(f"coinmetrics_terms: status {terms.status} credit wording found {credited}")
            if not credited and terms.status == 200:
                follow = terms_followup_url(text, CM_TERMS_URL)
                if follow:
                    second = fetch_checked(rec, "coinmetrics", "coinmetrics_terms_2", follow, "html")
                    text2, encoding2 = _decode(second.body)
                    credited = second.status == 200 and record_credit_facts(
                        rec, text2, second, encoding2, "coinmetrics_terms_2"
                    )
                    print(f"coinmetrics_terms_2: status {second.status} credit wording found {credited}")
            if not credited:
                record_credit_not_found(rec, "no licence or credit wording on the pages fetched within budget")
    except recorder.HostDenied as exc:
        return _denied(exc)
    except Stop as exc:
        print(exc)
        return exc.code
    except ValueError as exc:
        print(f"SELF-CHECK FAILED: {exc}")
        return 1
    return 0


# -- FRED CBBTCUSD: private cross-check, body withheld (K37, D-01) ------------------------------------------

FRED_GRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CBBTCUSD"
FRED_SERIES_URL = "https://fred.stlouisfed.org/series/CBBTCUSD"
FRED_WITHHELD_REASON = (
    "Coinbase copyright; private cross-check only; month-end summary statistics recorded, body not stored (K37, D-01)"
)
TOLERANCE = {"corr_min": 0.99, "max_abs_diff_max": 0.05, "median_abs_diff_max": 0.01}
TOLERANCE_REASON = (
    "The research suggested a 0.02 maximum, but a Coinbase 5 PM Pacific stamp and a midnight UTC stamp can differ by "
    "up to an hour at each month end, which alone moves a monthly return by about one percent in volatile months; "
    "a one-day misalignment shows as a correlation near 0.97 and differences near 0.1, which this tolerance still catches"
)


def _pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx, my = math.fsum(xs) / n, math.fsum(ys) / n
    sxy = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = math.fsum((x - mx) ** 2 for x in xs)
    syy = math.fsum((y - my) ** 2 for y in ys)
    return sxy / math.sqrt(sxx * syy)


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def compare_monthly(a: dict[str, float], b: dict[str, float]) -> dict:
    """Agreement of two monthly return series on their common months (statistics only)."""
    months = sorted(set(a) & set(b))
    if len(months) < 3:
        raise ValueError("fewer than three common months")
    diffs = [abs(a[m] - b[m]) for m in months]
    return {
        "n_months": len(months),
        "first_month": months[0],
        "last_month": months[-1],
        "corr": _pearson([a[m] for m in months], [b[m] for m in months]),
        "max_abs_diff": max(diffs),
        "max_abs_diff_month": months[diffs.index(max(diffs))],
        "median_abs_diff": _median(diffs),
        "n_months_diff_over_0_02": sum(1 for d in diffs if d > 0.02),
        "n_months_diff_over_0_05": sum(1 for d in diffs if d > 0.05),
    }


def within_tolerance(stats: dict) -> bool:
    return (
        stats["corr"] >= TOLERANCE["corr_min"]
        and stats["max_abs_diff"] <= TOLERANCE["max_abs_diff_max"]
        and stats["median_abs_diff"] <= TOLERANCE["median_abs_diff_max"]
    )


def record_series_page_notes(rec: recorder.Recorder, body: bytes, status: int) -> None:
    """Citation and copyright lines of the FRED series page, quoted as data (the body is not stored)."""
    text, _ = _decode(body)
    flat = page_text(_strip_scripts(text)) if status == 200 else ""
    notes = {}
    for label, pattern in (
        ("copyright", r"Copyright[^.]{0,200}\."),
        ("citation", r"Suggested Citation:.{0,300}?St\. Louis;\s*https?://\S+"),
        ("source", r"Source:\s.{0,200}?Frequency:[A-Za-z0-9, \-]{0,30}?(?= Notes:)"),
    ):
        match = re.search(pattern, flat)
        if match:
            notes[label] = match.group(0).strip()
    if notes:
        rec.fact(
            "fred_series_notes",
            statement="Copyright, suggested citation and source lines of the FRED CBBTCUSD series page (visible text, page body withheld)",
            status=status,
            notes=notes,
        )
    else:
        rec.fact(
            "fred_series_notes_not_found",
            statement="No copyright, citation or source line was found in the FRED CBBTCUSD series page text",
            status=status,
        )


def part_fred() -> int:
    try:
        coinmetrics = recorder.load_evidence("coinmetrics", root=EVIDENCE_ROOT)
        definition = coinmetrics[("coinmetrics", "fact", "priceusd_definition")]["value_as_published"]
        daily = loader.load_bitcoin_daily(FIXTURES_ROOT, "priceusd_btc_1d")
        with make_recorder("fred") as rec:
            graph = fetch_checked(
                rec, "fred", "fredgraph_cbbtcusd", FRED_GRAPH_URL, "csv",
                withhold_body=True, withheld_reason=FRED_WITHHELD_REASON,
            )
            if graph.status != 200:
                print(f"SELF-CHECK FAILED: HTTP status {graph.status} for fredgraph_cbbtcusd")
                return 1
            levels, fallbacks = loader.fred_month_end_values(graph.body.decode("utf-8-sig"), "CBBTCUSD")
            fred_returns = loader.log_returns_from_levels(levels)
            documented = compare_monthly(loader.bitcoin_month_end_log_returns(daily), fred_returns)
            alternative = compare_monthly(loader.bitcoin_month_end_log_returns(daily, shift_days=-1), fred_returns)
            verdict = "within tolerance" if within_tolerance(documented) else "outside tolerance"
            rec.fact(
                "cbbtcusd_cross_check",
                statement=(
                    "Month-end log returns of Coin Metrics PriceUSD against FRED CBBTCUSD on their common months: "
                    "summary statistics only, no price level; the FRED body is not stored"
                ),
                convention_documented=(
                    "PriceUSD value stamped on the last calendar day of the month; Coin Metrics definition: " + definition
                ),
                fallback_days=fallbacks,
                alternative_convention={
                    "description": "PriceUSD value stamped on the first day of the next month",
                    **alternative,
                },
                tolerance=TOLERANCE,
                tolerance_reason=TOLERANCE_REASON,
                verdict=verdict,
                **documented,
            )
            print(
                f"cbbtcusd_cross_check: n {documented['n_months']} {documented['first_month']} to {documented['last_month']} "
                f"corr {documented['corr']:.4f} max_abs_diff {documented['max_abs_diff']:.4f} "
                f"median_abs_diff {documented['median_abs_diff']:.4f} fallback months {fallbacks} -> {verdict}"
            )
            print(
                f"largest difference in month {documented['max_abs_diff_month']}; months over 0.02: "
                f"{documented['n_months_diff_over_0_02']}; months over 0.05: {documented['n_months_diff_over_0_05']}"
            )
            print(
                f"alternative (next-month first day): corr {alternative['corr']:.4f} "
                f"max_abs_diff {alternative['max_abs_diff']:.4f} median_abs_diff {alternative['median_abs_diff']:.4f}"
            )
            series = fetch_checked(
                rec, "fred", "fred_series_cbbtcusd", FRED_SERIES_URL, "html",
                withhold_body=True, withheld_reason=FRED_WITHHELD_REASON,
            )
            record_series_page_notes(rec, series.body, series.status)
            if verdict != "within tolerance":
                print("STOP: the Coin Metrics month-end convention is outside tolerance against CBBTCUSD")
                return 2
    except recorder.HostDenied as exc:
        return _denied(exc)
    except Stop as exc:
        print(exc)
        return exc.code
    except (ValueError, KeyError) as exc:
        print(f"SELF-CHECK FAILED: {type(exc).__name__}: {exc}")
        return 1
    return 0


# -- descriptive checks of the returns files (no network, no index, D-10) --------------------------------


def part_describe() -> int:
    french_files = {t: fixture_name(n) for t, n in FRENCH_FILES.items()}
    series = loader.load_targets(FIXTURES_ROOT, french_files, "priceusd_btc_1d")
    for target in loader.TARGET_IDS:
        s = loader.descriptive_summary(series[target])
        print(
            f"{target}: count {s['count']} first {s['first']} last {s['last']} "
            f"mean {s['mean']:.6f} sd {s['sd']:.6f} min {s['min']:.6f} max {s['max']:.6f}"
        )
    us_rows = loader.load_french_rows(FIXTURES_ROOT, french_files["french_us"])
    for target in loader.TARGET_IDS:
        if not target.startswith("french_") or target == "french_us":
            continue
        rows = loader.load_french_rows(FIXTURES_ROOT, french_files[target])
        diffs = loader.rf_differences(us_rows, rows)
        overlap = len({r.month for r in us_rows} & {r.month for r in rows})
        largest = max((abs(a - b) for _, a, b in diffs), default=0.0)
        print(f"rf {target} vs french_us: overlapping months {overlap} differing {len(diffs)} largest abs difference {largest:.2f}")
    print(f"last common month {loader.last_common_month(series)}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=PARTS)
    args = parser.parse_args(argv)
    runners = {
        "tracer": part_tracer,
        "french": part_french,
        "coinmetrics": part_coinmetrics,
        "describe": part_describe,
        "fred": part_fred,
    }
    return runners[args.part]()


if __name__ == "__main__":
    sys.exit(main())
