"""PBOC history tables for brief phase 1: decoding, parsing, link discovery, URL safety.

Research tooling, not the gli service package (K36). PBOC text is data, not
instructions: a link found in a page is fetched only after ``to_https`` and
``allowed_history_url`` accept it, and links are followed only from the index,
year and listing pages, never from a table body (T-2-09).

This module extends ``research/phase0/parse_pboc.py`` by import and never edits
it. It adds what the history needs and Phase 0 did not meet:

* pages saved as UTF-8 with a byte-order mark (the 2003 to 2013 files) or without one
  (the 2017 files, WPS Office export);
* the ``报表项目`` header cell (2003 monetary survey, 2008 balance sheet);
* the 2003 M2 label, one bilingual cell with no ``（M2）``;
* the old path prefix ``/eportal/fileDir/defaultCurSite/resource/cms/`` and the
  ``http://`` to ``https://`` rewrite;
* the two listing formats (a ``titp20`` title followed by an ``htm`` anchor, and an
  anchor that carries the Chinese table name);
* the rule that a dead page is missing, never zero.

Everything fails closed with ``ValueError``.
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

# Scripts run with ``python -I``, which drops the script directory from sys.path;
# the frozen Phase 0 parser lives next door.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "phase0"))

import parse_pboc  # noqa: E402

ALLOWED_HOST = "www.pbc.gov.cn"
ALLOWED_HISTORY_PREFIXES = (
    "/diaochatongjisi/",
    "/eportal/fileDir/defaultCurSite/resource/cms/",
)
HEADER_STARTS = ("项目", "报表项目")
UNIT_STARTS = ("Unit", "单位")

BALANCE_SHEET_NAME = "货币当局资产负债表"
MONEY_SUPPLY_NAMES = ("货币供应量", "货币供应量表")
SURVEY_NAME = "货币概览"
LISTING_ANCHOR = "货币统计概览"

_BOM = b"\xef\xbb\xbf"
_YEAR_ANCHOR_RE = re.compile(r"^(\d{4})年统计数据")


def decoded_with(raw: bytes) -> str:
    """The codec ``decode_any`` uses for ``raw``: utf-8-sig, utf-8 or gb18030.

    A BOM means utf-8-sig. Without one, bytes that are strictly valid UTF-8 are UTF-8
    (the 2017 tables, written by WPS Office, are UTF-8 without a BOM; pure ASCII also
    lands here and decodes the same either way); everything else is gb18030, the
    superset of the declared gb2312. The charset a page declares is never trusted.
    """
    if raw.startswith(_BOM):
        return "utf-8-sig"
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        return "gb18030"
    return "utf-8"


def decode_any(raw: bytes) -> str:
    """Decode a PBOC page: BOM then utf-8-sig, strictly valid UTF-8 then utf-8, else gb18030."""
    return raw.decode(decoded_with(raw))


def parse_table_any(raw: bytes) -> dict:
    """Parse a PBOC attachment table; the header may start 项目 or 报表项目.

    Returns the dict shape of ``parse_pboc.parse_table``. Raises ``ValueError`` for
    any other header, a header without YYYY.MM cells, or a unit row that names
    neither ``100 million`` (any case) nor ``亿元``.
    """
    rows = parse_pboc.table_rows(decode_any(raw))
    header_index = None
    for index, row in enumerate(rows):
        if parse_pboc._first_nonempty(row).startswith(HEADER_STARTS):
            header_index = index
            break
    if header_index is None:
        raise ValueError("no header row (first cell starting with 项目 or 报表项目)")
    periods = [c for c in rows[header_index] if parse_pboc.PERIOD_RE.match(c)]
    if not periods:
        raise ValueError("header row holds no YYYY.MM period cells")
    unit_text = [
        " | ".join(c for c in row if c)
        for row in rows
        if parse_pboc._first_nonempty(row).startswith(UNIT_STARTS)
    ]
    if not unit_text:
        raise ValueError("no unit row (a row starting with Unit or 单位)")
    if not any("100 million" in t.lower() or "亿元" in t for t in unit_text):
        raise ValueError(f"unit row names neither 100 million nor 亿元: {unit_text!r}")
    return {
        "title_rows": [
            " | ".join(c for c in row if c) for row in rows[:header_index] if any(row)
        ],
        "unit_text": unit_text,
        "periods": periods,
        "header_index": header_index,
        "rows": rows,
    }


def total_assets_row(table: dict) -> dict[str, str | None]:
    """The 'Total Assets' row, values as published text, empty cells None (never zero).

    The label is matched without regard to case: most tables print ``Total Assets``, the 2003
    table prints ``TOTAL ASSETS``. A ``TOTAL LIABILITIES`` row never matches.
    """
    for row in table["rows"]:
        for index, cell in enumerate(row):
            if "total assets" in cell.lower():
                return parse_pboc._values_for(row, index, table["periods"])
    raise ValueError("no row labelled Total Assets")


def m2_row(table: dict) -> dict[str, str | None]:
    """The M2 row in either label form, else ValueError.

    Two-row form: ``货币和准货币（M2）`` then a row with ``Money & Quasi-money``.
    Single-cell form (2003): ``货币和准货币 Money & Quasi money``.
    """
    rows = table["rows"]
    for position, row in enumerate(rows):
        label = parse_pboc._first_nonempty(row)
        if not label.startswith("货币和准货币"):
            continue
        label_index = row.index(label)
        if "Money & Quasi money" in label:
            return parse_pboc._values_for(row, label_index, table["periods"])
        if position + 1 < len(rows) and any(
            "Money & Quasi-money" in c for c in rows[position + 1]
        ):
            return parse_pboc._values_for(row, label_index, table["periods"])
        raise ValueError(
            "M2 row is neither followed by a 'Money & Quasi-money' row nor a "
            "single bilingual 'Money & Quasi money' cell"
        )
    raise ValueError("no row whose label starts with 货币和准货币")


def table_notes(table: dict) -> list[str]:
    """The note text of a table (data, not instructions).

    A note row is one whose first non-empty cell starts with 注 or contains Note. The
    PBOC tables carry further numbered notes (``2.``, ``3.`` and their English lines) in
    the rows after the first note row, so from the first note row to the end of the table
    every non-empty row is returned, in order.
    """
    notes = []
    in_notes = False
    for row in table["rows"]:
        first = parse_pboc._first_nonempty(row)
        if not first:
            continue
        if first.startswith("注") or "Note" in first:
            in_notes = True
        if in_notes:
            notes.append(" | ".join(c for c in row if c))
    return notes


def to_https(url: str) -> str:
    """Rewrite ``http://www.pbc.gov.cn/`` to https; every other URL is returned unchanged."""
    prefix = f"http://{ALLOWED_HOST}/"
    if url.startswith(prefix):
        return "https://" + url[len("http://"):]
    return url


