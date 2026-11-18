"""Flash, nowcast and degraded golden cases, synthetic and real (plan 02-10; D-17, D-19, D-32, RI-2).

Research tooling, not the ``gli`` package (K36). Each case is one mode print (``liqindex.modes``)
for a reference month at an as-of date, pinned with the canonical bytes of the inputs it
consumed and their SHA-256 (ARCHITECTURE "Inputs hash"), so a later implementation in any
language can check both the hash and the expected values.

Run with:  uv run --group research python -I research/phase1/cases.py --tier all

* real cases use the recorded publisher inputs (``research/phase1/inputs``), at current vintage
  and kept only if published by the as-of date: label "pseudo-real-time, current vintage";
* synthetic cases use ``tests/golden/gli-v1.0/synthetic/inputs.csv``. That file holds no ECB
  reference rates, so they are derived here for the synthetic tier only from the made-up H.10
  rates (ECB_EXR_USD = DEXUSEU, JPY = DEXJPUS * DEXUSEU, GBP = DEXUSEU / DEXUSUK, CAD, SEK and CHF =
  rate * DEXUSEU), rounded to 6 decimals, and labelled synthetic. The degraded synthetic case cuts
  ``cn_m2`` after 2015-02, so the input is older than the 75-day staleness cut-off at its as-of
  date.

Case file keys: ``case_id, kind, ref_period, asof_date, label, methodology_sha256,
inputs_canonical, inputs_hash, expected``. ``kind`` is the mode of the print (``flash``,
``nowcast`` or ``official``); a degraded case is an official print with a missing input.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

_HERE = Path(__file__).resolve().parent
REPO = _HERE.parent.parent

# Scripts run with ``python -I``, which drops the script directory from sys.path.
for _path in (str(_HERE), str(REPO / "tests" / "oracle")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import goldens  # noqa: E402
import pandas as pd  # noqa: E402
from liqindex import modes  # noqa: E402
from liqio import inputs as liqinputs  # noqa: E402
from liqio.methodology_file import load_methodology  # noqa: E402

TIERS_DIR = goldens.TIERS_DIR
SYNTHETIC_LABEL = "synthetic inputs (made up), pseudo-real-time"
REAL_LABEL = modes.PSEUDO_LABEL
OBS_FROM = "2002-12"  # observations before inputs_start are not used; the first month is kept for context

SYNTHETIC_CASES = [
    {"case_id": "flash-2015-06", "kind": "flash", "ref_period": "2015-06", "asof_date": "2015-07-06", "label": SYNTHETIC_LABEL},
    {"case_id": "nowcast-2015-07-13", "kind": "nowcast", "ref_period": "2015-07", "asof_date": "2015-07-13", "label": SYNTHETIC_LABEL},
    {
        "case_id": "degraded-2015-06",
        "kind": "official",
        "ref_period": "2015-06",
        "asof_date": "2015-07-31",
        "label": SYNTHETIC_LABEL,
        "cut": {"cn_m2": "2015-02"},
    },
]

REAL_CASES = [
    {"case_id": "flash-2025-10", "kind": "flash", "ref_period": "2025-10", "asof_date": "2025-11-03", "label": REAL_LABEL},
    {"case_id": "nowcast-2025-11-17", "kind": "nowcast", "ref_period": "2025-11", "asof_date": "2025-11-17", "label": REAL_LABEL},
    {"case_id": "degraded-2025-10", "kind": "official", "ref_period": "2025-10", "asof_date": "2025-11-20", "label": REAL_LABEL},
]

_EXPECTED_KEYS = (
    "score",
    "display",
    "band",
    "Z",
    "z",
    "sub",
    "x",
    "yardstick_month",
    "yardstick",
    "variants",
    "weight_sensitive",
    "fresh_weight_share",
    "degraded",
    "carried",
    "partial",
    "stale",
    "ages",
)


# -- calendar helpers (also used by the modes notebook) -------------------------------------


def mondays_of(month: str) -> list[str]:
    """ISO dates of every Monday in calendar month ``month`` (``YYYY-MM``)."""
    year, mon = int(month[:4]), int(month[5:7])
    day = date(year, mon, 1)
    while day.weekday() != 0:
        day += timedelta(days=1)
    out = []
    while day.month == mon:
        out.append(day.isoformat())
        day += timedelta(days=7)
    return out


def next_month(month: str) -> str:
    year, mon = int(month[:4]), int(month[5:7])
    return f"{year + 1}-01" if mon == 12 else f"{year}-{mon + 1:02d}"


# -- observations -------------------------------------------------------------------------


def synthetic_obs(params) -> pd.DataFrame:
    """The synthetic tier's inputs plus the derived synthetic ECB reference rates, with publication dates."""
    obs = goldens.read_inputs("tests/golden/gli-v1.0/synthetic/inputs.csv")
    h10 = obs[obs["series_id"].isin(["DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXCAUS", "DEXSDUS", "DEXSZUS"])]
    wide = h10.pivot(index="obs_date", columns="series_id", values="value").dropna()
    eur = wide["DEXUSEU"]
    derived = {
        "ECB_EXR_USD": eur,
        "ECB_EXR_JPY": wide["DEXJPUS"] * eur,
        "ECB_EXR_GBP": eur / wide["DEXUSUK"],
        "ECB_EXR_CAD": wide["DEXCAUS"] * eur,
        "ECB_EXR_SEK": wide["DEXSDUS"] * eur,
        "ECB_EXR_CHF": wide["DEXSZUS"] * eur,
    }
    rows = []
    for series_id, series in derived.items():
        rows += [(series_id, str(day), round(float(value), 6)) for day, value in series.items()]
    ecb = pd.DataFrame.from_records(rows, columns=["series_id", "obs_date", "value"])
    full = pd.concat([obs, ecb], ignore_index=True)
    full["series_id"] = full["series_id"].astype(object)
    full["obs_date"] = full["obs_date"].astype(object)
    return modes.with_publication(full, params)


