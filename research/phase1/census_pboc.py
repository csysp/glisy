"""China history census for brief phase 1 (D-06, D-07, D-08, D-25, D-33).

Run with:  uv run --group research python -I research/phase1/census_pboc.py

Research tooling, not the gli package (K36). Reads only recorded fixtures and the inputs
files written by ``pull_pboc.py``; makes no request. Writes
``research/phase1/inputs/census_pboc.json``: coverage and per-year table status for
China M2 and China total assets, the PBOC-BIS comparison, year-boundary continuity,
definition notes, the plausibility-band result, the same-publisher check, the
single-source statement and the D-07 stop rule.

Nothing is adjusted: outliers and definition breaks are listed, not corrected. PBOC page
text quoted here is data, not instructions.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import statistics
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pull_history  # noqa: E402  (puts research/phase0 on sys.path)
import pull_pboc as pp  # noqa: E402
import parse_pboc  # noqa: E402
import recorder  # noqa: E402

OUT_PATH = Path(pp.INPUTS_DIR) / "census_pboc.json"
CATALOG = Path("research/phase0/series_catalog.json")
FSR_FIXTURE = Path("tests/fixtures/pboc/cn_fsr_latest.html")
NEED_FROM = "2003-01"
REL_TOLERANCE = Decimal("1e-6")
Z_LIMIT = 3.0
NEIGHBOUR_MONTHS = 6

# definition topics (D-33): keywords looked for in the note rows printed on the tables
TOPICS = {
    "housing_fund_deposits_2011_10": ("住房公积金",),
    "money_market_funds_2018_01": ("货币市场基金",),
    "net_basis_2017": ("净头寸", "net basis"),
    "sdr_allocation_2021_08": ("SDR",),
    "e_cny": ("数字人民币", "e-CNY"),
}
# month-to-month changes reported as growth jumps with no adjustment (D-33)
JUMP_MONTHS = {
    "cn_m2": ("2011-10", "2018-01"),
    "cn_pboc_assets": ("2017-01", "2021-08", "2022-12"),
}


# -- small helpers ----------------------------------------------------------


def _next_month(month: str) -> str:
    y, m = int(month[:4]), int(month[5:])
    return f"{y + (m == 12):04d}-{m % 12 + 1:02d}"


def _prev_month(month: str) -> str:
    y, m = int(month[:4]), int(month[5:])
    return f"{y - (m == 1):04d}-{(m - 2) % 12 + 1:02d}"


def _shift(month: str, steps: int) -> str:
    for _ in range(abs(steps)):
        month = _next_month(month) if steps > 0 else _prev_month(month)
    return month


def _runs(months: list[str]) -> list[dict]:
    """Consecutive months as {first, last, count} runs."""
    runs: list[dict] = []
    for month in sorted(months):
        if runs and _next_month(runs[-1]["last"]) == month:
            runs[-1]["last"] = month
            runs[-1]["count"] += 1
        else:
            runs.append({"first": month, "last": month, "count": 1})
    return runs


def _logchange(values: dict[str, str], month: str) -> float | None:
    prev = _prev_month(month)
    if month not in values or prev not in values:
        return None
    return math.log(float(values[month]) / float(values[prev]))


def robust_z(x: float, neighbours: list[float]) -> float | None:
    """(x - median) / (1.4826 * MAD) over the neighbours; None when under 4 points or MAD is 0."""
    if len(neighbours) < 4:
        return None
    median = statistics.median(neighbours)
    mad = statistics.median(abs(v - median) for v in neighbours)
    if mad == 0:
        return None
    return (x - median) / (1.4826 * mad)


def _sci(value: Decimal) -> str:
    return "0" if value == 0 else f"{value:.3E}"


def _round(x, digits=6):
    return None if x is None else round(x, digits)


def _neighbour_changes(values: dict[str, str], month: str, exclude: set[str]) -> list[float]:
    """Monthly log changes ending in the six months either side of ``month`` (``exclude`` omitted)."""
    out = []
    for step in list(range(-NEIGHBOUR_MONTHS, 0)) + list(range(1, NEIGHBOUR_MONTHS + 1)):
        other = _shift(month, step)
        if other in exclude:
            continue
        change = _logchange(values, other)
        if change is not None:
            out.append(change)
    return out


def jump(values: dict[str, str], month: str) -> dict:
    """ln(value[month] / value[month-1]) and its robust z against the surrounding changes."""
    change = _logchange(values, month)
    if change is None:
        return {"month": month, "log_change": None, "robust_z": None, "reason": "no value for the month or the month before"}
    neighbours = _neighbour_changes(values, month, {month})
    return {
        "month": month,
        "log_change": _round(change),
        "robust_z": _round(robust_z(change, neighbours)),
        "neighbour_changes_used": len(neighbours),
    }


# -- census parts -----------------------------------------------------------


def _located(evidence: dict, year: int) -> dict:
    record = evidence.get(("pboc", "fact", f"year_{year}_located"))
    return (record or {}).get("links") or {}


def tables_by_year(series: dict, evidence: dict) -> dict:
    out = {}
    years = series["years"]
    latest = max(years)
    for year in range(pp.FIRST_MS_YEAR, latest + 1):
        links = _located(evidence, year)
        kinds = years.get(year, {})

        def state(kind: str, required: bool) -> dict:
            entry = kinds.get(kind)
            if entry is None:
                reason = "not required" if not required else "not linked"
                return {"state": reason}
            result = {
                "state": entry["state"],
                "http_status": entry["status"],
                "fixture": entry["fixture"],
                "attempt": entry["attempt"],
                "attempts": entry["attempts"],
            }
            if entry["state"] == "parsed":
                present = [p for p, v in entry["values"].items() if v is not None]
                result.update(
                    first_period=present[0] if present else None,
                    last_period=present[-1] if present else None,
                    periods=len(entry["periods"]),
                    values=len(present),
                    unit_text=entry["unit_text"],
                )
            return result

        out[str(year)] = {
            "year_page": f"tests/fixtures_history/pboc/year_{year}.html",
            "listing_page": (evidence.get(("pboc", "fact", f"year_{year}_located")) or {}).get("listing"),
            "link_balance_sheet": links.get("balance_sheet"),
            "link_money_supply": links.get("money_supply"),
            "link_monetary_survey": links.get("monetary_survey"),
            "balance_sheet": state("bs", year >= pp.FIRST_BS_YEAR),
            "money_supply": state("ms", True),
            "monetary_survey": state("survey", False),
        }
    return out


def comparison(series: dict) -> dict:
    pboc, bis = series["pboc_assets"], series["bis"]
    common = sorted(set(pboc) & set(bis))
    abs_max, rel_max = Decimal(0), Decimal(0)
    above = []
    by_year: dict[str, Decimal] = {}
    for month in common:
        a, b = Decimal(pboc[month]), Decimal(pp.bis_times_10(bis[month]))
        diff = abs(a - b)
        rel = diff / abs(a)
        abs_max, rel_max = max(abs_max, diff), max(rel_max, rel)
        by_year[month[:4]] = max(by_year.get(month[:4], Decimal(0)), rel)
        if rel > REL_TOLERANCE:
            above.append({"month": month, "pboc": pboc[month], "bis_times_10": pp.bis_times_10(bis[month]), "abs_diff": str(diff), "rel_diff": _sci(rel)})
    return {
        "unit": pp.PBOC_UNIT,
        "bis_conversion": "BIS WS_CBTA CNY billions times 10, decimal",
        "common_months": len(common),
        "first_common": common[0] if common else None,
        "last_common": common[-1] if common else None,
        "common_month_runs": _runs(common),
        "max_abs_diff": str(abs_max),
        "max_rel_diff": _sci(rel_max),
        "tolerance_rel": str(REL_TOLERANCE),
        "months_above_tolerance": above,
        "max_rel_diff_by_year": {y: _sci(v) for y, v in sorted(by_year.items())},
        "pboc_months_without_bis": sorted(set(pboc) - set(bis)),
        "bis_range": [min(bis), max(bis)],
    }


def continuity(series: dict) -> dict:
    out = {}
    specs = {
        "cn_m2": (series["m2"], series["m2_origin"], None),
        "cn_pboc_assets": (series["chain_values"], series["pboc_origin"], series["chain"]),
        "cn_pboc_assets_bis": (series["variant_values"], series["pboc_origin"], series["variant_chain"]),
    }
    for series_id, (values, origin, chain) in specs.items():
        boundaries, outliers = [], []
        for year in range(int(min(values)[:4]), int(max(values)[:4])):
            dec, jan = f"{year}-12", f"{year + 1}-01"
            if dec not in values or jan not in values:
                continue
            change = math.log(float(values[jan]) / float(values[dec]))
            others = _neighbour_changes(values, jan, {jan})
            others = [c for c in others]
            z = robust_z(change, others)
            src_dec = chain[dec] if chain else "pboc_table"
            src_jan = chain[jan] if chain else "pboc_table"
            fix_dec, fix_jan = origin.get(dec), origin.get(jan)
            entry = {
                "boundary": f"{dec} to {jan}",
                "log_change": _round(change),
                "robust_z": _round(z),
                "neighbour_changes_used": len(others),
                "source_dec": src_dec,
                "source_jan": src_jan,
                "different_tables": bool(src_dec == "pboc_table" and src_jan == "pboc_table" and fix_dec != fix_jan),
            }
            boundaries.append(entry)
            if z is not None and abs(z) > Z_LIMIT:
                outliers.append(entry)
        out[series_id] = {
            "method": "ln(Jan(y+1)/Dec(y)); robust z = (x - median) / (1.4826 * MAD) over the monthly log changes ending in the six months either side of January; outliers have |z| > 3; listed, not adjusted",
            "boundaries_checked": len(boundaries),
            "boundaries": boundaries,
            "outliers": outliers,
        }
    return out


def _quote_notes(series: dict) -> dict:
    topics: dict[str, list[dict]] = {name: [] for name in TOPICS}
    for year in sorted(series["years"]):
        for kind, entry in series["years"][year].items():
            if entry["state"] != "parsed":
                continue
            for note in entry["notes"]:
                for name, words in TOPICS.items():
                    if any(w in note for w in words):
                        topics[name].append({"fixture": entry["fixture"], "note": note[:400]})
    out = {}
    for name, hits in topics.items():
        out[name] = {
            "tables_with_a_matching_note": len({h["fixture"] for h in hits}),
            "first_match": hits[0] if hits else None,
            "found": bool(hits),
        }
    return out


def _band(series_id: str) -> dict:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    for item in catalog["inputs"]:
        if item["id"] == series_id:
            return item["plausibility_band"]
    raise ValueError(f"{series_id} not in the series catalog")


def band_result(series_id: str, values: dict[str, str]) -> dict:
    band = _band(series_id)
    low, high, step = band["min"], band["max"], band["max_abs_dlog_step"]
    below = [m for m, v in values.items() if float(v) < low]
    above = [m for m, v in values.items() if float(v) > high]
    exceeded = []
    for month in sorted(values):
        change = _logchange(values, month)
        if change is not None and abs(change) > step:
            exceeded.append({"month": month, "log_change": _round(change)})
    all_changes = [abs(c) for c in (_logchange(values, m) for m in values) if c is not None]
    rule_step = max(0.05, 3 * max(all_changes)) if all_changes else None
    floats = [float(v) for v in values.values()]
    return {
        "band_basis": band["basis"],
        "band": {"min": low, "max": high, "max_abs_dlog_step": step, "unit": band["unit"]},
        "months_checked": len(values),
        "in_band_months": len(values) - len(set(below) | set(above)),
        "below_min_runs": _runs(below),
        "above_max_runs": _runs(above),
        "step_exceeded": exceeded,
        "provisional_band_rule_applied_to_the_full_history": {
            "note": "the same rule the Phase 0 catalog states (min = 0.5 x smallest, max = 2 x largest, step = larger of 0.05 and 3 x largest absolute log change), computed over these months; a proposal for G2, not adopted here",
            "min": round(0.5 * min(floats), 2),
            "max": round(2.0 * max(floats), 2),
            "max_abs_dlog_step": _round(rule_step),
        },
    }


def definition_checks(series: dict) -> dict:
    years = series["years"]
    m2 = series["m2"]
    dec_jan = {
        "computable": "2003-12" in m2 and "2004-01" in m2,
        "reason": None,
    }
    if dec_jan["computable"]:
        dec_jan["jump"] = jump(m2, "2004-01")
    else:
        dead = {
            y: {k: e["state"] for k, e in years.get(y, {}).items() if k in ("ms", "survey")}
            for y in (2003, 2004)
        }
        dec_jan["reason"] = (
            "cn_m2 has no value for 2003-12 or 2004-01: the 2003 and 2004 tables are not live "
            f"(states: {dead}); the 2003 monetary-survey definition cannot be compared with 2004 from recorded data"
        )
    return {
        "m2_2003_12_to_2004_01": dec_jan,
        "notes_by_topic": _quote_notes(series),
        "jumps_reported_not_adjusted": {
            sid: [jump(vals, m) for m in JUMP_MONTHS[sid]]
            for sid, vals in (("cn_m2", m2), ("cn_pboc_assets", series["chain_values"]))
        },
        "plausibility_band": {
            "cn_m2": band_result("cn_m2", m2),
            "cn_pboc_assets": band_result("cn_pboc_assets", series["chain_values"]),
        },
    }


def same_publisher_check(series: dict) -> dict:
    text = re.sub(r"<[^>]+>", "", parse_pboc.decode_page(FSR_FIXTURE.read_bytes()))
    title = re.search(r"(\d{4})年(\d{1,2})月金融统计数据报告", text)
    sentence = re.search(r"(\d{1,2})月末，广义货币\(M2\)余额([\d.]+)万亿元", text)
    if not (title and sentence):
        raise ValueError("the PBOC monthly report sentence was not found in the recorded page")
    report_month = f"{int(title.group(1)):04d}-{int(title.group(2)):02d}"
    last = max(series["m2"])
    stated = Decimal(sentence.group(2))
    table_value = Decimal(series["m2"][last]) / Decimal(10000)  # 100 million yuan -> 10^12 yuan
    rounded = table_value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "report_fixture": FSR_FIXTURE.as_posix(),
        "report_title_month": report_month,
        "sentence": sentence.group(0),
        "stated_balance_trillion_yuan": str(stated),
        "latest_cn_m2_month": last,
        "latest_cn_m2_value_100_million_yuan": series["m2"][last],
        "latest_cn_m2_in_trillion_yuan": str(table_value),
        "rounded_to_2dp": str(rounded),
        "same_month": report_month == last,
        "agrees": bool(report_month == last and rounded == stated),
        "difference_trillion_yuan": str(rounded - stated),
        "note": "the report page was recorded in Phase 0 (not requested by this plan)",
    }


def input_entry(series_id: str, rows: dict[str, str], prov: dict, gaps: list, notes: list) -> dict:
    last = max(rows)
    needed = pp._all_months(NEED_FROM, last)
    missing = [m for m in needed if m not in rows]
    return {
        "series_id": series_id,
        "input_id": prov["input_id"],
        "role": prov["role"],
        "route_url": prov["route_url"],
        "unit": prov["unit"],
        "frequency": "monthly",
        "time_basis": prov["time_basis"],
        "first": min(rows),
        "last": last,
        "count": len(rows),
        "months_covered_from_2003_01": len([m for m in needed if m in rows]),
        "missing_months_needed": missing,
        "documented_gaps": gaps,
        "observations_per_month_min": 1,
        "copyright_tag": prov["copyright_tag"],
        "notes": notes,
    }


def _intermittency_notes(series: dict) -> list[str]:
    """What the recorded attempts say about the old /eportal/fileDir/ path (from sidecars only)."""
    flipped, still_dead = [], []
    for year in sorted(series["years"]):
        for kind, entry in series["years"][year].items():
            statuses = [a["http_status"] for a in entry["attempts"]]
            name = f"{kind}_{year}"
            if entry["state"] == "parsed" and statuses[0] != 200:
                flipped.append(name)
            elif entry["state"] == "dead":
                still_dead.append(f"{name} ({', '.join(str(s) for s in statuses)})")
    notes = [
        "the old /eportal/fileDir/defaultCurSite/resource/cms/ path answered intermittently: "
        f"{len(flipped)} tables ({', '.join(flipped)}) answered HTTP 404 on the first pull and 200 on a later "
        "pull of the same URL (recheck rounds and the retry part, each recorded under its own fixture name)",
    ]
    if still_dead:
        notes.append(
            f"{len(still_dead)} tables answered HTTP 404 on every recorded attempt and stay recorded as "
            f"missing (attempt statuses in brackets, in the order made): {', '.join(still_dead)}; "
            "no attempt was made beyond the request share of 110 plus the follow-up budget of "
            f"{pp.FOLLOW_UP_BUDGET}"
        )
    return notes


def build_census() -> dict:
    series = pp.build_series()
    evidence = recorder.load_evidence("pboc", root=pp.EVIDENCE_ROOT)
    made = pp.make_inputs(series)
    inputs = {}
    bis_months = [m for m, s in series["chain"].items() if s == "bis"]
    intermittency = _intermittency_notes(series)

    def read(series_id):
        csv_text = (Path(pp.INPUTS_DIR) / f"{series_id}.csv").read_text(encoding="utf-8")
        rows = dict(line.split(",") for line in csv_text.split("\n")[1:] if line)
        prov = json.loads((Path(pp.INPUTS_DIR) / f"{series_id}.provenance.json").read_text(encoding="utf-8"))
        return rows, prov

    m2_rows, m2_prov = read("cn_m2")
    assets_rows, assets_prov = read("cn_pboc_assets")
    variant_rows, variant_prov = read("cn_pboc_assets_bis")
    for rows, prov in ((m2_rows, m2_prov), (assets_rows, assets_prov), (variant_rows, variant_prov)):
        csv_text, _ = made[prov["series_id"]]
        assert pp.format_csv(rows) == csv_text, f"{prov['series_id']}: inputs file differs from the recompute"
    inputs["cn_m2"] = input_entry(
        "cn_m2", m2_rows, m2_prov, [],
        [
            "single source: the PBOC Money Supply tables (D-08); 2003 comes from the monetary survey (货币概览) row, no Money Supply table is linked for 2003",
            "no Money Supply or survey table for 2002 was parsed (the 2002 survey page answered 404 and was not fetched again); 2002 months are not needed",
        ]
        + intermittency,
    )
    inputs["cn_pboc_assets"] = input_entry(
        "cn_pboc_assets", assets_rows, assets_prov,
        [
            {**run, "fill": "BIS WS_CBTA times 10 (D-25 designed chain)"}
            for run in _runs(bis_months)
        ],
        [
            "PBOC table value where the PBOC Chinese site has the month, else BIS times 10 (D-25)",
            "total-assets time basis is month_end_stock on the strength of BIS COLLECTION=E (Phase 1, K33); no table states it",
        ]
        + intermittency,
    )
    inputs["cn_pboc_assets_bis"] = input_entry(
        "cn_pboc_assets_bis", variant_rows, variant_prov,
        [],
        ["D-10 variant 'BIS-spliced': BIS times 10 for every month BIS covers, PBOC table after"],
    )

    reasons, missing_detail = [], {}
    for series_id in ("cn_m2", "cn_pboc_assets"):
        entry = inputs[series_id]
        if entry["missing_months_needed"]:
            runs = _runs(entry["missing_months_needed"])
            missing_detail[series_id] = runs
            spans = ", ".join(f"{r['first']}..{r['last']} ({r['count']})" for r in runs)
            reasons.append(
                f"{series_id} has no value for {len(entry['missing_months_needed'])} months from "
                f"{NEED_FROM} to {entry['last']}: {spans}"
            )
    counts = {
        sid: {s: sum(1 for v in chain.values() if v == s) for s in ("pboc_table", "bis")}
        for sid, chain in (("cn_pboc_assets", series["chain"]), ("cn_pboc_assets_bis", series["variant_chain"]))
    }
    by_family = {fam: pull_history.count_calls([fam]) for fam in pp.FAMILIES}
    follow_up_used = sum(
        1
        for (_family, kind, name) in evidence
        if kind == "call" and re.fullmatch(r"retry\d*_bs_\d{4}", name)
    )
    return {
        "census": "pboc",
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "vintage": pp.VINTAGE,
        "requests": {
            "total": sum(by_family.values()),
            "by_family": by_family,
            "share_limit": pp.SHARE_LIMIT,
            "follow_up_budget": pp.FOLLOW_UP_BUDGET,
            "follow_up_used": follow_up_used,
            "phase_total": pull_history.count_calls(),
            "cap": pp.PHASE_CAP,
        },
        "inputs": inputs,
        "tables_by_year": tables_by_year(series, evidence),
        "source_chain_counts": counts,
        "pboc_bis_comparison": comparison(series),
        "continuity": continuity(series),
        "definition_checks": definition_checks(series),
        "same_publisher_check": same_publisher_check(series),
        "single_source": {
            "cn_m2": True,
            "statement": (
                "China M2 has a single source, the PBOC Chinese-site tables. The K33 options for an "
                "independent cross-check are not pursued in this phase (D-08); the plausibility band and "
                "the PBOC monthly-report sentence are the same-publisher checks."
            ),
        },
        "stop_rule": {
            "triggered": bool(reasons),
            "rule": (
                "triggered if and only if cn_m2 lacks a value for some month from 2003-01 to its last "
                "month, or cn_pboc_assets lacks a value (PBOC table or BIS) for some month from 2003-01 "
                "to its last month (D-07, D-25)"
            ),
            "reasons": reasons,
            "missing_months": missing_detail,
        },
    }


def main() -> int:
    census = build_census()
    OUT_PATH.write_bytes((json.dumps(census, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
    stop = census["stop_rule"]
    print(f"wrote {OUT_PATH}")
    print(f"requests: {census['requests']['total']} of {census['requests']['share_limit']}")
    for sid, entry in census["inputs"].items():
        print(f"{sid}: {entry['first']} to {entry['last']}, {entry['count']} months, {len(entry['missing_months_needed'])} needed months missing")
    print(f"pboc vs bis: {census['pboc_bis_comparison']['common_months']} common months, max rel diff {census['pboc_bis_comparison']['max_rel_diff']}")
    print(f"stop_rule.triggered = {stop['triggered']}")
    for reason in stop["reasons"]:
        print(f"  D-07: {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
