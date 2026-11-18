# %% [markdown]
# # 00 Calibration of the band trigger through the real pipeline (synthetic data only)
#
# Current vintage, brief phase 1 (notebook prototype), gate G2.
#
# Purpose (D-30, pre-registered in `research/phase1/preregistered.toml`, `[band_trigger.calibration]`):
# before any real index value is computed, measure how often the pre-registered band trigger
# (total-variation distance of the band shares against phase-randomised surrogates) says "met"
# on fresh data that has no band problem, namely independent stationary Gaussian AR(1) columns,
# when the surrogates and the scoring go through the real two-stage `liqindex` pipeline
# (`liqindex.pipeline.score_from_signals`, never a stand-in).
#
# What this notebook does not do: it computes no index value from real inputs. The real inputs
# are read only to find the last complete month, and so N and the series length `119 + N`.
#
# The rule that results is applied exactly as the pre-registered file words it
# (`on_failure`): the primary rule if both rejection rates are at most the pre-registered
# maximum, otherwise the pre-registered stricter rule with a rerun at its own per-replication
# threshold, otherwise "not determinable". This notebook applies a rule; it does not choose one.
# Every number is recorded by an executed cell into `research/phase1/results/calibration.json`.

# %%
import nbrun

nbrun.print_hashes()

# %%
import tomllib
from pathlib import Path

import g2stats
import pandas as pd
from liqindex import pipeline
from liqio import inputs
from liqio.methodology_file import load_methodology

res = nbrun.Results("00_calibration")

params = load_methodology()[0]
prereg = tomllib.loads(Path("research/phase1/preregistered.toml").read_text(encoding="utf-8"))
cal = prereg["band_trigger"]["calibration"]
edges = prereg["expected_band_shares"]["edges"]
expected = prereg["expected_band_shares"]["shares"]

frozen_ids = [spec["series_id"] for spec in params["inputs"].values()]
frozen_ids += [member["series_id"] for member in params["dollar_index"]["members"]]
obs = inputs.load_observations(frozen_ids)

history_end = pipeline.last_complete_month(obs, params)
first_print = params["calendar"]["first_print"]
n_prints = (pd.Period(history_end, freq="M") - pd.Period(first_print, freq="M")).n + 1
length = 119 + n_prints

print("history_end", history_end)
print("N (print months from", first_print, "):", n_prints)
print("series length 119 + N:", length)

res.record("history_end", history_end, cell="c02")
res.record("n_prints", n_prints, cell="c02")
res.record("length", length, cell="c02")
res.record("reps", cal["reps"], cell="c02")
res.record("surrogates_per_rep", cal["surrogates_per_rep"], cell="c02")
res.record("max_count_per_rep", cal["max_count_per_rep"], cell="c02")
res.record("fallback_max_count_per_rep", cal["fallback_max_count_per_rep"], cell="c02")
res.record("max_rejection_rate", cal["max_rejection_rate"], cell="c02")
res.record("seed", cal["seed"], cell="c02")


def score_fn(x):
    """Headline scores of the print months through the real two-stage pipeline."""
    return pipeline.score_from_signals(x, params)["score"]


def run(rho, max_count):
    return g2stats.calibrate(
        score_fn,
        rho=rho,
        reps=cal["reps"],
        surrogates=cal["surrogates_per_rep"],
        max_count=max_count,
        seed=cal["seed"],
        length=length,
        edges=edges,
        expected=expected,
    )


# %%
# Primary rule: max_count_per_rep, both pre-registered rho, through the real pipeline.
primary = {}
for rho in cal["rho"]:
    primary[rho] = run(rho, cal["max_count_per_rep"])
    out = primary[rho]
    print(f"rho {rho}: {out['rejections']} rejections in {out['reps']} replications, rate {out['rate']:.4f}")

res.record("rate_rho_0_5", primary[0.5]["rate"], cell="c03")
res.record("rejections_rho_0_5", primary[0.5]["rejections"], cell="c03")
res.record("rate_rho_0_9", primary[0.9]["rate"], cell="c03")
res.record("rejections_rho_0_9", primary[0.9]["rejections"], cell="c03")

# %%
# on_failure, exactly as the pre-registered file words it.
limit = cal["max_rejection_rate"]
fallback = {}
if all(primary[rho]["rate"] <= limit for rho in cal["rho"]):
    selected_rule = "primary"
    max_count_2000 = prereg["band_trigger"]["max_count"]
else:
    for rho in cal["rho"]:
        fallback[rho] = run(rho, cal["fallback_max_count_per_rep"])
        out = fallback[rho]
        print(f"fallback rho {rho}: {out['rejections']} rejections in {out['reps']}, rate {out['rate']:.4f}")
    if all(fallback[rho]["rate"] <= limit for rho in cal["rho"]):
        selected_rule = "fallback"
        max_count_2000 = cal["fallback_max_count"]
    else:
        selected_rule = "not_determinable"
        max_count_2000 = None

print("selected_rule:", selected_rule)
print("max_count for the 2000-surrogate band trigger:", max_count_2000)

for rho, label in ((0.5, "0_5"), (0.9, "0_9")):
    res.record(f"fallback_rate_rho_{label}", fallback[rho]["rate"] if fallback else None, cell="c04")
    res.record(f"fallback_rejections_rho_{label}", fallback[rho]["rejections"] if fallback else None, cell="c04")
res.record("selected_rule", selected_rule, cell="c04")
res.record("max_count", max_count_2000, cell="c04")

# %% [markdown]
# ## What was run and how to read it
#
# - Cell c02 finds `history_end`, N and the length `119 + N` from the recorded inputs, with no index value computed.
# - Cell c03 is the primary calibration: `reps` replications at each pre-registered rho, each with `surrogates_per_rep`
#   surrogates, the trigger met at `max_count_per_rep`. The rejection rates are `rate_rho_0_5` and `rate_rho_0_9`.
# - Cell c04 applies the pre-registered `on_failure` rule and records `selected_rule` (`primary`, `fallback` or
#   `not_determinable`) and `max_count`, the count threshold for the 2000-surrogate band trigger in notebook 01
#   (`null` when the verdict is not determinable, in which case notebook 01 shows only the descriptive intervals).
#
# The numbers are in `research/phase1/results/calibration.json`, each with the cell that wrote it. The test
# `research/phase1/tests/test_calibration_result.py` recomputes `selected_rule` from the recorded rates and the
# thresholds of the pre-registered file. A rate at or below the pre-registered maximum says the trigger rarely cries
# wolf on stationary data of this length; it does not say the trigger has power against a real band problem.

# %% [markdown] sources

# %%
res.write("research/phase1/results/calibration.json")
print("wrote research/phase1/results/calibration.json")
