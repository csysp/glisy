# %% [markdown]
# # 04 Flash, nowcast and degraded prints
#
# What this notebook does, in plain words. GLI v1.0 has three kinds of print. An **official**
# print needs every input and uses the Federal Reserve H.10 exchange rates. A **flash** (first
# Monday of the next month) and a weekly **nowcast** (every Monday) are made earlier, from
# whatever has been published: they use ECB reference rates, they carry an input that has not been
# published yet (at its last three-month average growth), and they are scored against the
# yardstick (medians and MADs) frozen at the latest official month. Every print says which inputs
# were carried, partly observed or stale, and what share of the weight was fresh. The rules are
# the `[modes]` tables of `methodology/gli-v1.0.toml`; the code is `research/phase1/liqindex/modes.py`
# and it reuses the formula's own stage functions (D-16, RI-1).
#
# **pseudo-real-time, current vintage.** The inputs are the history as downloaded on the pull
# date, not as it stood in the past. A past flash or nowcast keeps an observation only if its
# publication date (observation date plus the lag recorded in Phase 1) is on or before the as-of
# date, so nothing that was not yet published is used; but later revisions of what was published
# cannot be removed. Every result below carries that label (D-13, D-32).
#
# RI-3 and RI-4 (the service's flash and nowcast jobs) are delivered in GSD Phase 4. The rules are
# pinned here, in six golden cases (`tests/golden/gli-v1.0/*/cases/`), as inputs to the freeze.
# The sub-sections: the three real cases (cell c04), and the error of flash and nowcast against
# the later official print of the same month, as pre-registered (cells c06 and c07).

# %%
import nbrun

nbrun.print_hashes()

# %%
import tomllib

import numpy as np
import pandas as pd

import cases
from liqindex import modes, pipeline
from liqio.methodology_file import load_methodology

params, digest = load_methodology()
with open("research/phase1/preregistered.toml", "rb") as fh:
    prereg = tomllib.load(fh)
definition = prereg["diagnostics"]["mode_errors"]

obs = cases.real_obs(params)  # recorded publisher inputs, current vintage, with publication dates
history_end = pipeline.last_complete_month(obs, params)  # last month every input has, at current vintage
history = pipeline.compute_monthly(obs, params, end=history_end)  # the official history that flash and nowcast are scored against
res = nbrun.Results("04_modes")
print("history_end", history_end, "official prints with a score", int(history["score"].notna().sum()))
print("methodology sha256", digest)
print("pre-registered mode-error definition:", definition["definition"])

# %% [markdown]
# ## The three real cases
#
# Flash for October 2025 on Monday 2025-11-03; nowcast on Monday 2025-11-17 (reference month
# November 2025); and an official print for October 2025 on Thursday 2025-11-20, before the
# US M2 and euro area M2 values for October are published (2025-11-27), so those two are carried
# and named. Each is pinned with the canonical bytes of the inputs it consumed and their SHA-256.

# %%
real_cases = {}
for case_definition in cases.REAL_CASES:
    case = cases.build_case(case_definition, obs, params, digest)
    e = case["expected"]
    ref = case["ref_period"]
    later_official = history.loc[pd.Period(ref, freq="M"), "score"]
    real_cases[case["case_id"]] = {
        "kind": case["kind"],
        "ref_period": ref,
        "asof_date": case["asof_date"],
        "label": case["label"],
        "score": e["score"],
        "display": e["display"],
        "band": e["band"],
        "fresh_weight_share": e["fresh_weight_share"],
        "carried": e["carried"],
        "partial": e["partial"],
        "stale": e["stale"],
        "degraded": e["degraded"],
        "yardstick_month": e["yardstick_month"],
        "weight_sensitive": e["weight_sensitive"],
        "inputs_hash": case["inputs_hash"],
        "official_score_at_current_vintage": None if pd.isna(later_official) else float(later_official),
    }
    print(
        f"{case['case_id']}: {case['kind']} {ref} as of {case['asof_date']} -> score {e['display']} ({e['band']}), "
        f"fresh weight {e['fresh_weight_share']:.3f}, carried {e['carried']}, partial {e['partial']}, stale {e['stale']}, "
        f"later official {later_official:.1f}, label '{case['label']}'"
    )
