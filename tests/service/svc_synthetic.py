"""Synthetic FRED v1 real-time documents, derived from recorded ALFRED and fredgraph files.

EVERYTHING THIS MODULE WRITES IS SYNTHETIC. No keyed ``series/observations`` response was ever
recorded (assumption A1, brief phase 4 research), so the v1 real-time-range document shape
``{realtime_start, realtime_end, date, value}`` with ``count``/``offset``/``limit`` paging is
documentation-level only. The documents here reproduce that shape from recorded publisher files:
every number comes from a named recorded file at generation time (the ALFRED vintage matrix, the
ALFRED single-vintage csv files, the fredgraph history) and nothing is typed in. They are never
publisher responses and must never be stored under ``tests/fixtures``; the committed outputs live in
``tests/fixtures_service/fred_v1`` beside a README and sidecars that say so. The first keyed live run
must record a real v1 response to replace them.

Functions
---------
``first_vintage_dates``          first real vintage per series, from the downloaddata form pages
``v1_realtime_from_matrix``      paged v1 documents from the recorded vintage matrix zip
``v1_realtime_from_vintage_csvs``  one v1 document from recorded single-vintage csv files
``v1_realtime_full``             on-the-fly document of a series' fredgraph history (backfill tests)
``build_committed``              write the committed synthetic files deterministically
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from gli.core import modes
from gli.methodology_io import load_methodology

REPO_ROOT = Path(__file__).resolve().parents[2]
ALFRED = "tests/fixtures/alfred"
HISTORY = "tests/fixtures_history/fred"
METHODOLOGY = "methodology/gli-v1.0.toml"
FIXTURE_DIR = "tests/fixtures_service/fred_v1"
GENERATED_BY = "tests/service/svc_synthetic.py:build_committed"
ASSUMPTION = "A1: the v1 real-time row shape is documentation-level; no keyed v1 response was ever recorded"
# A synthetic file is never fetched; the sidecar key `fetched_utc` holds this sentinel, not a time.
NOT_FETCHED = "1970-01-01T00:00:00Z"
OBSERVATION_START = "2002-12-01"
REALTIME_START = "1776-07-04"
REALTIME_END = "9999-12-31"
V1_URL = "https://api.stlouisfed.org/fred/series/observations"
V1_LIMIT = 100000
WALCL_PAGE_LIMIT = 5  # rows per committed WALCL page: the recorded matrix holds 8 rows, so two pages

# methodology series id of the three FRED series that are not H.10 rates
METHODOLOGY_ID = {"WALCL": "us_fed_total_assets", "WDTGAL": "us_tga", "M2NS": "us_m2"}

_COLUMN = re.compile(r"^(.+)_(\d{4})(\d{2})(\d{2})$")
_OPTION = re.compile(r'<option value="(\d{4}-\d{2}-\d{2})"')


# -- first vintages ----------------------------------------------------------------------------


def first_vintage_dates(repo_root: Path) -> dict[str, str]:
    """``{FRED id: earliest vintage date}`` read from the ``form_selected_vintage_dates`` select of
    every ``tests/fixtures/alfred/downloaddata_*.html`` page (the page lists real vintages)."""
    out: dict[str, str] = {}
    for page in sorted((Path(repo_root) / ALFRED).glob("downloaddata_*.html")):
        text = page.read_text(encoding="utf-8")
        start = text.index('name="form[selected_vintage_dates][]"')
        end = text.index("</select>", start)
        dates = _OPTION.findall(text[start:end])
        if not dates:
            raise ValueError(f"{page.name}: no vintage dates found")
        out[page.stem.split("_", 1)[1].upper()] = min(dates)
    return out


# -- turning vintage columns into real-time rows ----------------------------------------------


def _runs(obs_date: str, cells: list[tuple[str, str]]) -> list[dict]:
    """Real-time rows of one observation date from ``(vintage date, text)`` cells in vintage
    order: one row per run of equal values; a blank cell means "not known yet" and is skipped."""
    runs: list[list[str]] = []
    for vintage, text in cells:
        if text == "":
            continue
        if runs and runs[-1][0] == text:
            continue
        runs.append([text, vintage])
    rows = []
    for index, (text, start) in enumerate(runs):
        if index + 1 < len(runs):
            end = (dt.date.fromisoformat(runs[index + 1][1]) - dt.timedelta(days=1)).isoformat()
        else:
            end = REALTIME_END
        rows.append({"date": obs_date, "realtime_start": start, "realtime_end": end, "value": text})
    return rows


def _vintage(column: str, series_id: str) -> str:
    match = _COLUMN.match(column)
    if not match or match[1] != series_id:
        raise ValueError(f"unexpected vintage column {column!r} for {series_id}")
    return f"{match[2]}-{match[3]}-{match[4]}"


def _rows_from_matrix(text: str, series_id: str) -> list[dict]:
    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader)
    vintages = [_vintage(c, series_id) for c in header[1:]]
    rows: list[dict] = []
    for line in reader:
        if not line:
            continue
        rows.extend(_runs(line[0], list(zip(vintages, line[1:], strict=True))))
    return sorted(rows, key=lambda r: (r["date"], r["realtime_start"]))


def _document(rows: list[dict], *, offset: int, limit: int, count: int | None = None) -> dict:
    return {
        "count": len(rows) if count is None else count,
        "file_type": "json",
        "limit": limit,
        "observation_end": REALTIME_END,
        "observation_start": OBSERVATION_START,
        "observations": rows[offset : offset + limit],
        "offset": offset,
        "order_by": "observation_date",
        "output_type": 1,
        "realtime_end": REALTIME_END,
        "realtime_start": REALTIME_START,
        "sort_order": "asc",
        "synthetic": True,
        "units": "lin",
    }


def v1_realtime_from_matrix(zip_path, series_id: str, *, limit: int) -> list[dict]:
    """Paged v1 documents (a list, one per page of ``limit`` rows) from the recorded vintage matrix zip."""
    with zipfile.ZipFile(zip_path) as archive:
        names = [n for n in archive.namelist() if n.startswith("vintages_starting_") and n.endswith(".csv")]
        if len(names) != 1:
            raise ValueError("expected exactly one vintage matrix in the zip")
        text = archive.read(names[0]).decode("utf-8")
    rows = _rows_from_matrix(text, series_id)
    return [_document(rows, offset=offset, limit=limit, count=len(rows)) for offset in range(0, len(rows), limit)]


def v1_realtime_from_vintage_csvs(paths, series_id: str) -> dict:
    """One v1 document from recorded single-vintage csv files (``observation_date,<ID>_<YYYYMMDD>``).

    Each file is one vintage; a date absent from a file is simply not listed in that vintage.
    """
    cells: dict[str, list[tuple[str, str]]] = {}
    for path in sorted((Path(p) for p in paths), key=lambda p: p.name):
        reader = csv.reader(io.StringIO(path.read_text(encoding="utf-8"), newline=""))
        header = next(reader)
        if len(header) != 2:
            raise ValueError(f"{path.name}: expected one vintage column")
        vintage = _vintage(header[1], series_id)
        for line in reader:
            if line:
                cells.setdefault(line[0], []).append((vintage, line[1]))
    rows: list[dict] = []
    for obs_date in sorted(cells):
        rows.extend(_runs(obs_date, sorted(cells[obs_date])))
    rows.sort(key=lambda r: (r["date"], r["realtime_start"]))
    return _document(rows, offset=0, limit=V1_LIMIT)


def v1_realtime_full(series_id: str, repo_root, params: dict) -> dict:
    """The fredgraph history of ``series_id`` as one v1 real-time document (a page of it).

    ``params`` is the query mapping of the request (``observation_start``, ``limit``, ``offset``).
    Each row's ``realtime_start`` is the later of the series' first real vintage date and the date
    the methodology publication rule makes the observation available; ``realtime_end`` is 9999-12-31.
    Built on the fly for backfill tests, never committed.
    """
    root = Path(repo_root)
    first = first_vintage_dates(root)[series_id]
    method, _sha, _body = load_methodology(root / METHODOLOGY)
    method_id = METHODOLOGY_ID.get(series_id, series_id)
    start = str(params.get("observation_start", OBSERVATION_START))
    with (root / HISTORY / f"fredgraph_{series_id.lower()}.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if header != ["observation_date", series_id]:
            raise ValueError(f"unexpected fredgraph header {header!r}")
        rows = []
        for date, value in reader:
            if date < start:
                continue
            if value in ("", "."):
                continue
            published = modes.published_on(method_id, date, method).isoformat()
            rows.append(
                {"date": date, "realtime_start": max(first, published), "realtime_end": REALTIME_END, "value": value}
            )
    limit = int(params.get("limit", V1_LIMIT))
    offset = int(params.get("offset", 0))
    return _document(rows, offset=offset, limit=limit, count=len(rows))


# -- the committed files -----------------------------------------------------------------------


def _url(series_id: str, *, limit: int, offset: int) -> str:
    """The canonical request URL (no key) a FRED v1 real-time request has for this page."""
    return (
        f"{V1_URL}?series_id={series_id}&file_type=json&observation_start={OBSERVATION_START}"
        f"&limit={limit}&offset={offset}&realtime_start={REALTIME_START}&realtime_end={REALTIME_END}"
    )


def _body(doc: dict) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sidecar(name: str, url: str, body: bytes, derived_from: list[str]) -> dict:
    return {
        "assumption": ASSUMPTION,
        "body_encoding": "decoded",
        "body_withheld": False,
        "bytes": len(body),
        "client": "none (synthetic, never fetched)",
        "derived_from": derived_from,
        "ext": "json",
        "family": "fred_v1",
        "fetched_utc": NOT_FETCHED,
        "generated_by": GENERATED_BY,
        "headers": {"content-type": "application/json; charset=UTF-8"},
        "http_version": "HTTP/1.1",
        "method": "GET",
        "name": name,
        "request_form_keys": [],
        "sha256": hashlib.sha256(body).hexdigest(),
        "status": 200,
        "synthetic": True,
        "url": url,
        "wire_content_encoding": None,
        "withheld_reason": None,
    }


def committed_files(repo_root=None) -> dict[str, bytes]:
    """``{file name: bytes}`` of the six committed synthetic files, built from the recorded sources."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    out: dict[str, bytes] = {}

    def add(name: str, doc: dict, url: str, derived: list[str]) -> None:
        body = _body(doc)
        out[f"{name}.json"] = body
        sidecar = _sidecar(name, url, body, derived)
        out[f"{name}.meta.json"] = (json.dumps(sidecar, indent=2, sort_keys=True) + "\n").encode("utf-8")

    pages = v1_realtime_from_matrix(root / ALFRED / "downloaddata_post_walcl.zip", "WALCL", limit=WALCL_PAGE_LIMIT)
    walcl_from = [f"{ALFRED}/downloaddata_post_walcl.zip"]
    for number, doc in enumerate(pages, start=1):
        url = _url("WALCL", limit=WALCL_PAGE_LIMIT, offset=doc["offset"])
        add(f"WALCL_rt_page{number}", doc, url, walcl_from)
    wtregen = [root / ALFRED / "vintage_wtregen_20251105.csv", root / ALFRED / "vintage_wtregen_20251204.csv"]
    add(
        "WTREGEN_rt",
        v1_realtime_from_vintage_csvs(wtregen, "WTREGEN"),
        _url("WTREGEN", limit=V1_LIMIT, offset=0),
        [f"{ALFRED}/{p.name}" for p in wtregen],
    )
    return out


def build_committed(out_dir, repo_root=None) -> list[Path]:
    """Write the six committed files into ``out_dir`` (created if needed); return their paths."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for name, data in sorted(committed_files(repo_root).items()):
        path = target / name
        path.write_bytes(data)
        written.append(path)
    return written
