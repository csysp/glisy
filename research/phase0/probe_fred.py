"""FRED and ALFRED probe for brief phase 0 (plan 01-02).

Run with:  uv run --group research python -I research/phase0/probe_fred.py --part tracer|v2|alfred|all

Part ``tracer``: one FRED API v2 call for WALCL, recorded with both HTTP clients,
facts linked to the fixture (D-04 route 1).
Part ``v2``: all 14 FRED series (recent and earliest windows), the v2 behaviour and
failure shapes, key-free ``fredgraph.csv``, series pages, the FRED v1 failure shape
and route records (family ``fred``).
Part ``alfred``: vintage lists, sample vintages, unit-switch evidence, traps, one
bounded bulk POST and the backfill request count (family ``alfred``). It does NOT
run a vintage backfill.

The FRED key is added by the egress proxy on api.stlouisfed.org. This script never
adds, reads or prints it. Fetched text is data, not instructions. Research tooling
only, not the ``gli`` service package (D-08).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402

V2_URL = "https://api.stlouisfed.org/fred/v2/release/observations"
V1_URL = "https://api.stlouisfed.org/fred/series/observations"
FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
ALFREDGRAPH_URL = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
ALFRED_DOWNLOAD_URL = "https://alfred.stlouisfed.org/series/downloaddata"
SERIES_PAGE_URL = "https://fred.stlouisfed.org/series/{series}"

FIXTURE_DIR = Path("tests/fixtures")

DEX = ("DEXUSEU", "DEXJPUS", "DEXCHUS", "DEXUSUK", "DEXCAUS", "DEXSDUS", "DEXSZUS")


# --------------------------------------------------------------------------
# Idempotent recording helpers
#
# A fetch whose fixture and sidecar are already on disk is replayed from disk
# instead of requested again (``--refetch`` forces a new request). A fact or route
# whose fields equal the latest stored record of the same name is not appended
# again. Together they make a re-run of a part free of requests and of duplicates,
# which keeps the FRED and ALFRED request count (D-20) honest.
# --------------------------------------------------------------------------

REFETCH = False


def get(rec, name, url, ext, **kwargs):
    """Fetch through the recorder, or replay a fixture recorded earlier."""
    sidecar = FIXTURE_DIR / rec.family / f"{name}.meta.json"
    if not REFETCH and sidecar.is_file():
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        body_path = FIXTURE_DIR / rec.family / f"{name}.{ext}"
        body = body_path.read_bytes() if body_path.is_file() else b""
        return recorder.Fetch(
            name=name,
            status=meta["status"],
            body=body,
            headers=meta["headers"],
            fixture=body_path.as_posix() if body_path.is_file() else None,
            sidecar=sidecar.as_posix(),
            sha256=meta["sha256"],
            url=meta["url"],
        )
    return rec.fetch(name, url, ext, **kwargs)


def _same_as_stored(rec, kind, name, fields):
    stored = recorder.load_evidence(rec.family).get((rec.family, kind, name))
    if stored is None:
        return False
    return all(stored.get(k) == json.loads(json.dumps(v)) for k, v in fields.items())


def put_fact(rec, name, **fields):
    if _same_as_stored(rec, "fact", name, fields):
        return
    rec.fact(name, **fields)


def put_route(rec, name, **fields):
    if _same_as_stored(rec, "route", name, fields):
        return
    rec.record("route", name, **fields)


# --------------------------------------------------------------------------
# FRED v2 helpers
# --------------------------------------------------------------------------


def _parse_json(body: bytes):
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _step_back(cursor_date: str, step) -> str:
    day = dt.date.fromisoformat(cursor_date)
    if step == "month":
        year, month = (day.year, day.month - 1) if day.month > 1 else (day.year - 1, 12)
        return day.replace(year=year, month=month).isoformat()
    return (day - dt.timedelta(days=step)).isoformat()


def _series_entry(payload, series):
    if isinstance(payload, dict):
        for item in payload.get("series", []):
            if item.get("series_id") == series:
                return item
    return None


class Window:
    """One recorded v2 window: ``pages`` is a list of (fetch, series entry or None)."""

    def __init__(self, series, cursor_used):
        self.series = series
        self.cursor_used = cursor_used
        self.pages = []

    @property
    def first(self):
        return self.pages[0]

    @property
    def entry(self):
        return self.pages[0][1]


def v2_window(
    rec, name, release_id, series, cursor_date, limit, *, step=7, parity=False, follow=0, until_value=False, follow_limit=None
):
    """Fetch one v2 window starting at ``series,cursor_date``.

    On HTTP 400 (invalid cursor) steps the cursor date back and tries again, at
    most 3 cursor dates in all (``step`` is a number of days, or "month"). The first
    try is recorded under ``name``, later ones under ``name_try2`` and ``name_try3``.
    When the window ends inside the series (``next_cursor`` still names it) and
    ``follow`` allows, further pages are fetched as ``name_more2`` and so on, so the
    "latest" fact really is the latest observation. The response can run into the
    next series, so ``series`` elements are filtered by ``series_id``.
    """
    cursor = cursor_date
    window = Window(series, cursor_date)
    result = None
    for attempt in range(1, 4):
        suffix = "" if attempt == 1 else f"_try{attempt}"
        window.cursor_used = cursor
        result = get(
            rec,
            f"{name}{suffix}",
            V2_URL,
            "json",
            params={
                "release_id": release_id,
                "format": "json",
                "limit": limit,
                "next_cursor": f"{series},{cursor}",
            },
            parity=parity,
        )
        if result.status != 400:
            break
        cursor = _step_back(cursor, step)
    payload = _parse_json(result.body) if result.status == 200 else None
    window.pages.append((result, _series_entry(payload, series)))
    page = 1
    while (
        follow > 0
        and isinstance(payload, dict)
        and payload.get("has_more")
        and str(payload.get("next_cursor", "")).startswith(f"{series},")
        and page <= follow
        and not (until_value and _good_observations(window.pages[-1][1] or {"observations": [{"value": "x"}]}))
    ):
        page += 1
        result = get(
            rec,
            f"{name}_more{page}",
            V2_URL,
            "json",
            params={
                "release_id": release_id,
                "format": "json",
                "limit": follow_limit or limit,
                "next_cursor": payload["next_cursor"],
            },
        )
        payload = _parse_json(result.body) if result.status == 200 else None
        window.pages.append((result, _series_entry(payload, series)))
    return window


def _good_observations(entry):
    return [o for o in entry["observations"] if o.get("value") not in (".", None, "")]


def quote_direction(units):
    return "usd_per_foreign" if str(units).startswith("U.S. Dollars to One") else "foreign_per_usd"


def v2_facts(rec, series, window, *, which, extra=None):
    """Record the facts for one window: ``<series>_v2_meta`` (recent) and latest/first."""
    low = series.lower()
    extra = dict(extra or {})
    first_result, first_entry = window.first
    if first_entry is None:
        put_fact(
            rec,
            f"{low}_v2_{which}_missing",
            statement=f"No {series} series element in the v2 window; status {first_result.status}",
            fixture=first_result.fixture,
            series=series,
            status=first_result.status,
            cursor_used=f"{series},{window.cursor_used}",
        )
        return False
    payload = _parse_json(first_result.body)
    release_name = (payload.get("release") or {}).get("name") if isinstance(payload, dict) else None
    if which == "latest":
        if series in DEX:
            extra["quote_direction"] = quote_direction(first_entry.get("units"))
        put_fact(
            rec,
            f"{low}_v2_meta",
            statement=f"Series metadata for {series} as printed by the FRED API v2",
            fixture=first_result.fixture,
            series=series,
            title=first_entry.get("title"),
            units=first_entry.get("units"),
            frequency=first_entry.get("frequency"),
            seasonal_adjustment=first_entry.get("seasonal_adjustment"),
            last_updated=first_entry.get("last_updated"),
            copyright_id=first_entry.get("copyright_id"),
            release_name=release_name,
            **extra,
        )
        # the latest observation is on the last page that still holds the series
        pages = [(r, e) for r, e in window.pages if e is not None]
        result, entry = pages[-1]
    else:
        if series in DEX:
            extra["quote_direction"] = quote_direction(first_entry.get("units"))
        # earliest value: the first page that holds a non-missing observation
        result, entry = first_result, first_entry
        for page_result, page_entry in window.pages:
            if page_entry is not None and _good_observations(page_entry):
                result, entry = page_result, page_entry
                break
    good = _good_observations(entry)
    observations = entry["observations"]
    dots = [
        o["date"]
        for _r, e in window.pages
        if e is not None
        for o in e["observations"]
        if o.get("value") == "."
    ]
    if which == "latest":
        dots = [o["date"] for o in observations if o.get("value") == "."]
    dates = [o["date"] for o in observations]
    common = dict(
        fixture=result.fixture,
        series=series,
        window_first_date=dates[0] if dates else None,
        window_last_date=dates[-1] if dates else None,
        window_count=len(dates),
        missing_dates_in_window=dots[:10],
        missing_count=len(dots),
        pages_fetched=len(window.pages),
        cursor_used=f"{series},{window.cursor_used}",
        **extra,
    )
    if good:
        pick = good[-1] if which == "latest" else good[0]
        put_fact(
            rec,
            f"{low}_v2_{which}",
            statement=(
                f"{'Latest' if which == 'latest' else 'Earliest'} non-missing {series} "
                "observation in the recorded v2 window, value as published"
            ),
            value_as_published=pick["value"],
            date=pick["date"],
            **common,
        )
    else:
        put_fact(
            rec,
            f"{low}_v2_{which}",
            statement=f"No non-missing {series} observation in the recorded v2 window",
            **common,
        )
    return True


# --------------------------------------------------------------------------
# Part tracer
# --------------------------------------------------------------------------


def part_tracer() -> int:
    with recorder.Recorder("fred") as rec:
        window = v2_window(rec, "v2_rel20_walcl_recent", 20, "WALCL", "2026-10-21", 6, parity=True)
        result, entry = window.first
        if result.status != 200 or entry is None:
            print(f"SELF-CHECK FAILED: status {result.status}, WALCL entry {entry is not None}")
            return 1
        v2_facts(rec, "WALCL", window, which="latest")
    return tracer_self_check()


def tracer_self_check() -> int:
    evidence = recorder.load_evidence("fred")
    for kind, name in (
        ("call", "v2_rel20_walcl_recent"),
        ("parity", "v2_rel20_walcl_recent"),
        ("fact", "walcl_v2_meta"),
        ("fact", "walcl_v2_latest"),
    ):
        if ("fred", kind, name) not in evidence:
            print(f"SELF-CHECK FAILED: no {kind} record named {name}")
            return 1
    parity = evidence[("fred", "parity", "v2_rel20_walcl_recent")]
    latest = evidence[("fred", "fact", "walcl_v2_latest")]
    print(
        "parity httpx vs httpx2: "
        f"status={parity['status']} match_body={parity['match_body']} "
        f"match_headers={parity['match_headers']} differences={parity['differences']}"
    )
    print(f"WALCL latest {latest.get('date')} = {latest.get('value_as_published')}")
    print("SELF-CHECK OK")
    return 0


# --------------------------------------------------------------------------


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=("tracer", "v2", "alfred", "all"), default="all")
    args = parser.parse_args(argv)
    status = 0
    try:
        if args.part in ("tracer", "all"):
            status = part_tracer() or status
        if args.part in ("v2", "all"):
            status = part_v2() or status
        if args.part in ("alfred", "all"):
            status = part_alfred() or status
    except recorder.HostDenied as exc:
        print(f"STOP: {exc}. Host policy denial; report to the orchestrator, do not route around it.")
        return 3
    return status


# --------------------------------------------------------------------------
# Part v2
# --------------------------------------------------------------------------

# (series, release id, recent cursor date, recent limit, step on a 400, earliest cursor date)
V2_SERIES = (
    ("WALCL", 20, "2026-10-21", 6, 7, "2002-12-18"),
    ("WDTGAL", 20, "2026-10-21", 6, 7, "2002-12-18"),
    ("WTREGEN", 20, "2026-10-21", 6, 7, "1986-01-08"),
    ("RRPONTSYD", 379, "2026-11-09", 8, 7, "2003-02-07"),
    ("M2NS", 21, "2026-06-01", 6, "month", "1959-01-01"),
    ("DEXUSEU", 17, "2026-11-02", 8, 1, "1999-01-04"),
    ("DEXJPUS", 17, "2026-11-02", 8, 1, "1971-01-04"),
    ("DEXCHUS", 17, "2026-11-02", 8, 1, "1981-01-02"),
    ("DEXUSUK", 17, "2026-11-02", 8, 1, "1971-01-04"),
    ("DEXCAUS", 17, "2026-11-02", 8, 1, "1971-01-04"),
    ("DEXSDUS", 17, "2026-11-02", 8, 1, "1971-01-04"),
    ("DEXSZUS", 17, "2026-11-02", 8, 1, "1971-01-04"),
    ("ECBASSETSW", 271, "2026-10-16", 6, 7, "1999-01-01"),
    ("JPNASSETS", 266, "2026-07-01", 6, "month", "1998-04-01"),
)


def step_v2_windows(rec) -> None:
    """Recent and earliest windows for all 14 series (D-04 route 1, D-13)."""
    for series, release_id, recent_cursor, limit, step, first_cursor in V2_SERIES:
        low = series.lower()
        if series == "WALCL":
            name = "v2_rel20_walcl_recent"  # recorded by the tracer
        else:
            name = f"v2_rel{release_id}_{low}_recent"
        recent = v2_window(rec, name, release_id, series, recent_cursor, limit, step=step, follow=2)
        v2_facts(rec, series, recent, which="latest")
        first = v2_window(
            rec,
            f"v2_rel{release_id}_{low}_first",
            release_id,
            series,
            first_cursor,
            3,
            step=1,
            follow=3,
            until_value=True,
            follow_limit=300,
        )
        v2_facts(rec, series, first, which="first")


def _sha(path):
    import hashlib

    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def step_v2_behaviour(rec) -> None:
    """Behaviour and failure shapes of v2 (D-05, D-13)."""
    base = {"release_id": 20, "format": "json", "limit": 1}
    page = get(rec, "v2_rel20_first_page", V2_URL, "json", params=base, parity=True)
    ignored = get(
        rec,
        "v2_ignored_params",
        V2_URL,
        "json",
        params={
            **base,
            "realtime_start": "2020-01-01",
            "realtime_end": "2020-01-01",
            "series_id": "WALCL",
            "observation_start": "2026-10-01",
        },
    )
    identical = page.sha256 == ignored.sha256
    put_fact(
        rec,
        "v2_ignores_vintage_params",
        statement=(
            "FRED API v2 with realtime_start, realtime_end, series_id and observation_start "
            + ("returned a body identical to the request without them (parameters ignored)"
               if identical
               else "returned a body different from the request without them")
        ),
        fixture=ignored.fixture,
        compared_fixture=page.fixture,
        sha256_without_params=page.sha256,
        sha256_with_params=ignored.sha256,
        identical_body=identical,
        status=[page.status, ignored.status],
    )
    bad = get(
        rec,
        "v2_bad_cursor",
        V2_URL,
        "json",
        params={**base, "next_cursor": "WALCL,2026-10-01"},
    )
    put_fact(
        rec,
        "v2_bad_cursor_shape",
        statement="FRED API v2 answer to a next_cursor that is not an observation date",
        fixture=bad.fixture,
        status=bad.status,
        body_as_published=bad.body.decode("utf-8", "replace")[:200],
    )


def step_v1_failure(rec) -> None:
    """FRED v1 without a key: failure shape (D-04 route 3)."""
    res = get(
        rec,
        "v1_observations_no_key",
        V1_URL,
        "json",
        params={"series_id": "WALCL", "file_type": "json", "limit": 1},
        parity=True,
    )
    put_fact(
        rec,
        "v1_no_key_failure_shape",
        statement=(
            "FRED v1 series/observations without an api_key parameter, with the proxy-injected "
            "header only"
        ),
        fixture=res.fixture,
        status=res.status,
        body_as_published=res.body.decode("utf-8", "replace")[:300],
    )


def _csv_rows(body: bytes):
    lines = body.decode("utf-8-sig").splitlines()
    header = lines[0].split(",") if lines else []
    rows = [line.split(",") for line in lines[1:] if line.strip()]
    return header, rows


def step_fredgraph(rec) -> None:
    """Key-free CSV on the FRED host (D-04 route 2)."""
    cur = get(
        rec,
        "fredgraph_walcl_current",
        FREDGRAPH_URL,
        "csv",
        params={"id": "WALCL", "cosd": "2026-10-01"},
        parity=True,
    )
    header, rows = _csv_rows(cur.body)
    put_fact(
        rec,
        "fredgraph_walcl_current_shape",
        statement="fredgraph.csv current view of WALCL: header and last row as published",
        fixture=cur.fixture,
        value_as_published=rows[-1][1] if rows else None,
        date=rows[-1][0] if rows else None,
        header=header,
        status=cur.status,
        content_type=cur.headers.get("content-type"),
        content_disposition=cur.headers.get("content-disposition"),
        cache_control=cur.headers.get("cache-control"),
    )
    ign = get(
        rec,
        "fredgraph_walcl_vintage_ignored",
        FREDGRAPH_URL,
        "csv",
        params={"id": "WALCL", "cosd": "2019-12-01", "coed": "2020-01-31", "vintage_date": "2020-01-09"},
    )
    header, rows = _csv_rows(ign.body)
    after = [r[0] for r in rows if r[0] > "2020-01-09"]
    put_fact(
        rec,
        "fredgraph_vintage_date_ignored",
        statement=(
            "fredgraph.csv with vintage_date=2020-01-09: rows dated after the vintage date are "
            + ("present, so the current view was returned (vintage_date ignored)" if after
               else "absent, so the vintage was honoured")
        ),
        fixture=ign.fixture,
        value_as_published=rows[-1][1] if rows else None,
        date=rows[-1][0] if rows else None,
        header=header,
        rows_after_vintage_date=len(after),
        vintage_ignored=bool(after),
        status=ign.status,
    )
    unk = get(rec, "fredgraph_unknown_series", FREDGRAPH_URL, "html", params={"id": "NOTASERIES123"})
    put_fact(
        rec,
        "fredgraph_unknown_series_shape",
        statement="fredgraph.csv for a series id that does not exist",
        fixture=unk.fixture,
        status=unk.status,
        content_type=unk.headers.get("content-type"),
        bytes=len(unk.body),
    )
    cn = get(
        rec,
        "fredgraph_cn_m2_oecd",
        FREDGRAPH_URL,
        "csv",
        params={"id": "MABMM201CNM189N", "cosd": "2011-01-01"},
    )
    if cn.status == 200:
        header, rows = _csv_rows(cn.body)
        good = [r for r in rows if len(r) > 1 and r[1] not in (".", "")]
        last = good[-1] if good else None
        put_fact(
            rec,
            "cn_m2_oecd_last_observation",
            statement="Last non-missing observation of the FRED OECD mirror of China M2 (MABMM201CNM189N)",
            fixture=cn.fixture,
            value_as_published=last[1] if last else None,
            date=last[0] if last else None,
            header=header,
            status=cn.status,
        )
    else:
        put_fact(
            rec,
            "cn_m2_oecd_last_observation",
            statement=f"FRED OECD mirror of China M2 answered HTTP {cn.status}",
            fixture=cn.fixture,
            status=cn.status,
        )


SERIES_PAGES = ("WALCL", "WDTGAL", "WTREGEN", "RRPONTSYD", "M2NS", "DEXUSEU", "ECBASSETSW", "JPNASSETS")


def step_series_pages_fetch(rec) -> None:
    for series in SERIES_PAGES:
        get(rec, f"series_page_{series.lower()}", SERIES_PAGE_URL.format(series=series), "html")


class _TextTokens(HTMLParser):
    """Visible text nodes of an HTML page, whitespace-collapsed (scripts and styles skipped)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._skip = 0
        self.tokens = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)

    def handle_data(self, data):
        if not self._skip:
            text = re.sub(r"\s+", " ", data.replace("\xa0", " ")).strip()
            if text:
                self.tokens.append(text)