res.record("real_cases", real_cases, cell="c04")

# %% [markdown]
# ## Flash and nowcast against the later official print
#
# Pre-registered (`research/phase1/preregistered.toml`, `[diagnostics.mode_errors]`, committed
# before any index value was computed): for every month M from 2016-01 to the last complete
# month, the flash on the first Monday of M+1 and the nowcast on every Monday of M, each made
# pseudo-real-time (cell c06), against the official print of M at current vintage. The difference
# is the mode's score minus the official score, in index points. Reported: count, mean, standard
# deviation (sample, n-1), mean absolute error, 5th, 50th and 95th percentiles and the share
# of prints in the same band as the official print (cell c07). A print that cannot be made at its
# as-of date is listed with its reason, not dropped silently.

# %%
first_month = definition["first_month"]
percentiles = definition["percentiles"]
months = [str(p) for p in history.index if first_month <= str(p) <= history_end and not pd.isna(history.loc[p, "score"])]
rows, failed = [], []
for month in months:
    official = history.loc[pd.Period(month, freq="M")]
    plan = [("flash", cases.mondays_of(cases.next_month(month))[0], 0)]
    plan += [("nowcast", day, number) for number, day in enumerate(cases.mondays_of(month), start=1)]
    for kind, asof, number in plan:
        try:
            printed = modes.compute_print(
                obs, params, kind=kind, ref_period=month, asof=asof, methodology_sha256=digest, with_inputs=False
            )
        except ValueError as error:
            failed.append({"kind": kind, "ref_period": month, "asof_date": asof, "reason": str(error)})
            continue
        rows.append(
            {
                "kind": kind,
                "ref_period": month,
                "asof_date": asof,
                "monday_number": number,
                "score": printed["score"],
                "band": printed["band"],
                "official_score": float(official["score"]),
                "official_band": str(official["band"]),
                "difference": printed["score"] - float(official["score"]),
                "same_band": printed["band"] == str(official["band"]),
                "degraded": printed["degraded"],
                "partial": printed["partial"],
                "fresh_weight_share": printed["fresh_weight_share"],
            }
        )
print("months", len(months), "first", months[0], "last", months[-1])
print("prints made", len(rows), "failed", len(failed))
print({reason: sum(1 for f in failed if f["reason"] == reason) for reason in sorted({f["reason"] for f in failed})})

# %%
def summarise(sub):
    d = np.array([r["difference"] for r in sub], dtype=float)
    if len(d) == 0:
        return {"count": 0}
    lo, mid, hi = np.percentile(d, percentiles)
    return {
        "count": int(len(d)),
        "mean": float(d.mean()),
        "std": float(d.std(ddof=1)) if len(d) > 1 else None,
        "mae": float(np.abs(d).mean()),
        "p5": float(lo),
        "p50": float(mid),
        "p95": float(hi),
        "same_band_share": float(np.mean([r["same_band"] for r in sub])),
        "mean_fresh_weight_share": float(np.mean([r["fresh_weight_share"] for r in sub])),
        "degraded_share": float(np.mean([r["degraded"] for r in sub])),
        "partial_share": float(np.mean([bool(r["partial"]) for r in sub])),
    }


