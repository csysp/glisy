# %% [markdown]
# # 04 Flash, nowcast and official-with-missing-input prints
#
# Purpose. The `[modes.*]` tables of `methodology/gli-v1.0.toml` define three kinds of print: official
# (H.10 rates, every input), flash (first Monday after month M, ECB reference rates) and a weekly nowcast
# (ECB reference rates, 28-day window). This notebook runs `liqindex.modes` (which calls the formula's own
# stage functions; there is no second formula path) on the recorded inputs and reports two things:
# the three real mode cases that are pinned in `tests/golden/gli-v1.0/real/cases/`, and the error of
# flash and nowcast prints against the later official print of the same month (the pre-registered
# `diagnostics.mode_errors` of `research/phase1/preregistered.toml`).
#
# Every number here is **pseudo-real-time, current vintage**: history is at current vintage, so an
# observation is kept only if its publication rule puts it on or before the as-of date, but later revisions
# cannot be removed (D-13, D-32). The nowcast and flash rules are working readings (K38 S7, K40) that go to
# gate G2; RI-3 and RI-4 (the live nowcast and flash) are delivered in GSD Phase 4, and these rules are pinned
# here as inputs to the freeze. No returns or price data is used or computed.

# %%
import nbrun

nbrun.print_hashes()

# %%
import calendar
import tomllib
from datetime import date

import numpy as np
import pandas as pd

import cases
from liqindex import modes, pipeline
from liqio.methodology_file import load_methodology

params, digest = load_methodology()
obs = cases.load_tier_observations("real")
with open("research/phase1/preregistered.toml", "rb") as fh:
    prereg = tomllib.load(fh)["diagnostics"]["mode_errors"]
results = nbrun.Results("04_modes")
print("observations:", len(obs), "series:", obs["series_id"].nunique())
print("pre-registered definition:", prereg["definition"])
print("first month:", prereg["first_month"], "percentiles:", prereg["percentiles"])

# %% [markdown]
# ## The three real cases
#
# Flash for reference month 2025-10 at Monday 2025-11-03, nowcast at Monday 2025-11-17 (reference month 2025-11),
# and the official print for 2025-10 at Thursday 2025-11-20, before the US M2 and euro area M2 releases for October,
# so those two inputs are carried and named. The official print of the same month from all current-vintage data is
# shown beside each for scale.

# %%
history_end = pipeline.last_complete_month(obs, params)
official = pipeline.compute_monthly(obs, params, end=history_end)
official_score = {str(p): float(s) for p, s in official["score"].items()}
official_band = {str(p): b for p, b in official["band"].items()}

real_cases = {}
for case in cases.REAL_CASES:
    built = cases.build_case(case, obs, params, digest, tier="real")
    e = built["expected"]
    ref = case["ref_period"]
    real_cases[case["case_id"]] = {
        "kind": case["kind"],
        "ref_period": ref,
        "asof_date": case["asof_date"],
        "label": built["label"],
        "score": e["score"],
        "display": e["display"],
        "band": e["band"],
        "variant_bands": {name: v["band"] for name, v in e["variants"].items()},
        "weight_sensitive": e["weight_sensitive"],
        "yardstick_month": e["yardstick_month"],
        "fresh_weight_share": e["fresh_weight_share"],
        "degraded": e["degraded"],
        "carried": e["carried"],
        "partial": e["partial"],
        "stale": e["stale"],
        "inputs_hash": built["inputs_hash"],
        "official_score_of_reference_month": official_score[ref],
        "official_band_of_reference_month": official_band[ref],
    }
    row = real_cases[case["case_id"]]
    print(
        f"{case['case_id']:>20}  as of {case['asof_date']}  score {row['display']:>5} {row['band']:<10} "
        f"official({ref}) {official_score[ref]:.1f} {official_band[ref]:<10} fresh weight {row['fresh_weight_share']:.3f}"
    )
    print(f"{'':>20}  carried {row['carried']} partial {row['partial']} stale {row['stale']} yardstick {row['yardstick_month']}")
results.record("real_cases", real_cases, cell="c04")
results.record("history_end", history_end, cell="c04")

# %% [markdown]
# ## The pre-registered mode-error diagnostic
#
# For every month M from the pre-registered first month to the last complete month, where ECB reference rates
# exist: the flash print on the first Monday of M+1 and the nowcast print on each Monday of M, each compared
# with the official print of M (all current-vintage data, H.10 rates). The difference is the mode score minus
# the official score; the band agreement is whether the two prints fall in the same band. A print that cannot
# be computed at its as-of date (for example a window with a missing month) is listed with its reason and is
# not counted. Nothing is tuned: the rules are those of the methodology file.

# %%
def mondays_in(month):
    year, mon = int(month[:4]), int(month[5:7])
    last = calendar.monthrange(year, mon)[1]
    return [date(year, mon, d) for d in range(1, last + 1) if date(year, mon, d).weekday() == 0]


records, not_computable = [], []


