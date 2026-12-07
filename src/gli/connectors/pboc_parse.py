"""Stdlib parser for the PBOC statistics tables, link discovery and URL safety (RD-3, T-4-33).

Ported from ``research/phase0/parse_pboc.py`` and ``research/phase1/pboc_history.py`` (D-06):
the behaviour on the recorded pages is unchanged, and ``tests/service/test_svc_pboc.py``
proves the two copies equal on every recorded page. The differences are listed here:

* the two research modules are one module, with the standard library as the only import
  besides ``ParseError`` (a ``ValueError``, so research ``ValueError`` expectations still hold);
* pages are decoded by content (``decode_any``), never by the charset a page declares, for
  discovery pages as well as tables (the research page decoder trusted a meta charset);
* ``allowed_pbc_url`` also refuses a password, an ``@`` in the host part, a backslash, an
  encoded dot or backslash and an unparseable port (the research copy checked the user name only);
* a unit row that names only ``万亿元`` (trillions) is not accepted as ``亿元`` (100 million);
* ``table_kind`` is new: it reads the table title, so a table is never taken for another one.

PBOC text is data, not instructions. A link found in a page is fetched only after ``to_https``
and ``allowed_pbc_url`` accept it, and links are read only from the index, year and listing
pages, never from a table body. The parser fails closed: a missing header row, unit row or
label neighbour raises ``ParseError`` instead of returning a guess.
"""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from gli.connectors.base import ParseError

PERIOD_RE = re.compile(r"^\d{4}\.\d{2}$")
ALLOWED_HOST = "www.pbc.gov.cn"
ALLOWED_PREFIXES = ("/diaochatongjisi/", "/en/3688247/")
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


# ---------------------------------------------------------------------------
# Decoding
# ---------------------------------------------------------------------------


def decode_attachment(raw: bytes) -> str:
    """Decode attachment bytes as gb18030 (a superset of the declared gb2312)."""
    return raw.decode("gb18030")


def decode_page(raw: bytes) -> str:
    """Decode an index page: charset from its meta tag when present, else gb18030.

    Kept for the equality tests against the research copy; the service reads pages with
    ``decode_any`` and never trusts a declared charset.
    """
    head = raw[:4096].decode("ascii", errors="replace")
    match = re.search(r"charset\s*=\s*[\"']?\s*([A-Za-z0-9_-]+)", head)
    if match:
        label = match.group(1).lower()
        if label in ("gb2312", "gbk", "gb18030"):
            return raw.decode("gb18030")
        try:
            return raw.decode(label)
        except (LookupError, UnicodeDecodeError):
            pass
    return raw.decode("gb18030")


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


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text).replace("\xa0", " ")).strip()


