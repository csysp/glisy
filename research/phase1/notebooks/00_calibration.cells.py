# %% [markdown]
# # 00 Calibration of the pre-registered band trigger through the real pipeline
#
# Purpose (D-30, V-19). The band trigger of gate G2 asks whether the realised band shares of the
# headline are "far from" the expected shares 16/15/38/15/16. The rule is pre-registered in
# `research/phase1/preregistered.toml`: the total-variation distance of the realised shares from the
# expected shares, tested against phase-randomised surrogates of the three pillar signals, each run
# through the full two-stage pipeline. Before that rule is applied to the first real index values, this
# notebook measures its false-alarm rate on fresh **synthetic** stationary data (three independent
# Gaussian AR(1) columns at rho 0.5 and 0.9), through `liqindex.pipeline.score_from_signals`, which is
# the real standardise, composite, second-stage and band code and never a stand-in.
#
# What this notebook does not do: it computes **no real index value**. The real inputs are read only
# to find `history_end` (the last month in which every frozen input has a complete value, by the
# methodology's own `history_end_rule`) and N (the number of print months from 2014-01), because the
# pre-registered length of the synthetic series is `119 + N`. It reads no returns or price series and
# makes no network call.
#
# What happens next is fixed in the pre-registered file and applied mechanically here: if the rejection
# rate at either rho exceeds the pre-registered maximum, the stricter fallback count is calibrated once
# with the same seeds; if that still fails the band-trigger verdict is "not determinable" and only the
# descriptive intervals are shown. Nothing is chosen after seeing the result. Every number below comes
# from a cell that was run; the cell that computed it is named in the results file (D-21, D-14).

# %%
import nbrun

nbrun.print_hashes()

# %%
import tomllib

import pandas as pd
from liqindex import pipeline
from liqio import inputs
from liqio.methodology_file import load_methodology

import g2stats

results = nbrun.Results("00_calibration")

params, methodology_sha = load_methodology()
with open("research/phase1/preregistered.toml", "rb") as fh:
    prereg = tomllib.load(fh)
trigger = prereg["band_trigger"]
cal = trigger["calibration"]
edges = prereg["expected_band_shares"]["edges"]
expected = prereg["expected_band_shares"]["shares"]

series = [spec["series_id"] for spec in params["inputs"].values()]
series += [member["series_id"] for member in params["dollar_index"]["members"]]
observations = inputs.load_observations(series)

history_end = pipeline.last_complete_month(observations, params)
n_prints = (pd.Period(history_end, "M") - pd.Period(params["calendar"]["first_print"], "M")).n + 1
length = (params["normalisation"]["window"] - 1) + n_prints

print(f"history_end {history_end} (current vintage), first print {params['calendar']['first_print']}")
print(f"N = {n_prints} print months; surrogate series length = {params['normalisation']['window'] - 1} + N = {length}")

results.record("history_end", history_end, cell="c02")
results.record("n_prints", n_prints, cell="c02")
results.record("length", length, cell="c02")
results.record("score_fn", "liqindex.pipeline.score_from_signals bound to the methodology params (full two-stage pipeline)", cell="c02")
results.record("primary_max_count_per_rep", cal["max_count_per_rep"], cell="c02")
results.record("fallback_max_count_per_rep", cal["fallback_max_count_per_rep"], cell="c02")
results.record("max_rejection_rate", cal["max_rejection_rate"], cell="c02")
results.record("reps", cal["reps"], cell="c02")
results.record("surrogates_per_rep", cal["surrogates_per_rep"], cell="c02")
results.record("seed", cal["seed"], cell="c02")
results.record("rho_values", cal["rho"], cell="c02")


def score_fn(x):
    """Headline scores of the print months for a (T by 3) array of pillar signals."""
    return pipeline.score_from_signals(x, params)["score"]


def run_calibration(max_count_per_rep):
    out = {}
    for rho in cal["rho"]:
        out[rho] = g2stats.calibrate(
            score_fn,
            rho=rho,
            reps=cal["reps"],
            surrogates=cal["surrogates_per_rep"],
            max_count=max_count_per_rep,
            seed=cal["seed"],
            length=length,
            edges=edges,
            expected=expected,
        )
    return out


def rho_key(rho):
    return "rho_" + str(rho).replace(".", "_")


# %%
# Primary rule: max_count_per_rep out of surrogates_per_rep surrogates, reps replications per rho.
primary = run_calibration(cal["max_count_per_rep"])
for rho, outcome in primary.items():
    print(
        f"rho {rho}: {outcome['rejections']} rejections in {outcome['reps']} replications, "
        f"rate {outcome['rate']:.4f} at max_count_per_rep {outcome['max_count']} "
        f"(limit {cal['max_rejection_rate']})"
    )
    results.record("primary_" + rho_key(rho), outcome, cell="c03")
    results.record("rate_" + rho_key(rho), outcome["rate"], cell="c03")

# %%
# on_failure, applied exactly as written in the pre-registered file.
limit = cal["max_rejection_rate"]
primary_passes = all(outcome["rate"] <= limit for outcome in primary.values())
fallback = None
if primary_passes:
    selected_rule = "primary"
    max_count = trigger["max_count"]
else:
    fallback = run_calibration(cal["fallback_max_count_per_rep"])
    for rho, outcome in fallback.items():
        print(
            f"fallback rho {rho}: {outcome['rejections']} rejections in {outcome['reps']} replications, "
            f"rate {outcome['rate']:.4f} at max_count_per_rep {outcome['max_count']}"
        )
    if all(outcome["rate"] <= limit for outcome in fallback.values()):
        selected_rule = "fallback"
        max_count = cal["fallback_max_count"]
    else:
        selected_rule = "not_determinable"
        max_count = None

results.record("primary_passes", primary_passes, cell="c04")
results.record("fallback_rerun", fallback is not None, cell="c04")
for rho in cal["rho"]:
    results.record(
        "fallback_" + rho_key(rho), None if fallback is None else fallback[rho], cell="c04"
    )
    results.record(
        "fallback_rate_" + rho_key(rho), None if fallback is None else fallback[rho]["rate"], cell="c04"
    )
results.record("selected_rule", selected_rule, cell="c04")
results.record("max_count", max_count, cell="c04")
results.record("surrogates_for_real_trigger", trigger["surrogates"], cell="c04")

if selected_rule == "primary":
    print(f"selected rule: primary; the band trigger on the real history uses max_count {max_count} of {trigger['surrogates']} surrogates")
elif selected_rule == "fallback":
    print(f"selected rule: fallback; the primary rate exceeded {limit}; the band trigger uses max_count {max_count} of {trigger['surrogates']} surrogates")
else:
    print("selected rule: not_determinable; the band-trigger verdict is not determinable and only the descriptive intervals are shown")

# %% [markdown] sources

# %%
results.write("research/phase1/results/calibration.json")
print("wrote research/phase1/results/calibration.json")
