"""Mode cases (flash, nowcast, official with a missing input) for the golden tiers (plan 02-10; D-17, D-19, RI-2).

Research tooling, not the ``gli`` package (K36). Builds the six pinned cases of the mode rules
with ``liqindex.modes.compute_print`` and writes each as one JSON file under
``tests/golden/gli-v1.0/<tier>/cases/``:

    {"case_id", "kind", "ref_period", "asof_date", "label", "methodology_sha256",
     "inputs_canonical", "inputs_hash", "expected"}

``inputs_canonical`` is the exact text whose SHA-256 is ``inputs_hash`` (ARCHITECTURE "Inputs
hash"); a later implementation in any language rebuilds the bytes from the stored inputs and
checks the hash, then compares ``expected`` within the shared tolerances.

Real cases use the recorded inputs under ``research/phase1/inputs/`` and are labelled
"pseudo-real-time, current vintage": history is at current vintage, so the publication filter
removes later observations but cannot remove later revisions (D-13, D-32).

Synthetic cases use ``tests/golden/gli-v1.0/synthetic/inputs.csv`` with ECB reference series
derived for the synthetic tier only from its H.10 rates, rounded to four decimals as the ECB
publishes them:

    ECB_EXR_USD = DEXUSEU                    ECB_EXR_JPY = DEXJPUS * DEXUSEU
    ECB_EXR_GBP = DEXUSEU / DEXUSUK          ECB_EXR_CAD, _SEK, _CHF = DEXxxxUS * DEXUSEU

Run with:  uv run --group research python -I research/phase1/cases.py --tier all
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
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
from liqio import inputs as liqio_inputs  # noqa: E402
from liqio.methodology_file import load_methodology  # noqa: E402

TIERS_DIR = goldens.TIERS_DIR
SYNTHETIC_LABEL = "synthetic tier (made-up inputs, not real data); pseudo-real-time"
EXPECTED_KEYS = (
    "score",
    "display",
    "band",
    "Z",
    "z",
    "sub",
    "variants",
    "weight_sensitive",
    "yardstick_month",
    "yardstick",
    "x",
    "fresh_weight_share",
    "fresh_units",
    "degraded",
    "carried",
    "partial",
    "stale",
    "ages",
    "carry_detail",
)

# case_id: kind, reference month, as-of date and its weekday (checked in build_case)
SYNTHETIC_CASES = (
    {"case_id": "flash-2015-06", "kind": "flash", "ref_period": "2015-06", "asof_date": "2015-07-06", "weekday": "Monday"},
    {"case_id": "nowcast-2015-07-13", "kind": "nowcast", "ref_period": "2015-07", "asof_date": "2015-07-13", "weekday": "Monday"},
    {
        "case_id": "degraded-2015-06",
        "kind": "official",
        "ref_period": "2015-06",
        "asof_date": "2015-07-31",
        "weekday": "Friday",
        "cut": {"series_id": "cn_m2", "after": "2015-02"},
    },
)
REAL_CASES = (
    {"case_id": "flash-2025-10", "kind": "flash", "ref_period": "2025-10", "asof_date": "2025-11-03", "weekday": "Monday"},
    {"case_id": "nowcast-2025-11-17", "kind": "nowcast", "ref_period": "2025-11", "asof_date": "2025-11-17", "weekday": "Monday"},
    {"case_id": "degraded-2025-10", "kind": "official", "ref_period": "2025-10", "asof_date": "2025-11-20", "weekday": "Thursday"},
)
_CASES = {"synthetic": SYNTHETIC_CASES, "real": REAL_CASES}


def _resolve(path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else REPO / path


# -- inputs -----------------------------------------------------------------------


def synthetic_ecb(obs: pd.DataFrame) -> pd.DataFrame:
    """The six ECB reference series of the synthetic tier, derived from its H.10 rates (see the module text)."""
    wide = obs.pivot(index="obs_date", columns="series_id", values="value")
    usd = wide["DEXUSEU"]
    derived = {
        "ECB_EXR_USD": usd,
        "ECB_EXR_JPY": wide["DEXJPUS"] * usd,
        "ECB_EXR_GBP": usd / wide["DEXUSUK"],
        "ECB_EXR_CAD": wide["DEXCAUS"] * usd,
        "ECB_EXR_SEK": wide["DEXSDUS"] * usd,
        "ECB_EXR_CHF": wide["DEXSZUS"] * usd,
    }
    pieces = []
    for sid, series in derived.items():
        series = series.dropna().round(4)
        pieces.append(pd.DataFrame({"series_id": sid, "obs_date": series.index, "value": series.to_numpy(dtype=float)}))
    return pd.concat(pieces, ignore_index=True)


def load_tier_observations(tier: str, *, tiers_dir=TIERS_DIR) -> pd.DataFrame:
    """Long-format observations of a tier: the committed synthetic inputs plus derived ECB rates, or the recorded real inputs."""
    if tier == "synthetic":
        base = goldens.read_inputs(_resolve(tiers_dir) / "synthetic" / "inputs.csv")
        return pd.concat([base, synthetic_ecb(base)], ignore_index=True)
    if tier == "real":
        return liqio_inputs.load_observations(directory=_resolve(liqio_inputs.INPUTS_DIR))
    raise ValueError(f"unknown tier {tier!r}")


def _apply_cut(obs: pd.DataFrame, cut) -> pd.DataFrame:
    if not cut:
        return obs
    drop = (obs["series_id"] == cut["series_id"]) & (obs["obs_date"] > cut["after"])
    return obs[~drop].reset_index(drop=True)


# -- cases ------------------------------------------------------------------------


def _label(tier: str, case) -> str:
    if tier == "real":
        return modes.LABEL
    cut = case.get("cut")
    note = f"; {cut['series_id']} cut after {cut['after']}" if cut else ""
    return SYNTHETIC_LABEL + note


def build_case(case, obs, params, methodology_sha256, *, tier=None) -> dict:
    """One case file's content: the mode print for ``case`` from ``obs`` (all recorded observations).

    ``tier`` is ``"synthetic"`` or ``"real"`` (taken from the case list when omitted) and only
    decides the label. A case may carry a ``cut`` (a series dropped after a month).
    """
    if tier is None:
        tier = "synthetic" if case in SYNTHETIC_CASES else "real"
    weekday = date.fromisoformat(case["asof_date"]).strftime("%A")
    if weekday != case["weekday"]:
        raise ValueError(f"{case['case_id']}: {case['asof_date']} is a {weekday}, expected {case['weekday']}")
    result = modes.compute_print(
        _apply_cut(obs, case.get("cut")),
        params,
        kind=case["kind"],
        ref_period=case["ref_period"],
        asof=case["asof_date"],
        methodology_sha256=methodology_sha256,
    )
    return {
        "case_id": case["case_id"],
        "kind": case["kind"],
        "ref_period": case["ref_period"],
        "asof_date": case["asof_date"],
        "label": _label(tier, case),
        "methodology_sha256": methodology_sha256,
        "inputs_canonical": result["inputs_canonical"],
        "inputs_hash": result["inputs_hash"],
        "expected": {key: result[key] for key in EXPECTED_KEYS},
    }


def write_cases(tier, out_dir=None, *, only=None, params=None, methodology_sha256=None, tiers_dir=TIERS_DIR):
    """Write the case files of ``tier`` (``synthetic``, ``real`` or ``all``) and return their paths.

    ``out_dir`` defaults to ``<tiers_dir>/<tier>/cases``; with ``all`` it must be left out. ``only``
    limits the run to one case id.
    """
    if tier == "all":
        if out_dir is not None:
            raise ValueError("--tier all writes to the default directories only")
        paths = []
        for name in ("synthetic", "real"):
            paths += write_cases(name, only=only, params=params, methodology_sha256=methodology_sha256, tiers_dir=tiers_dir)
        return paths
    if tier not in _CASES:
        raise ValueError(f"unknown tier {tier!r}")
    selected = [c for c in _CASES[tier] if only is None or c["case_id"] == only]
    if not selected:
        return []
    if params is None:
        params, methodology_sha256 = load_methodology()
    obs = load_tier_observations(tier, tiers_dir=tiers_dir)
    target = _resolve(out_dir) if out_dir is not None else _resolve(tiers_dir) / tier / "cases"
    target.mkdir(parents=True, exist_ok=True)
    paths = []
    for case in selected:
        path = target / f"{case['case_id']}.json"
        path.write_text(goldens.dump_json(build_case(case, obs, params, methodology_sha256, tier=tier)), encoding="utf-8", newline="")
        paths.append(path)
    return paths


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Write the GLI v1.0 mode cases (flash, nowcast, degraded).")
    parser.add_argument("--tier", choices=("synthetic", "real", "all"), required=True)
    parser.add_argument("--only", help="write only this case id")
    args = parser.parse_args(argv)
    paths = write_cases(args.tier, only=args.only)
    if not paths:
        print(f"no case {args.only!r} in tier {args.tier}", file=sys.stderr)
        return 1
    for path in paths:
        print(f"wrote {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