def text_tokens(body: bytes):
    parser = _TextTokens()
    parser.feed(body.decode("utf-8", "replace"))
    return parser.tokens


def _after(tokens, label, count=1, start=0):
    if label not in tokens[start:]:
        return None
    i = tokens.index(label, start)
    return tokens[i + 1 : i + 1 + count]


def _clean_join(parts):
    return re.sub(r"\s+,", ",", " ".join(parts)).strip()


_OBS_LABEL = re.compile(r"^(\d{4}-\d{2}-\d{2}|[A-Z][a-z]{2} \d{4}):$")


def parse_series_page(body: bytes) -> dict:
    """Labelled lines of a FRED series page, as printed (D-19 input). Parses by label only."""
    t = text_tokens(body)
    out = {"title": t[0] if t else None}
    updated = _after(t, "Updated:", 2)
    out["updated"] = _clean_join(updated) if updated else None
    nxt = _after(t, "Next Release Date:")
    out["next_release_date"] = nxt[0] if nxt else None
    latest = next(
        ((tok, t[i + 1]) for i, tok in enumerate(t[:-1]) if _OBS_LABEL.match(tok)),
        None,
    )
    out["latest_observation"] = {"label": latest[0][:-1], "value": latest[1]} if latest else None
    if "Units:" in t and "Frequency:" in t:
        u, f = t.index("Units:"), t.index("Frequency:")
        out["units_first_fragment"] = t[u + 1]
        out["units_line"] = _clean_join(t[u + 1 : f])
        stop = next((i for i in range(f + 1, len(t)) if t[i] in ("Fullscreen", "Notes:", "Source:")), f + 4)
        out["frequency_line"] = _clean_join(t[f + 1 : stop])
    src = _after(t, "Source:")
    out["source"] = src[0] if src else None
    rel = _after(t, "Release:")
    out["release_name"] = rel[0] if rel else None
    out["copyright_notice"] = next((x for x in t if "are copyrighted" in x), None)
    out["copyright_label"] = next(
        (x for x in t if x.lower().startswith(("copyrighted:", "public domain:"))), None
    )
    cit = _after(t, "Suggested Citation:")
    out["suggested_citation"] = cit[0] if cit else None
    return out