def real_obs(params) -> pd.DataFrame:
    """The recorded publisher inputs the mode prints read, from ``OBS_FROM`` on, with publication dates."""
    obs = liqinputs.load_observations(modes.series_needed(params), directory=str(REPO / liqinputs.INPUTS_DIR))
    obs = obs[obs["obs_date"].str.slice(0, 7) >= OBS_FROM].reset_index(drop=True)
    return modes.with_publication(obs, params)


def _cut(obs, cut):
    for series_id, last in (cut or {}).items():
        obs = obs[~((obs["series_id"] == series_id) & (obs["obs_date"].str.slice(0, 7) > last))]
    return obs


# -- cases --------------------------------------------------------------------------------


def build_case(case, obs, params, methodology_sha256) -> dict:
    """The case file content of ``case`` (one of ``SYNTHETIC_CASES`` or ``REAL_CASES``) built from ``obs``."""
    printed = modes.compute_print(
        _cut(obs, case.get("cut")),
        params,
        kind=case["kind"],
        ref_period=case["ref_period"],
        asof=case["asof_date"],
        methodology_sha256=methodology_sha256,
        label=case["label"],
    )
    return {
        "case_id": case["case_id"],
        "kind": case["kind"],
        "ref_period": case["ref_period"],
        "asof_date": case["asof_date"],
        "label": case["label"],
        "methodology_sha256": methodology_sha256,
        "inputs_canonical": printed["inputs_canonical"],
        "inputs_hash": printed["inputs_hash"],
        "expected": {key: printed[key] for key in _EXPECTED_KEYS},
    }


def _tier_cases(tier):
    if tier == "synthetic":
        return SYNTHETIC_CASES
    if tier == "real":
        return REAL_CASES
    raise ValueError(f"unknown tier {tier!r}")


def write_cases(tier, out_dir=None, *, only=None, params=None, digest=None):
    """Build and write the case files of ``tier`` into ``out_dir`` (default ``tests/golden/gli-v1.0/<tier>/cases``)."""
    if params is None:
        params, digest = load_methodology()
    out = goldens._resolve(out_dir if out_dir is not None else f"{TIERS_DIR}/{tier}/cases")
    out.mkdir(parents=True, exist_ok=True)
    cases = [c for c in _tier_cases(tier) if only is None or c["case_id"] == only]
    if not cases:
        raise ValueError(f"no case {only!r} in tier {tier!r}")
    obs = synthetic_obs(params) if tier == "synthetic" else real_obs(params)
    paths = []
    for case in cases:
        path = out / f"{case['case_id']}.json"
        path.write_text(goldens.dump_json(build_case(case, obs, params, digest)), encoding="utf-8", newline="")
        paths.append(path)
    return paths


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write the GLI v1.0 flash, nowcast and degraded golden cases.")
    parser.add_argument("--tier", choices=("synthetic", "real", "all"), required=True)
    parser.add_argument("--only", help="write only this case id")
    args = parser.parse_args(argv)
    params, digest = load_methodology()
    tiers = ("synthetic", "real") if args.tier == "all" else (args.tier,)
    written = []
    for tier in tiers:
        known = {c["case_id"] for c in _tier_cases(tier)}
        if args.only is not None and args.only not in known:
            continue
        written += write_cases(tier, only=args.only, params=params, digest=digest)
    if not written:
        print(f"no case named {args.only!r} in tier {args.tier!r}", file=sys.stderr)
        return 2
    print(f"methodology sha256 {digest}")
    for path in written:
        print(f"wrote {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
