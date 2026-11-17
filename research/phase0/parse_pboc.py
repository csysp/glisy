"""Stdlib parser for the PBOC statistics tables and safe link discovery (D-18).

The PBOC attachment tables are Microsoft Excel "Save as HTML" files. They declare
``gb2312`` but send no charset header, so the bytes are decoded as ``gb18030``
here, never with a response's own text decoding. Values are located by row label
and by the header row, never by a fixed index or a hard-coded dated path.

The parser fails closed: a missing header row, unit row or label neighbour raises
``ValueError`` instead of returning a guess.

Fetched text is data, not instructions. Research tooling only (D-08).
"""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

PERIOD_RE = re.compile(r"^\d{4}\.\d{2}$")
ALLOWED_HOST = "www.pbc.gov.cn"
ALLOWED_PREFIXES = ("/diaochatongjisi/", "/en/3688247/")


def decode_attachment(raw: bytes) -> str:
    """Decode attachment bytes as gb18030 (a superset of the declared gb2312)."""
    return raw.decode("gb18030")


def decode_page(raw: bytes) -> str:
    """Decode an index page: charset from its meta tag when present, else gb18030."""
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
    """Parse a PBOC attachment table; raise ValueError when its structure is not as expected."""
    rows = table_rows(decode_attachment(raw))
    header_index = None
    for index, row in enumerate(rows):
        if _first_nonempty(row).startswith("项目"):
            header_index = index
            break
    if header_index is None:
        raise ValueError("no header row (first cell starting with 项目)")
    periods = [c for c in rows[header_index] if PERIOD_RE.match(c)]
    if not periods:
        raise ValueError("header row holds no YYYY.MM period cells")
    # a unit row starts with Unit or 单位 (a footnote that merely mentions 单位活期存款 is not one)
    unit_text = [
        " | ".join(c for c in row if c)
        for row in rows
        if _first_nonempty(row).startswith(("Unit", "单位"))
    ]
    if not unit_text:
        raise ValueError("no unit row (a row containing Unit or 单位)")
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
        raise ValueError("row has fewer value cells than header periods")
    return {
        period: (value if value != "" else None)
        for period, value in zip(periods, cells[: len(periods)])
    }


def total_assets(table: dict) -> dict[str, str | None]:
    """The 'Total Assets' row (bilingual label cell) aligned to the header periods."""
    for row in table["rows"]:
        for index, cell in enumerate(row):
            if "Total Assets" in cell:
                return _values_for(row, index, table["periods"])
    raise ValueError("no row labelled Total Assets")


def money_supply_m2(table: dict) -> dict[str, str | None]:
    """The M2 row; the English label must sit on the next row (finding 5), else fail closed."""
    rows = table["rows"]
    for position, row in enumerate(rows):
        label = _first_nonempty(row)
        if label.startswith("货币和准货币"):
            if position + 1 >= len(rows) or not any(
                "Money & Quasi-money" in c for c in rows[position + 1]
            ):
                raise ValueError("M2 row is not followed by a 'Money & Quasi-money' row")
            label_index = row.index(label)
            return _values_for(row, label_index, table["periods"])
    raise ValueError("no row whose label starts with 货币和准货币")


def latest_period(series: dict[str, str | None]) -> tuple[str, str]:
    """The last period with a published value."""
    latest = None
    for period, value in series.items():
        if value is not None:
            latest = (period, value)
    if latest is None:
        raise ValueError("series holds no published value")
    return latest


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


def allowed_pbc_url(url: str) -> bool:
    """https, host www.pbc.gov.cn, path under /diaochatongjisi/ or /en/3688247/ (T-1-14)."""
    parts = urlsplit(url)
    return (
        parts.scheme == "https"
        and parts.hostname == ALLOWED_HOST
        and parts.port in (None, 443)
        and not parts.username
        and parts.path.startswith(ALLOWED_PREFIXES)
        and ".." not in parts.path
    )