def step_series_page_facts(rec) -> None:
    for series in SERIES_PAGES:
        result = get(rec, f"series_page_{series.lower()}", SERIES_PAGE_URL.format(series=series), "html")
        parsed = parse_series_page(result.body)
        put_fact(
            rec,
            f"{series.lower()}_series_page",
            statement=(
                f"Labelled lines of the FRED series page for {series} as printed: units, frequency, "
                "updated, next release date, release and copyright notes"
            ),
            fixture=result.fixture,
            value_as_published=parsed.get("units_first_fragment"),
            series=series,
            **{k: v for k, v in parsed.items() if k != "units_first_fragment"},
        )


def step_docs_fetch(rec) -> None:
    get(
        rec,
        "v2_docs_release_observations",
        "https://fred.stlouisfed.org/docs/api/fred/v2/release_observations.html",
        "html",
    )
    # The v2 page links to the FRED API root index; that index links to the v2 index.
    root = get(rec, "fred_docs_root_index", "https://fred.stlouisfed.org/docs/api/fred/", "html")
    match = re.search(r'href="([^"]*v2/index\.html)"', root.body.decode("utf-8", "replace"))
    if match is None:
        put_fact(
            rec,
            "v2_docs_index_link",
            statement="The FRED API root index page has no link to a version 2 index",
            fixture=root.fixture,
        )
        return
    href = match.group(1)
    url = href if href.startswith("http") else "https://fred.stlouisfed.org/docs/api/fred/" + href.lstrip("./")
    index = get(rec, "v2_docs_index", url, "html")
    endpoints = sorted(
        {m for tok in text_tokens(index.body) for m in re.findall(r"fred/v2/[a-z_/]+[a-z]", tok)}
    )
    put_fact(
        rec,
        "v2_docs_endpoints_listed",
        statement="Endpoints the FRED API version 2 index page names (text of the page, as published)",
        fixture=index.fixture,
        endpoints=endpoints,
        endpoint_count=len(endpoints),
    )