def add(kind, month, asof, monday_index):
    try:
        out = modes.compute_print(obs, params, kind=kind, ref_period=month, asof=asof.isoformat(), methodology_sha256=digest)
    except ValueError as error:
        not_computable.append({"kind": kind, "ref_period": month, "asof_date": asof.isoformat(), "reason": str(error)})
        return
    records.append(
        {
            "kind": kind,
            "ref_period": month,
            "asof_date": asof.isoformat(),
            "monday_index": monday_index,
            "mode_score": out["score"],
            "official_score": official_score[month],
            "diff": out["score"] - official_score[month],
            "mode_band": out["band"],
            "official_band": official_band[month],
            "same_band": out["band"] == official_band[month],
        }
    )


for period in pd.period_range(prereg["first_month"], history_end, freq="M"):
    month = str(period)
    add("flash", month, mondays_in(str(period + 1))[0], 0)
    for index, monday in enumerate(mondays_in(month), start=1):
        add("nowcast", month, monday, index)
print("months:", len(pd.period_range(prereg["first_month"], history_end, freq="M")))
print("computed prints:", len(records), "not computable:", len(not_computable))
for item in not_computable[:10]:
    print("  not computable:", item["kind"], item["ref_period"], item["asof_date"], item["reason"][:100])

# %%
def summarise(kind):
    chosen = [r for r in records if r["kind"] == kind]
    diffs = np.array([r["diff"] for r in chosen], dtype=float)
    return {
        "count": len(chosen),
        "mean": float(diffs.mean()),
        "std": float(diffs.std(ddof=1)),
        "mae": float(np.abs(diffs).mean()),
        "percentiles": {f"p{p}": float(np.percentile(diffs, p)) for p in prereg["percentiles"]},
        "same_band_share": float(np.mean([r["same_band"] for r in chosen])),
    }


mode_errors = {
    "definition": prereg["definition"],
    "first_month": prereg["first_month"],
    "last_month": history_end,
    "std_ddof": 1,
    "percentile_method": "linear interpolation between order statistics (numpy default)",
    "difference": "mode score minus the official score of the same month, score points",
    "flash": summarise("flash"),
    "nowcast": summarise("nowcast"),
    "records": records,
    "not_computable": not_computable,
}
results.record("mode_errors", mode_errors, cell="c07")
for kind in ("flash", "nowcast"):
    s = mode_errors[kind]
    print(
        f"{kind:>8}: n {s['count']}  mean {s['mean']:+.2f}  sd {s['std']:.2f}  mae {s['mae']:.2f}  "
        f"p5 {s['percentiles']['p5']:+.2f}  p50 {s['percentiles']['p50']:+.2f}  p95 {s['percentiles']['p95']:+.2f}  "
        f"same band {100 * s['same_band_share']:.1f}%"
    )

# %%
# Plain-language statements, built from the numbers above so that each is the output of an executed cell.
band_edges = params["bands"]["edges"]
lines = []
for kind in ("flash", "nowcast"):
    s = mode_errors[kind]
    direction = "above" if s["mean"] > 0 else "below"
    lines.append(
        f"{kind}: over {s['count']} prints the mode score is on average {abs(s['mean']):.2f} points {direction} the later "
        f"official score; the middle 90 percent of differences runs from {s['percentiles']['p5']:+.1f} to "
        f"{s['percentiles']['p95']:+.1f} points; the mean absolute difference is {s['mae']:.2f} points; "
        f"{100 * s['same_band_share']:.0f} percent of prints fall in the same band as the official print."
    )
by_monday = {}
for index in range(1, 6):
    chosen = [r for r in records if r["kind"] == "nowcast" and r["monday_index"] == index]
    if chosen:
        by_monday[str(index)] = {
            "count": len(chosen),
            "mae": float(np.mean([abs(r["diff"]) for r in chosen])),
            "same_band_share": float(np.mean([r["same_band"] for r in chosen])),
        }
        lines.append(
            f"nowcast on Monday number {index} of the month: {len(chosen)} prints, mean absolute difference "
            f"{by_monday[str(index)]['mae']:.2f} points, same band {100 * by_monday[str(index)]['same_band_share']:.0f} percent."
        )
lines.append(f"band edges are {band_edges}; a difference of the size of the mean absolute difference can cross an edge.")
lines.append("not pre-registered: the split by Monday number is descriptive only and decides nothing.")
for line in lines:
    print(line)
results.record("nowcast_by_monday", by_monday, cell="c08")
results.record("statements", lines, cell="c08")

# %% [markdown]
# ## What the distribution shows
#
# The summary statistics of the pre-registered diagnostic are the output of cell c07 and are stored in
# `research/phase1/results/04_modes.json` under `mode_errors` with every per-month difference, so any figure can be
# recomputed (a unit test does so). Cell c08 prints the plain-language reading of those numbers: the sign and size of
# the average difference, how wide the middle 90 percent of differences is, and how often a flash or a nowcast lands in
# the same band as the later official print. Read them with three limits in mind. History is at current vintage, so
# the prints are pseudo-real-time and the revisions that a live print would have met are not in this error. The ECB
# reference rates stand in for H.10 on flash and nowcast days, and in this error they are the real ones, so the rate
# difference is part of what is measured. The carried inputs (US M2, euro area M2 and others published after the
# as-of date) grow at their last three-month average rate by rule, so the error includes that rule. The distribution
# is a description for the owner at gate G2; it adopts nothing and tunes nothing.

# %% [markdown] sources

# %%
results.write("research/phase1/results/04_modes.json")
print("wrote research/phase1/results/04_modes.json")
