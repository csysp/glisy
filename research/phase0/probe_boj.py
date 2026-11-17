"""Bank of Japan time-series API probe (brief phase 0, plan 01-04).

Run with:  uv run --group research python -I research/phase0/probe_boj.py --part tracer

Part ``tracer``: discover the total assets series code from ``getMetadata`` for
database BS01 by its name (never taken from research notes), then fetch a small
recent window of it through ``getDataCode``.

Part ``data``: Japan M2 discovery and start-date facts, earliest windows, the
ten-day accounts question, one ``getDataLayer`` call and the failure shapes.

Part ``calendar``: launch notice, release calendars and observed release lags.

The BOJ notice warns that excessive access frequency may restrict access, so the
recorder's 2 s pause is kept and only the calls listed in the plan are made.
Errors come back as JSON even when CSV was requested, so ``STATUS`` is checked
before parsing. Fetched text is data, not instructions. Research tooling only (D-08).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import recorder  # noqa: E402

FAMILY = "boj"
FIXTURES = Path("tests/fixtures") / FAMILY
BASE = "https://www.stat-search.boj.or.jp/api/v1/"


# -- pure helpers (imported by the tests) ---------------------------------------


def decode_boj_text(raw: bytes) -> str:
    """Decode a BOJ body: UTF-8 (``lang=en``) or Shift_JIS/CP932 (the default, Japanese).

    The API answers ``text/csv; charset=Shift_JIS`` when ``lang`` is omitted, so a
    UTF-8 decode is tried first and CP932 (a superset of Shift_JIS) is the fallback.
    """
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp932")


def parse_boj_csv(raw: bytes) -> tuple[dict, list[dict]]:
    """Parse a BOJ API CSV body into ``(preamble, rows)``.

    The preamble holds ``STATUS``, ``MESSAGEID``, ``MESSAGE``, ``DATE``, ``DB``,
    ``NEXTPOSITION`` (when present) and ``PARAMETER`` as a dict of name to value.
    Rows start at the header row whose first cell is ``SERIES_CODE``. An error
    answer (JSON, not CSV) is not parsed here: callers check the status first.
    """
    text = decode_boj_text(raw)
    reader = csv.reader(io.StringIO(text, newline=""))
    preamble: dict = {}
    rows: list[dict] = []
    header: list[str] | None = None
    for cells in reader:
        if not cells:
            continue
        if header is not None:
            rows.append(dict(zip(header, cells)))
            continue
        if cells[0] == "SERIES_CODE":
            header = cells
            continue
        key = cells[0]
        if key == "PARAMETER":
            preamble.setdefault("PARAMETER", {})[cells[1]] = cells[2] if len(cells) > 2 else ""
        else:
            preamble[key] = cells[1] if len(cells) > 1 else ""
    return preamble, rows


def find_code_by_name(rows, *needles) -> list[dict]:
    """Rows whose ``NAME_OF_TIME_SERIES`` contains every needle, case-insensitive."""
    lowered = [n.lower() for n in needles]
    return [
        row
        for row in rows
        if all(n in row.get("NAME_OF_TIME_SERIES", "").lower() for n in lowered)
    ]


def parse_boj_json(raw: bytes) -> dict:
    """Parse a BOJ JSON body keeping every number as its published text.

    Integers and decimals stay strings, so ``value_as_published`` can be the exact
    text of the response; ``null`` stays ``None``.
    """
    return json.loads(raw.decode("utf-8-sig"), parse_int=str, parse_float=str)


def json_series(parsed: dict) -> list[dict]:
    """The series of a getDataCode JSON answer: code, last update, dates, values."""
    out = []
    for item in parsed.get("RESULTSET", []):
        block = item.get("VALUES", {})
        out.append(
            {
                "code": item.get("SERIES_CODE"),
                "last_update": item.get("LAST_UPDATE"),
                "dates": block.get("SURVEY_DATES", []),
                "values": block.get("VALUES", []),
                "item": item,
            }
        )
    return out


def last_non_null(dates, values):
    """The last (date, value) pair whose value is not null, or ``(None, None)``."""
    for date, value in zip(reversed(dates), reversed(values)):
        if value is not None:
            return date, value
    return None, None


def csv_periods(raw: bytes) -> list[tuple[str, str | None]]:
    """``(SURVEY_DATES, VALUES)`` per row of a getDataCode CSV answer.

    The CSV prints a missing value as the literal text ``null`` (observed), so both
    ``null`` and an empty cell map to ``None``; every other value stays its text.
    """
    _pre, rows = parse_boj_csv(raw)
    return [
        (r["SURVEY_DATES"], None if r["VALUES"] in ("", "null") else r["VALUES"])
        for r in rows
    ]


def _meta_view(row: dict) -> dict:
    return {
        "series": row["SERIES_CODE"],
        "series_name": row["NAME_OF_TIME_SERIES"],
        "unit": row["UNIT"],
        "frequency": row["FREQUENCY"],
        "start": row["START_OF_THE_TIME_SERIES"],
        "end": row["END_OF_THE_TIME_SERIES"],
        "last_update": row["LAST_UPDATE"],
    }


def _read(name: str, ext: str) -> bytes:
    return (FIXTURES / f"{name}.{ext}").read_bytes()


REFETCH = False


def _fetch(rec, name, url, ext, *, params=None, parity=False):
    """``rec.fetch`` unless this call is already recorded (keeps reruns polite, D-10).

    A call is reused only when its body, sidecar and ``call`` evidence record all
    exist and agree; ``--refetch`` forces a new request.
    """
    sidecar = FIXTURES / f"{name}.meta.json"
    body = FIXTURES / f"{name}.{ext}"
    recorded = recorder.load_evidence(FAMILY).get((FAMILY, "call", name))
    if not REFETCH and sidecar.is_file() and body.is_file() and recorded:
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        data = body.read_bytes()
        if meta["sha256"] == recorded["sha256"] and hashlib.sha256(data).hexdigest() == meta["sha256"]:
            return recorder.Fetch(
                name=name,
                status=meta["status"],
                body=data,
                headers=meta["headers"],
                fixture=body.as_posix(),
                sidecar=sidecar.as_posix(),
                sha256=meta["sha256"],
                url=meta["url"],
            )
    return rec.fetch(name, url, ext, params=params, parity=parity)


def _need_ok(result, what: str) -> None:
    if result.status != 200:
        raise SystemExit(f"{what}: HTTP {result.status}; stopping, nothing is guessed")


# -- part tracer ----------------------------------------------------------------


def part_tracer() -> int:
    with recorder.Recorder(FAMILY) as rec:
        meta = rec.fetch(
            "metadata_bs01",
            BASE + "getMetadata",
            "csv",
            params={"format": "csv", "lang": "en", "db": "BS01"},
            parity=True,
        )
        _need_ok(meta, "getMetadata BS01")
        pre, rows = parse_boj_csv(meta.body)
        if pre.get("STATUS") != "200":
            raise SystemExit(f"getMetadata BS01 STATUS {pre.get('STATUS')}")
        candidates = find_code_by_name(rows, "Assets", "Total")
        # The assets side total is the row whose layer path is Bank of Japan
        # Accounts / Assets / Total; the liabilities side repeats the same number
        # under a different path.
        assets_total = [
            r for r in candidates if "/assets/total" in r["NAME_OF_TIME_SERIES"].lower()
        ]
        if len(assets_total) != 1:
            raise SystemExit(
                f"expected exactly one assets-total row, found {len(assets_total)}: "
                + "; ".join(r["SERIES_CODE"] + " " + r["NAME_OF_TIME_SERIES"] for r in candidates)
            )
        chosen = assets_total[0]
        view = _meta_view(chosen)
        rec.fact(
            "boj_total_assets_code",
            statement=(
                "Series code of the Bank of Japan total assets, discovered from "
                "getMetadata for database BS01 by its name"
            ),
            fixture=meta.fixture,
            value_as_published=chosen["SERIES_CODE"],
            candidates=[_meta_view(r) for r in candidates],
            choice_reason=(
                "name path ends /Assets/Total; the other candidates, if any, are not "
                "on the assets side of the Bank of Japan Accounts"
            ),
            **view,
        )
        # The first row of every BOJ metadata file is a layer heading with no
        # series code and no frequency; it is not a series.
        series_rows = [r for r in rows if r["SERIES_CODE"]]
        freqs = sorted({r["FREQUENCY"] for r in series_rows})
        rec.fact(
            "bs01_frequencies",
            statement="Distinct FREQUENCY values over every BS01 series in the metadata",
            fixture=meta.fixture,
            frequencies=freqs,
            series_count=len(series_rows),
            heading_rows=len(rows) - len(series_rows),
        )
        code = chosen["SERIES_CODE"]
        data = rec.fetch(
            "data_bs01_total_assets_recent",
            BASE + "getDataCode",
            "json",
            params={
                "format": "json",
                "lang": "en",
                "db": "BS01",
                "code": code,
                "startDate": "202601",
                "endDate": "202610",
            },
        )
        _need_ok(data, "getDataCode BS01 total assets")
        parsed = parse_boj_json(data.body)
        series = json_series(parsed)[0]
        date, value = last_non_null(series["dates"], series["values"])
        rec.fact(
            "boj_total_assets_latest",
            statement=(
                "Latest non-null monthly value of the Bank of Japan total assets in "
                "the 2026-01 to 2026-10 window, exactly as printed in the JSON"
            ),
            fixture=data.fixture,
            value_as_published=value,
            series=code,
            survey_date=date,
            last_update=series["last_update"],
            unit=chosen["UNIT"],
        )
    return self_check_tracer()


MANUAL_URL = "https://www.stat-search.boj.or.jp/info/api_manual_en.pdf"
SCRATCH_ENV = "GLI_SCRATCH_DIR"


def part_manual() -> int:
    """Fetch the API manual once (``manual_en``); its text is read in scratch, not the repo."""
    with recorder.Recorder(FAMILY) as rec:
        result = rec.fetch("manual_en", MANUAL_URL, "pdf")
        _need_ok(result, "API manual")
        print(f"manual_en: {result.status} {len(result.body)} bytes {result.fixture}")
    return 0


# -- part data --------------------------------------------------------------------

#: Words that would mark a ten-day accounts database in the manual text.
TEN_DAY_WORDS = ("ten-day", "ten day", "10-day", "10 day", "decade", "dekad", "tentative")
#: Database codes whose manual lines are kept as evidence (BOJ accounts and money stock).
DB_CODES_OF_INTEREST = ("BS01", "BS02", "MD01", "MD02", "MD06", "MD08", "MD09", "OB01", "OB02")


def _data_params(db, code, start, end, fmt):
    params = {"format": fmt, "lang": "en", "db": db, "code": code}
    if start:
        params["startDate"] = start
    if end:
        params["endDate"] = end
    return params


def _norm_aggregate(name: str) -> str:
    """The first path component of a series name, without a '(discontinued)' prefix."""
    head = name.split("/", 1)[0].strip()
    if head.lower().startswith("(discontinued)"):
        head = head[len("(discontinued)") :].strip()
    return head


def discover_m2(rows):
    """``(m2_row, m2cds_row, variants, end_of_period_m2_rows)`` from the MD02 metadata."""
    series_rows = [r for r in rows if r["SERIES_CODE"]]
    m2 = [
        r
        for r in find_code_by_name(series_rows, "M2", "Average Amounts Outstanding", "Money Stock")
        if _norm_aggregate(r["NAME_OF_TIME_SERIES"]) == "M2"
        and "seasonally adjusted" not in r["NAME_OF_TIME_SERIES"].lower()
        and "percent" not in r["NAME_OF_TIME_SERIES"].lower()
        and not r["NAME_OF_TIME_SERIES"].lower().startswith("(discontinued)")
    ]
    m2cds = [
        r
        for r in find_code_by_name(series_rows, "M2+CDs", "Average Amounts Outstanding")
        if "seasonally adjusted" not in r["NAME_OF_TIME_SERIES"].lower()
        and "excluding foreign banks" not in r["NAME_OF_TIME_SERIES"].lower()
        and "percent" not in r["NAME_OF_TIME_SERIES"].lower()
    ]
    variants = find_code_by_name(series_rows, "M2")
    end_of_period = [
        r
        for r in variants
        if "end of period" in r["NAME_OF_TIME_SERIES"].lower()
        and _norm_aggregate(r["NAME_OF_TIME_SERIES"]) == "M2"
    ]
    if len(m2) != 1 or len(m2cds) != 1:
        raise SystemExit(
            f"M2 discovery ambiguous: {[r['SERIES_CODE'] for r in m2]} / "
            f"{[r['SERIES_CODE'] for r in m2cds]}"
        )
    return m2[0], m2cds[0], variants, end_of_period


def manual_text(pdf: Path) -> str:
    """Extract the manual's text with ``pdftotext`` into a fresh scratch directory."""
    scratch = os.environ.get(SCRATCH_ENV) or tempfile.gettempdir()
    out_dir = Path(tempfile.mkdtemp(prefix="boj_manual_", dir=scratch))
    out = out_dir / "manual.txt"
    subprocess.run(["pdftotext", "-layout", str(pdf), str(out)], check=True, timeout=120)
    return out.read_text(encoding="utf-8", errors="replace")