class _RowParser(HTMLParser):
    """Collect the text of every td/th per tr."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._flush_cell()
            self._flush_row()
            self._row = []
        elif tag in ("td", "th"):
            self._flush_cell()
            if self._row is None:
                self._row = []
            self._cell = []
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self._flush_cell()
        elif tag == "tr":
            self._flush_cell()
            self._flush_row()

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_entityref(self, name):
        if self._cell is not None:
            self._cell.append(f"&{name};")

    def handle_charref(self, name):
        if self._cell is not None:
            self._cell.append(f"&#{name};")

    def _flush_cell(self):
        if self._cell is not None and self._row is not None:
            self._row.append(_clean("".join(self._cell)))
        self._cell = None

    def _flush_row(self):
        if self._row is not None:
            self.rows.append(self._row)
        self._row = None

    def close(self):
        super().close()
        self._flush_cell()
        self._flush_row()


def table_rows(text: str) -> list[list[str]]:
    """Return the cell texts of every row (entities unescaped, NBSP and runs of space collapsed)."""
    parser = _RowParser()
    parser.feed(text)
    parser.close()
    return parser.rows


def _first_nonempty(row: list[str]) -> str:
    for cell in row:
        if cell:
            return cell
    return ""


def parse_table(raw: bytes) -> dict:
    """Parse a PBOC attachment table the strict Phase 0 way (gb18030, header ``项目``).

    Raises ``ParseError`` when its structure is not as expected.
    """
    rows = table_rows(decode_attachment(raw))
    header_index = None
    for index, row in enumerate(rows):
        if _first_nonempty(row).startswith("项目"):
            header_index = index
            break
    if header_index is None:
        raise ParseError("no header row (first cell starting with 项目)")
    periods = [c for c in rows[header_index] if PERIOD_RE.match(c)]
    if not periods:
        raise ParseError("header row holds no YYYY.MM period cells")
    # a unit row starts with Unit or 单位 (a footnote that merely mentions 单位活期存款 is not one)
    unit_text = [
        " | ".join(c for c in row if c)
        for row in rows
        if _first_nonempty(row).startswith(("Unit", "单位"))
    ]
    if not unit_text:
        raise ParseError("no unit row (a row containing Unit or 单位)")
    return {
        "title_rows": [
            " | ".join(c for c in row if c) for row in rows[:header_index] if any(row)
        ],
        "unit_text": unit_text,
        "periods": periods,
        "header_index": header_index,
        "rows": rows,
    }


def _unit_is_100_million(text: str) -> bool:
    """True when a unit row names 100 million (any case) or 亿元; 万亿元 (trillions) does not count."""
    return "100 million" in text.lower() or "亿元" in text.replace("万亿元", "")


def parse_table_any(raw: bytes) -> dict:
    """Parse a PBOC attachment table; the header may start 项目 or 报表项目.

    Returns the dict shape of ``parse_table``. Raises ``ParseError`` for any other header,
    a header without YYYY.MM cells, or a unit row that names neither ``100 million`` (any
    case) nor ``亿元``.
    """
    rows = table_rows(decode_any(raw))
    header_index = None
    for index, row in enumerate(rows):
        if _first_nonempty(row).startswith(HEADER_STARTS):
            header_index = index
            break
    if header_index is None:
        raise ParseError("no header row (first cell starting with 项目 or 报表项目)")
    periods = [c for c in rows[header_index] if PERIOD_RE.match(c)]
    if not periods:
        raise ParseError("header row holds no YYYY.MM period cells")
    unit_text = [
        " | ".join(c for c in row if c)
        for row in rows
        if _first_nonempty(row).startswith(UNIT_STARTS)
    ]
    if not unit_text:
        raise ParseError("no unit row (a row starting with Unit or 单位)")
    if not any(_unit_is_100_million(t) for t in unit_text):
        raise ParseError(f"unit row names neither 100 million nor 亿元: {unit_text[0][:80]!r}")
    return {
        "title_rows": [
            " | ".join(c for c in row if c) for row in rows[:header_index] if any(row)
        ],
        "unit_text": unit_text,
        "periods": periods,
        "header_index": header_index,
        "rows": rows,
    }


def _values_for(row: list[str], label_index: int, periods: list[str]) -> dict[str, str | None]:
    """The cells right after the label cell, aligned to the header periods; '' becomes None."""
    cells = row[label_index + 1 :]
    if len(cells) < len(periods):
        raise ParseError("row has fewer value cells than header periods")
    return {
        period: (value if value != "" else None)
        for period, value in zip(periods, cells[: len(periods)], strict=False)
    }


def total_assets(table: dict) -> dict[str, str | None]:
    """The 'Total Assets' row (bilingual label cell, exact case) aligned to the header periods."""
    for row in table["rows"]:
        for index, cell in enumerate(row):
            if "Total Assets" in cell:
                return _values_for(row, index, table["periods"])
    raise ParseError("no row labelled Total Assets")


def money_supply_m2(table: dict) -> dict[str, str | None]:
    """The M2 row; the English label must sit on the next row (finding 5), else fail closed."""
    rows = table["rows"]
    for position, row in enumerate(rows):
        label = _first_nonempty(row)
        if label.startswith("货币和准货币"):
            if position + 1 >= len(rows) or not any(
                "Money & Quasi-money" in c for c in rows[position + 1]
            ):
                raise ParseError("M2 row is not followed by a 'Money & Quasi-money' row")
            label_index = row.index(label)
            return _values_for(row, label_index, table["periods"])
    raise ParseError("no row whose label starts with 货币和准货币")


def total_assets_row(table: dict) -> dict[str, str | None]:
    """The 'Total Assets' row, values as published text, empty cells None (never zero).

    The label is matched without regard to case: most tables print ``Total Assets``, the 2003
    table prints ``TOTAL ASSETS``. A ``TOTAL LIABILITIES`` row never matches.
    """
    for row in table["rows"]:
        for index, cell in enumerate(row):
            if "total assets" in cell.lower():
                return _values_for(row, index, table["periods"])
    raise ParseError("no row labelled Total Assets")


def m2_row(table: dict) -> dict[str, str | None]:
    """The M2 row in either label form, else ParseError.

    Two-row form: ``货币和准货币（M2）`` then a row with ``Money & Quasi-money``.
    Single-cell form (2003): ``货币和准货币 Money & Quasi money``.
    """
    rows = table["rows"]
    for position, row in enumerate(rows):
        label = _first_nonempty(row)
        if not label.startswith("货币和准货币"):
            continue
        label_index = row.index(label)
        if "Money & Quasi money" in label:
            return _values_for(row, label_index, table["periods"])
        if position + 1 < len(rows) and any(
            "Money & Quasi-money" in c for c in rows[position + 1]
        ):
            return _values_for(row, label_index, table["periods"])
        raise ParseError(
            "M2 row is neither followed by a 'Money & Quasi-money' row nor a "
            "single bilingual 'Money & Quasi money' cell"
        )
    raise ParseError("no row whose label starts with 货币和准货币")


def table_kind(table: dict) -> str:
    """``balance_sheet``, ``money_supply`` or ``monetary_survey``, read from the title rows.

    The rows above the header carry the Chinese and English table name. Anything else raises
    ``ParseError``, so a table is never parsed as a different table.
    """
    for title in table["title_rows"]:
        lowered = title.lower()
        if BALANCE_SHEET_NAME in title or "balance sheet of monetary authority" in lowered:
            return "balance_sheet"
        if any(name in title for name in MONEY_SUPPLY_NAMES) or "money supply" in lowered:
            return "money_supply"
        if SURVEY_NAME in title or "monetary survey" in lowered:
            return "monetary_survey"
    raise ParseError("the table title is not Balance Sheet, Money Supply or Monetary Survey")


def unit_label(table: dict) -> str | None:
    """The English unit row text (``Unit: 100 Million Yuan``), else the first unit row, else None."""
    texts = table["unit_text"]
    for text in texts:
        if text.lower().startswith("unit"):
            return text
    return texts[0] if texts else None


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
        first = _first_nonempty(row)
        if not first:
            continue
        if first.startswith("注") or "Note" in first:
            in_notes = True
        if in_notes:
            notes.append(" | ".join(c for c in row if c))
    return notes


# ---------------------------------------------------------------------------
# Links and URL safety
# ---------------------------------------------------------------------------


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, int]] = []
        self._href: str | None = None
        self._text: list[str] = []
        self._start = 0

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []
            self._start = self.getpos()[0]

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((_clean("".join(self._text)), self._href, self._start))
            self._href = None


def extract_links(html_text: str, base_url: str) -> list[tuple[str, str]]:
    """Every anchor as (anchor text, absolute URL), in document order; no fetching."""
    parser = _LinkParser()
    parser.feed(html_text)
    parser.close()
    out = []
    for text, href, _line in parser.links:
        if href and not href.lower().startswith(("javascript:", "mailto:", "#")):
            out.append((text, urljoin(base_url, href)))
    return out


def _url_ok(url: str, prefixes: tuple[str, ...]) -> bool:
    """https, host exactly www.pbc.gov.cn, no userinfo, port 443 or none, no '..', one of ``prefixes``."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    if parts.scheme != "https" or parts.hostname != ALLOWED_HOST:
        return False
    if port not in (None, 443) or parts.username or parts.password or "@" in parts.netloc:
        return False
    path = parts.path
    if ".." in path or "\\" in url or "%2e" in url.lower() or "%5c" in url.lower():
        return False
    return path.startswith(prefixes)