def step_routes(rec) -> None:
    """Route records for the three FRED-host routes (D-04, D-05, D-06)."""
    facts = recorder.load_evidence(rec.family)
    ignores = facts[(rec.family, "fact", "v2_ignores_vintage_params")]["identical_body"]
    graph_ignores = facts[(rec.family, "fact", "fredgraph_vintage_date_ignored")]["vintage_ignored"]
    v1 = facts[(rec.family, "fact", "v1_no_key_failure_shape")]
    put_route(
        rec,
        "route_fred_v2_header",
        route_id="fred_v2_header",
        serves_current=True,
        serves_vintages=not ignores,
        evidence_fixtures=[
            "tests/fixtures/fred/v2_rel20_walcl_recent.json",
            "tests/fixtures/fred/v2_rel20_first_page.json",
            "tests/fixtures/fred/v2_ignored_params.json",
            "tests/fixtures/fred/v2_bad_cursor.json",
        ],
        limits=(
            "Key is a request header (added by the egress proxy here). One endpoint only "
            "(release/observations); all series of a release in bulk, ordered by series_id then date; "
            "cursor pagination by 'SERIES,date'; a cursor that is not an observation date answers 400; "
            "a page can run into the next series; no realtime, vintage, series or observation-range "
            "parameters (they are ignored: the body is identical with or without them)."
        ),
        verdict=(
            "Use for current values per release in bulk. Cannot produce a vintage backfill."
            if ignores
            else "Vintage parameters changed the body: re-examine before choosing."
        ),
    )
    put_route(
        rec,
        "route_fredgraph_csv",
        route_id="fredgraph_csv",
        serves_current=True,
        serves_vintages=not graph_ignores,
        evidence_fixtures=[
            "tests/fixtures/fred/fredgraph_walcl_current.csv",
            "tests/fixtures/fred/fredgraph_walcl_vintage_ignored.csv",
            "tests/fixtures/fred/fredgraph_unknown_series.html",
        ],
        limits=(
            "Key-free, one series per id list, current view only: vintage_date is ignored on "
            "fred.stlouisfed.org (rows after the vintage date are present). An unknown series id "
            "answers 404 with an HTML page, not CSV. Cache-Control public, max-age=600."
        ),
        verdict=(
            "Use as a key-free current-values fallback. Not a vintage route."
            if graph_ignores
            else "vintage_date was honoured: re-examine before choosing."
        ),
    )
    put_route(
        rec,
        "route_fred_v1_url_key",
        route_id="fred_v1_url_key",
        serves_current=True,
        serves_vintages=True,
        serves_vintages_basis="documented (realtime_start, realtime_end, vintage_dates, output_type); not exercised here",
        works_in_container=False,
        container_status=v1["status"],
        container_failure=v1["body_as_published"],
        evidence_fixtures=["tests/fixtures/fred/v1_observations_no_key.json"],
        limits=(
            "In this container the proxy supplies the key as a header only; v1 requires the key as the "
            "api_key URL parameter and answers 400 without it, so v1 cannot be exercised here. "
            "Deployed service: documented parameters realtime_start, realtime_end, vintage_dates and "
            "output_type (2 = by vintage date, all observations); documented limit of 100000 rows per "
            "call. The key must come from the environment or a mounted file (R-O3). It travels in the "
            "URL, so it must be redacted from logs, error messages, fixtures and stored fetch records "
            "(D-06). Documented throttle: 120 requests per minute, then 429."
        ),
        verdict=(
            "Route for the deployed service's point-in-time backfill (key from env or mounted file, "
            "URL-key redaction). Not callable from this container; the vintage claim rests on "
            "FRED's documentation until the owner runs it with a key."
        ),
    )


def part_v2() -> int:
    with recorder.Recorder("fred") as rec:
        step_v2_windows(rec)
        step_v2_behaviour(rec)
        step_docs_fetch(rec)
        step_v1_failure(rec)
        step_fredgraph(rec)
        step_series_pages_fetch(rec)
        step_series_page_facts(rec)
        step_routes(rec)
    return 0


def part_alfred() -> int:  # filled in by the next task
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