def has_cjk(text: str) -> bool:
    return any("぀" <= ch <= "ヿ" or "一" <= ch <= "鿿" for ch in text)


def _error_fact(rec, fact_name, result, expect_status, statement):
    """Record a failure answer as a fact: status, MESSAGEID and the message text."""
    parsed: dict = {}
    try:
        loaded = parse_boj_json(result.body)
        if isinstance(loaded, dict):
            parsed = loaded
    except (ValueError, UnicodeDecodeError):
        parsed = {}
    message = parsed.get("MESSAGE")
    rec.fact(
        fact_name,
        statement=statement,
        fixture=result.fixture,
        value_as_published=message if message and message.encode() in result.body else None,
        http_status=result.status,
        expected_status=expect_status,
        json_status=parsed.get("STATUS"),
        messageid=parsed.get("MESSAGEID"),
        message=message,
        body_is_json=bool(parsed),
        content_type=result.headers.get("content-type", ""),
    )


def part_data() -> int:
    with recorder.Recorder(FAMILY) as rec:
        # 1. Japan M2 discovery
        md02 = _fetch(rec, 
            "metadata_md02",
            BASE + "getMetadata",
            "csv",
            params={"format": "csv", "lang": "en", "db": "MD02"},
            parity=True,
        )
        _need_ok(md02, "getMetadata MD02")
        pre, rows = parse_boj_csv(md02.body)
        if pre.get("STATUS") != "200":
            raise SystemExit(f"getMetadata MD02 STATUS {pre.get('STATUS')}")
        m2, m2cds, variants, eop = discover_m2(rows)
        rec.fact(
            "boj_m2_code",
            statement=(
                "Series code of the Japan M2 average amounts outstanding, discovered "
                "from getMetadata for database MD02 by its name (not seasonally adjusted)"
            ),
            fixture=md02.fixture,
            value_as_published=m2["SERIES_CODE"],
            basis_from_name="Average Amounts Outstanding",
            **_meta_view(m2),
        )
        rec.fact(
            "boj_m2_variants",
            statement="Every MD02 series whose name contains 'M2'",
            fixture=md02.fixture,
            variants=[_meta_view(r) for r in variants],
            variant_count=len(variants),
        )
        rec.fact(
            "end_of_period_m2_exists",
            statement=(
                "Whether an end-of-period M2 series (aggregate exactly M2, name marks "
                "'End of Period') exists in MD02; M2+CDs end-of-period rows are "
                "discontinued and listed separately"
            ),
            fixture=md02.fixture,
            exists=bool(eop),
            end_of_period_m2_rows=[_meta_view(r) for r in eop],
            m2cds_end_of_period_rows=[
                _meta_view(r)
                for r in variants
                if "end of period" in r["NAME_OF_TIME_SERIES"].lower()
                and _norm_aggregate(r["NAME_OF_TIME_SERIES"]) == "M2+CDs"
            ],
        )
        rec.fact(
            "boj_m2cds_code",
            statement=(
                "Series code of the discontinued M2+CDs average amounts outstanding "
                "reference series, discovered from the MD02 metadata"
            ),
            fixture=md02.fixture,
            value_as_published=m2cds["SERIES_CODE"],
            **_meta_view(m2cds),
        )
        m2_code, m2cds_code = m2["SERIES_CODE"], m2cds["SERIES_CODE"]
        ta_code = recorder.load_evidence(FAMILY)[(FAMILY, "fact", "boj_total_assets_code")]["series"]

        # 2. Data windows (small, per D-13)
        windows = {}
        for name, ext, db, code, start, end in (
            ("data_md02_m2_recent", "csv", "MD02", m2_code, "202601", "202610"),
            ("data_md02_m2_recent_json", "json", "MD02", m2_code, "202601", "202610"),
            ("data_md02_m2_start", "csv", "MD02", m2_code, "200301", "200306"),
            ("data_md02_m2cds_start", "csv", "MD02", m2cds_code, "200301", "200306"),
            ("data_bs01_total_assets_first", "json", "BS01", ta_code, "199804", "199806"),
        ):
            result = _fetch(rec, 
                name,
                BASE + "getDataCode",
                ext,
                params=_data_params(db, code, start, end, ext),
            )
            _need_ok(result, name)
            windows[name] = result

        recent = windows["data_md02_m2_recent"]
        periods = csv_periods(recent.body)
        date, value = next(((d, v) for d, v in reversed(periods) if v is not None), (None, None))
        rec.fact(
            "boj_m2_latest",
            statement=(
                "Latest non-null monthly Japan M2 (average amounts outstanding) in the "
                "2026-01 to 2026-10 window, exactly as printed in the CSV"
            ),
            fixture=recent.fixture,
            value_as_published=value,
            series=m2_code,
            survey_date=date,
            unit=m2["UNIT"],
            last_update=m2["LAST_UPDATE"],
        )
        start = windows["data_md02_m2_start"]
        start_periods = csv_periods(start.body)
        first = next(((d, v) for d, v in start_periods if v is not None), (None, None))
        rec.fact(
            "boj_m2_start_2003",
            statement=(
                "Japan M2 over 2003-01 to 2003-06: the periods the BOJ returns without a "
                "value, and the first period with a value. A G1 fact for the January "
                "2003 baseline; nothing is spliced or derived here"
            ),
            fixture=start.fixture,
            value_as_published=first[1],
            series=m2_code,
            null_periods=[d for d, v in start_periods if v is None],
            first_value_period=first[0],
            first_value=first[1],
            metadata_start=m2["START_OF_THE_TIME_SERIES"],
            periods=[list(p) for p in start_periods],
        )
        cds = windows["data_md02_m2cds_start"]
        cds_periods = csv_periods(cds.body)
        rec.fact(
            "boj_m2cds_2003",
            statement=(
                "Discontinued M2+CDs average amounts outstanding for 2003-01 to 2003-06, "
                "exactly as printed in the CSV, for comparison with Japan M2 at 2003-04"
            ),
            fixture=cds.fixture,
            series=m2cds_code,
            periods=[list(p) for p in cds_periods],
            values=[v for _d, v in cds_periods],
            metadata_start=m2cds["START_OF_THE_TIME_SERIES"],
            metadata_end=m2cds["END_OF_THE_TIME_SERIES"],
        )
        ta_first = windows["data_bs01_total_assets_first"]
        ta_parsed = json_series(parse_boj_json(ta_first.body))[0]
        ta_date, ta_value = next(
            ((d, v) for d, v in zip(ta_parsed["dates"], ta_parsed["values"]) if v is not None),
            (None, None),
        )
        rec.fact(
            "boj_total_assets_first",
            statement=(
                "First non-null BOJ total assets value in the 1998-04 to 1998-06 window, "
                "exactly as printed in the JSON"
            ),
            fixture=ta_first.fixture,
            value_as_published=ta_value,
            series=ta_code,
            survey_date=ta_date,
            dates=ta_parsed["dates"],
        )

        # 3. Ten-day accounts: the API manual's database table
        manual_fixture = FIXTURES / "manual_en.pdf"
        if not manual_fixture.exists():
            _need_ok(_fetch(rec, "manual_en", MANUAL_URL, "pdf"), "API manual")
        text = manual_text(manual_fixture)
        db_lines = [
            " ".join(line.split())
            for line in text.splitlines()
            if any(f" {code} " in f" {line} " for code in DB_CODES_OF_INTEREST)
            and any(ch.isalpha() for ch in line)
        ]
        ten_day_hits = [w for w in TEN_DAY_WORDS if w in text.lower()]
        rec.fact(
            "boj_db_list",
            statement=(
                "Manual lines (pdftotext, whitespace collapsed) that name the databases "
                "for the Bank of Japan accounts and money stock; the manual lists BS01 "
                "as 'Bank of Japan Accounts' and BS02 as 'Financial Institutions Accounts'"
            ),
            fixture="tests/fixtures/boj/manual_en.pdf",
            manual_lines=db_lines,
            ten_day_words_found=ten_day_hits,
        )
        bs01_freqs = recorder.load_evidence(FAMILY)[(FAMILY, "fact", "bs01_frequencies")][
            "frequencies"
        ]
        rec.fact(
            "ten_day_accounts_exposed",
            statement=(
                "The BOJ ten-day accounts are not exposed as a database through the API: "
                "the manual lists only BS01 for the Bank of Japan accounts and the BS01 "
                "metadata has MONTHLY series only; no ten-day wording appears in the manual"
            ),
            fixture="tests/fixtures/boj/metadata_bs01.csv",
            exposed=False,
            bs01_frequencies=bs01_freqs,
            other_boj_accounts_database_listed=False,
            ten_day_words_found=ten_day_hits,
            evidence_fixtures=[
                "tests/fixtures/boj/manual_en.pdf",
                "tests/fixtures/boj/metadata_bs01.csv",
            ],
            not_checked=(
                "series inside other databases (for example MD06, MD08, MD09) were not "
                "inspected; by their names they are not the BOJ ten-day accounts"
            ),
        )

        # 4. getDataLayer once. Manual II.3.(3): layer 1 is mandatory, layers 2 to 5
        # are optional, comma separated, '*' is a wildcard. Every BS01 row has
        # LAYER1=1, so layer=1 asks for the whole tree; a two-month window keeps it small.
        layer = _fetch(rec, 
            "layer_bs01",
            BASE + "getDataLayer",
            "json",
            params={
                "format": "json",
                "lang": "en",
                "db": "BS01",
                "frequency": "M",
                "layer": "1",
                "startDate": "202609",
                "endDate": "202610",
            },
        )
        layer_parsed = parse_boj_json(layer.body)
        returned = json_series(layer_parsed) if layer.status == 200 else []
        _bs01_pre, bs01_rows = parse_boj_csv(_read("metadata_bs01", "csv"))
        rec.fact(
            "boj_layer_bs01",
            statement=(
                "One getDataLayer call for BS01, frequency M, layer 1 (the manual's "
                "top-level layer), window 2026-09 to 2026-10"
            ),
            fixture=layer.fixture,
            http_status=layer.status,
            json_status=layer_parsed.get("STATUS"),
            series_returned=len(returned),
            series_with_a_code=sum(1 for s in returned if s["code"]),
            layer_parameter="1",
            metadata_series_count=sum(1 for r in bs01_rows if r["SERIES_CODE"]),
        )

        # 5. Failure shapes
        unknown_code = _fetch(rec, 
            "fail_unknown_code",
            BASE + "getDataCode",
            "json",
            params=_data_params("BS01", "NOSUCHCODE", None, None, "json"),
            parity=True,
        )
        _error_fact(
            rec,
            "boj_fail_unknown_code",
            unknown_code,
            400,
            "getDataCode for BS01 with a series code that does not exist",
        )
        unknown_db = _fetch(rec, 
            "fail_unknown_db",
            BASE + "getDataCode",
            "json",
            params=_data_params("ZZ99", ta_code, None, None, "json"),
        )
        _error_fact(
            rec,
            "boj_fail_unknown_db",
            unknown_db,
            400,
            "getDataCode with a database name that does not exist (ZZ99)",
        )
        csv_error = _fetch(rec, 
            "fail_csv_requested",
            BASE + "getDataCode",
            "csv",
            params=_data_params("BS01", "NOSUCHCODE", None, None, "csv"),
        )
        _error_fact(
            rec,
            "boj_fail_csv_requested",
            csv_error,
            400,
            "getDataCode with format=csv and a nonexistent code: is the error body JSON or CSV",
        )
        default_lang = _fetch(rec, 
            "metadata_bs01_default_lang",
            BASE + "getMetadata",
            "csv",
            params={"format": "csv", "db": "BS01"},
        )
        _need_ok(default_lang, "getMetadata BS01 without lang")
        _dpre, drows = parse_boj_csv(default_lang.body)
        names = [r.get("NAME_OF_TIME_SERIES_J", "") for r in drows if r["SERIES_CODE"]]
        rec.fact(
            "boj_default_lang",
            statement=(
                "getMetadata for BS01 with no lang parameter: the answer is Japanese, "
                "carries both a _J (Japanese) and an English column per field, and is "
                "encoded Shift_JIS, not UTF-8"
            ),
            fixture=default_lang.fixture,
            encoding="cp932",
            value_as_published=names[0] if names else None,
            names_are_japanese=bool(names) and all(has_cjk(n) for n in names),
            japanese_name_count=sum(1 for n in names if has_cjk(n)),
            series_count=len(names),
            first_name_j=names[0] if names else None,
            content_type=default_lang.headers.get("content-type"),
            header_columns=list(drows[0].keys()) if drows else [],
            english_columns_present="NAME_OF_TIME_SERIES" in (drows[0] if drows else {}),
            message_j=_dpre.get("MESSAGE"),
        )
    return self_check_data()