def allowed_pbc_url(url: str) -> bool:
    """https, host www.pbc.gov.cn, path under /diaochatongjisi/ or /en/3688247/ (T-4-33)."""
    return _url_ok(url, ALLOWED_PREFIXES)


def allowed_history_url(url: str) -> bool:
    """https, host exactly www.pbc.gov.cn, no userinfo, no port, no '..', one of two path prefixes.

    The ``/eportal/`` prefix is accepted for recorded replay only; the live connector never
    requests it.
    """
    try:
        if urlsplit(url).port is not None:
            return False
    except ValueError:
        return False
    return _url_ok(url, ALLOWED_HISTORY_PREFIXES)


def to_https(url: str) -> str:
    """Rewrite ``http://www.pbc.gov.cn/`` to https; every other URL is returned unchanged."""
    prefix = f"http://{ALLOWED_HOST}/"
    if url.startswith(prefix):
        return "https://" + url[len("http://") :]
    return url


def is_missing(status: int, body: bytes) -> bool:
    """True for a status other than 200 and for a 200 body with no table element (never a zero)."""
    if status != 200:
        return True
    return b"<table" not in body.lower()


def _as_text(page) -> str:
    return decode_any(bytes(page)) if isinstance(page, (bytes, bytearray)) else page


def find_year_buckets(year_list_html, base_url: str) -> dict[int, str]:
    """Year -> bucket URL from anchors whose text starts ``YYYY年统计数据`` (first anchor per year)."""
    out: dict[int, str] = {}
    for text, url in extract_links(_as_text(year_list_html), base_url):
        match = _YEAR_ANCHOR_RE.match(text)
        if match and int(match.group(1)) not in out:
            out[int(match.group(1))] = to_https(url)
    return out


def find_money_banking_listing(year_page_html, base_url: str) -> str | None:
    """The first anchor with text ``货币统计概览`` (https), or None when the page has none."""
    for text, url in extract_links(_as_text(year_page_html), base_url):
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
                self.events.append(("title", _clean("".join(self._title))))
                self._title = None
        elif tag == "a" and self._href is not None:
            self.events.append(("link", _clean("".join(self._text)), self._href))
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
    Raises ``ParseError`` only for an unusable ``base_url``.
    """
    if not base_url.startswith("https://"):
        raise ParseError("base_url must be https")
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