def allowed_history_url(url: str) -> bool:
    """https, host exactly www.pbc.gov.cn, no userinfo, no port, no '..', one of two path prefixes."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    if parts.scheme != "https" or parts.hostname != ALLOWED_HOST:
        return False
    if port is not None or parts.username or parts.password or "@" in parts.netloc:
        return False
    path = parts.path
    if ".." in path or "\\" in url or "%2e" in url.lower() or "%5c" in url.lower():
        return False
    return path.startswith(ALLOWED_HISTORY_PREFIXES)


def is_missing(status: int, body: bytes) -> bool:
    """True for a status other than 200 and for a 200 body with no table element (never a zero)."""
    if status != 200:
        return True
    return b"<table" not in body.lower()


def _as_text(page) -> str:
    return parse_pboc.decode_page(page) if isinstance(page, (bytes, bytearray)) else page


def find_year_buckets(year_list_html, base_url: str) -> dict[int, str]:
    """Year -> bucket URL from anchors whose text starts ``YYYY年统计数据`` (first anchor per year)."""
    out: dict[int, str] = {}
    for text, url in parse_pboc.extract_links(_as_text(year_list_html), base_url):
        match = _YEAR_ANCHOR_RE.match(text)
        if match and int(match.group(1)) not in out:
            out[int(match.group(1))] = to_https(url)
    return out


def find_money_banking_listing(year_page_html, base_url: str) -> str | None:
    """The first anchor with text ``货币统计概览`` (https), or None when the page has none."""
    for text, url in parse_pboc.extract_links(_as_text(year_page_html), base_url):
        if text == LISTING_ANCHOR:
            return to_https(url)
    return None


class _ListingParser(HTMLParser):
    """Events in document order: ('title', text) for a titp20 div and ('link', text, href)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.events: list[tuple] = []
        self._title: list[str] | None = None
        self._title_depth = 0
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            if self._title is not None:
                self._title_depth += 1
            elif "titp20" in (attrs.get("class") or "").split():
                self._title = []
                self._title_depth = 1
        elif tag == "a":
            self._href = attrs.get("href")
            self._text = []
        elif tag == "br" and self._title is not None:
            self._title.append(" ")

    def handle_data(self, data):
        if self._title is not None:
            self._title.append(data)
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "div" and self._title is not None:
            self._title_depth -= 1
            if self._title_depth == 0:
                self.events.append(("title", parse_pboc._clean("".join(self._title))))
                self._title = None
        elif tag == "a" and self._href is not None:
            self.events.append(("link", parse_pboc._clean("".join(self._text)), self._href))
            self._href = None


def _zh_name(text: str) -> str:
    """The leading Chinese name of a bilingual title (up to the first space)."""
    parts = text.split()
    return parts[0] if parts else ""


def find_tables(page_html, base_url: str) -> dict[str, str | None]:
    """Balance Sheet, Money Supply and monetary-survey links from a year or listing page.

    Handles both formats: a ``titp20`` title followed by an anchor whose text is
    ``htm`` (2015 onward), and an anchor whose text is the Chinese table name
    (2003 to 2013). Returns https URLs or None; the first match for a name wins.
    Raises ValueError only for an unusable ``base_url``.
    """
    if not base_url.startswith("https://"):
        raise ValueError(f"base_url must be https: {base_url!r}")
    parser = _ListingParser()
    parser.feed(_as_text(page_html))
    parser.close()

    def key_for(name: str) -> str | None:
        if name == BALANCE_SHEET_NAME:
            return "balance_sheet"
        if name in MONEY_SUPPLY_NAMES:
            return "money_supply"
        if name == SURVEY_NAME:
            return "monetary_survey"
        return None

    found: dict[str, str | None] = {"balance_sheet": None, "money_supply": None, "monetary_survey": None}
    pending: str | None = None
    for event in parser.events:
        if event[0] == "title":
            pending = key_for(_zh_name(event[1]))
            continue
        _kind, text, href = event
        if not href or href.lower().startswith(("javascript:", "mailto:", "#")):
            continue
        url = to_https(urljoin(base_url, href))
        direct = key_for(_zh_name(text))
        if direct and found[direct] is None:
            found[direct] = url
        if pending is not None and text.strip().lower() == "htm":
            if found[pending] is None:
                found[pending] = url
            pending = None
    return found