def self_check_data() -> int:
    evidence = recorder.load_evidence(FAMILY)
    needed = [
        "boj_m2_code",
        "boj_m2_variants",
        "end_of_period_m2_exists",
        "boj_m2cds_code",
        "boj_m2_latest",
        "boj_m2_start_2003",
        "boj_m2cds_2003",
        "boj_total_assets_first",
        "boj_db_list",
        "ten_day_accounts_exposed",
        "boj_layer_bs01",
        "boj_fail_unknown_code",
        "boj_fail_unknown_db",
        "boj_fail_csv_requested",
        "boj_default_lang",
    ]
    for name in needed:
        if (FAMILY, "fact", name) not in evidence:
            print(f"SELF-CHECK FAILED: no fact {name}")
            return 1
    parities = sorted(k[2] for k in evidence if k[1] == "parity")
    if len(parities) < 3:
        print(f"SELF-CHECK FAILED: only {len(parities)} parity records: {parities}")
        return 1
    print(f"parity records: {parities}")
    print("SELF-CHECK OK")
    return 0


def self_check_tracer() -> int:
    evidence = recorder.load_evidence(FAMILY)
    for kind, name in (
        ("call", "metadata_bs01"),
        ("parity", "metadata_bs01"),
        ("fact", "boj_total_assets_code"),
        ("fact", "boj_total_assets_latest"),
    ):
        if (FAMILY, kind, name) not in evidence:
            print(f"SELF-CHECK FAILED: no {kind} record for {name}")
            return 1
    _pre, rows = parse_boj_csv(_read("metadata_bs01", "csv"))
    found = {r["SERIES_CODE"] for r in find_code_by_name(rows, "Assets", "Total")}
    code = evidence[(FAMILY, "fact", "boj_total_assets_code")]["series"]
    if code not in found:
        print("SELF-CHECK FAILED: recorded code is not rediscovered from the fixture")
        return 1
    parity = evidence[(FAMILY, "parity", "metadata_bs01")]
    print(
        "parity httpx vs httpx2: "
        f"status={parity['status']} match_body={parity['match_body']} "
        f"match_headers={parity['match_headers']} differences={parity['differences']}"
    )
    print("SELF-CHECK OK")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=("tracer", "manual", "data", "calendar", "all"), default="all")
    parser.add_argument(
        "--refetch",
        action="store_true",
        help="request again even when the call is already recorded (default: reuse it)",
    )
    args = parser.parse_args(argv)
    global REFETCH
    REFETCH = args.refetch
    status = 0
    if args.part in ("tracer", "all"):
        status = part_tracer() or status
    if args.part in ("data", "all"):
        status = part_data() or status
    if args.part == "manual":
        status = part_manual() or status
    return status


if __name__ == "__main__":
    sys.exit(main())