mode_errors = {
    "definition": definition["definition"],
    "difference": "mode score minus official score, index points; std is the sample standard deviation (n-1); percentiles are linear interpolation",
    "first_month": first_month,
    "last_month": months[-1],
    "label": "pseudo-real-time, current vintage",
    "flash": summarise([r for r in rows if r["kind"] == "flash"]),
    "nowcast": summarise([r for r in rows if r["kind"] == "nowcast"]),
    "nowcast_by_monday_of_month": {str(n): summarise([r for r in rows if r["kind"] == "nowcast" and r["monday_number"] == n]) for n in (1, 2, 3, 4, 5)},
}
for name in ("flash", "nowcast"):
    s = mode_errors[name]
    print(
        f"{name}: n={s['count']} mean {s['mean']:.2f} sd {s['std']:.2f} MAE {s['mae']:.2f} "
        f"p5 {s['p5']:.2f} p50 {s['p50']:.2f} p95 {s['p95']:.2f} same band {s['same_band_share']:.3f} "
        f"degraded {s['degraded_share']:.3f} partial {s['partial_share']:.3f} mean fresh weight {s['mean_fresh_weight_share']:.3f}"
    )
for number, s in mode_errors["nowcast_by_monday_of_month"].items():
    if s["count"]:
        print(f"nowcast, Monday {number} of the month: n={s['count']} MAE {s['mae']:.2f} mean {s['mean']:.2f} same band {s['same_band_share']:.3f}")
res.record("mode_errors", mode_errors, cell="c07")
res.record("mode_error_rows", rows, cell="c07")
res.record("mode_error_failed", failed, cell="c07")
res.record("history_end", history_end, cell="c07")

# %% [markdown]
# ## What the distribution shows
#
# Every figure below is printed by the cell named next to it; the same numbers are in
# `research/phase1/results/04_modes.json`. All results are pseudo-real-time, current vintage.
#
# * **Coverage (cell c06).** 129 months (2016-01 to 2026-09), one flash and four or five nowcasts
#   for each: 690 prints, none failed. Every print is degraded (cell c07, degraded share 1.000):
#   at a flash or nowcast date the monthly inputs of the reference month are never published, so
#   they are always carried. The euro area balance sheet is partly observed in 42.6 percent of
#   flashes and in every nowcast (partial share, cell c07): its latest Friday position is
#   published on the Tuesday, after the Monday as-of date. The mean fresh-weight share is 0.552
#   for the flash and 0.530 for the nowcast, so about half of the composite weight sits on
#   carried inputs.
# * **Flash against the official print (cell c07).** Mean difference -0.19 points, standard
#   deviation 6.36, mean absolute error 4.46; the 5th, 50th and 95th percentiles are -8.94, 0.00
#   and 11.74; 76.0 percent of the 129 flashes fall in the same band as the official print.
# * **Nowcast against the official print (cell c07).** Mean -0.35, standard deviation 8.39, mean
#   absolute error 5.20; percentiles -11.74, -0.12 and 13.97; 75.2 percent in the same band
#   (561 nowcasts). Later Mondays are closer: the mean absolute error is 5.98 for the first
#   Monday of the month, 5.52, 4.99 and 4.73 for the next three, and 4.05 for the fifth (45
#   nowcasts only).
# * **The three real cases (cell c04).** The flash for October 2025 scored 31.2 (Neutral) against
#   29.4 for the later official print; the nowcast for November 2025 on 2025-11-17 scored 25.9
#   (Tightening) against 31.2 for the later official November print, a miss of 5.3 points that
#   also crosses a band edge; the degraded official October print scored 28.9 with us_m2 and ea_m2
#   carried, against 29.4 once they were published.
#
# What this does not show. The errors are for current-vintage data, so they leave out the effect
# of revisions and are a lower bound on real-time error. The nowcasts of one month share the same
# official target and mostly the same carried inputs, so 690 prints are not 690 independent
# observations; 129 months is the better guide to how much to trust the percentiles. The
# difference mixes four things this diagnostic does not separate: carried inputs, the 28-day
# average against the calendar-month average, ECB reference rates against H.10, and a frozen
# against a window yardstick. Whether an error of this size is acceptable for a flash or a
# nowcast is a question for gate G2, not something this notebook decides.

# %% [markdown] sources

# %%
res.write("research/phase1/results/04_modes.json")
print("wrote research/phase1/results/04_modes.json", len(res.values), "values")
