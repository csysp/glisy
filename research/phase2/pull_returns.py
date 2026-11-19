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
                raise Stop(f"STOP: redirect for {name} leaves the host or repeats ({urlsplit(target).hostname})")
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


def discover_french_links(rec: recorder.Recorder, text: str, fetched, encoding: str) -> dict[str, str]:
    """Resolve every FRENCH_FILES name against the library page; record the discovery facts."""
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", required=True, choices=PARTS)
    args = parser.parse_args(argv)
    return {"tracer": part_tracer}[args.part]()


if __name__ == "__main__":
    sys.exit(main())
