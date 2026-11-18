# %% [markdown]
# # 03 Diagnostics for gate G2 (brief phase 1, plan 02-12)
#
# What this notebook is: the diagnostics that `research/phase1/preregistered.toml` lists under
# `[diagnostics.*]` (D-18, D-33), measured on the recorded inputs of `research/phase1/inputs/` by
# the frozen GLI v1.0 formula (`methodology/gli-v1.0.toml`). Everything is **current vintage**:
# the history as published on the pull date, not point-in-time vintages (D-13).
#
# What it is not: a change to the index. Every number below is **reported**; none is applied to
# the formula, no threshold acts as a floor or an adjustment, and nothing is recommended here
# (D-05). The owner judges at gate G2. The dollar pillar is the "synthetic dollar index".
#
# Where the other pre-registered diagnostics are reported: the 2020 distortion and the sanity
# episodes in `01_history` (results `01_history.json`), the flash and nowcast error distribution
# in `04_modes` (results `04_modes.json`). This notebook records pointers to them.
#
# Every number is written to `research/phase1/results/03_diagnostics.json` with the id of the
# cell that produced it; the lines printed below cite their cell as `[cell cNN]`.

# %% [markdown] sources

# %%
import json
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

import nbrun

nbrun.print_hashes()
res = nbrun.Results("03_diagnostics")

# %%
import diagnostics as dg
from liqindex import pipeline, stages
from liqio.inputs import load_observations
from liqio.methodology_file import load_methodology

params, methodology_digest = load_methodology()
pre = tomllib.loads(Path("research/phase1/preregistered.toml").read_text(encoding="utf-8"))
dpre = pre["diagnostics"]
obs = load_observations()
history_end = pipeline.last_complete_month(obs, params)
frame = pipeline.compute_monthly(obs, params, end=history_end)
official = frame["official"].to_numpy(dtype=bool)
x_frame = frame[["x1", "x2", "x3"]]


def say(text, cell):
    print(f"{text} [cell {cell}]")


context = {
    "vintage": "current vintage",
    "history_end": history_end,
    "first_print": str(frame.index[official][0]),
    "last_print": str(frame.index[official][-1]),
    "n_official_prints": int(official.sum()),
    "window": params["normalisation"]["window"],
    "nominal_weights": params["weights"]["base"],
}
res.record("run_context", context, cell="c03")
say(
    f"frozen run on the recorded inputs: {context['n_official_prints']} official prints, "
    f"{context['first_print']} to {context['last_print']} (history_end {history_end})",
    "c03",
)

# %% [markdown]
# ## Effective weights (D-18)
#
# For the window ending at each print month, `EW_i = w_i cov(z_i, C) / var(C)` over the 120
# in-window values, population moments, with the in-window z and C that stage one and stage two
# produce on the same windows the pipeline uses. The three shares of a window sum to 1. They are
# reported against the nominal 0.40, 0.35, 0.25; nothing is rebalanced (D-05). Finding: see the
# lines printed by cell c05 and the key `effective_weights` of the results file.

# %%
ew = dg.effective_weights(frame, x_frame, params)
assert ew["nominal"] == dpre["effective_weights"]["nominal"], "nominal weights differ from the pre-registered file"
res.record("effective_weights", ew, cell="c05")
for i, name in enumerate(("pillar 1", "pillar 2", "pillar 3")):
    say(
        f"effective weight {name}: mean {ew['mean'][i]:.4f}, min {ew['min'][i]:.4f}, max {ew['max'][i]:.4f}, "
        f"nominal {ew['nominal'][i]:.2f}",
        "c05",
    )
say(f"windows {ew['n_windows']}, degenerate {ew['n_degenerate']}, largest |sum - 1| {ew['max_abs_sum_error']:.2e}", "c05")

# %% [markdown]
# ## MAD floor (D-18)
#
# The smallest `1.4826 * MAD` of each pillar (and of the composite) over the print windows, and
# the share of windows below the pre-registered 0.002 (0.2 percentage points of blended annualised
# log growth). The 0.002 is a **reporting flag read from the pre-registered file**. It is not a floor
# and is not applied to the calculation. A window with MAD 0 has z = 0 under the methodology's
# own rule. Finding: cell c07.

# %%
mf = dg.mad_floor(frame, x_frame, params, flag_threshold=dpre["mad_floor"]["flag_threshold"])
res.record("mad_floor", mf, cell="c07")
for name in ("x1", "x2", "x3", "C"):
    e = mf[name]
    say(
        f"smallest scaled MAD {name}: {e['min_scaled_mad']:.5f} (window ending {e['min_period']}); "
        f"windows below {mf['flag_threshold']}: {e['n_below']} of {mf['n_windows']} ({e['share_below']:.3f})",
        "c07",
    )

# %% [markdown]
# ## Clip share (D-18)
#
# How often the clip at plus or minus 3 binds: the share of print months with |z_i(t)| = 3 per
# pillar and with |Z(t)| = 3 (scores 0.135 and 99.865, which the displayed headline shows as 0.1
# and 99.9), and the share of clipped in-window z over all print windows. Finding: cell c09.

# %%
cs = dg.clip_share(frame, x_frame, params)
res.record("clip_share", cs, cell="c09")
for name in ("x1", "x2", "x3"):
    say(
        f"months with |z_{name}(t)| = {cs['clip']:.0f}: {cs['pillar_month_count'][name]} of {cs['n_print_months']} "
        f"({cs['pillar_month_share'][name]:.3f}); in-window clipped share {cs['in_window_share'][name]:.4f}",
        "c09",
    )
say(
    f"months with |Z(t)| = {cs['clip']:.0f}: {cs['composite_month_count']} of {cs['n_print_months']} "
    f"({cs['composite_month_share']:.3f}); in-window clipped share, all pillars {cs['in_window_share']['all']:.4f}",
    "c09",
)

# %% [markdown]
# ## Robust-versus-plain scale ratio (D-18)
#
# `1.4826 * MAD / sd` (population sd) of each pillar, for the window ending at each print month.
# About 1 when the window looks Gaussian; below 1 when outliers or a heavy tail inflate the plain
# spread. Reported per window end. Finding: cell c11.

# %%
rp = dg.robust_plain_ratio(frame, x_frame, params)
res.record("robust_plain_ratio", rp, cell="c11")
for name in ("x1", "x2", "x3"):
    say(
        f"robust-to-plain ratio {name}: mean {rp['mean'][name]:.3f}, min {rp['min'][name]:.3f}, "
        f"max {rp['max'][name]:.3f} over {rp['n_windows']} windows",
        "c11",
    )

# %% [markdown]
# ## Weight sensitivity (flagged by the pipeline)
#
# The share of print months in which the base, 45/35/20 and equal-weight sets are not all in the
# same band (the `weight_sensitive` column of the frozen run). Reported only. Finding: cell c13.

# %%
ws = dg.weight_sensitivity(frame)
res.record("weight_sensitivity", ws, cell="c13")
say(f"weight-sensitive print months: {ws['n_flagged']} of {ws['n_print_months']} ({ws['share']:.3f})", "c13")

# %% [markdown]
# ## China dominance (D-18)
#
# Level shares of `M` and `R` at 2025 FX; the contribution of each region to `g(M)` and of each
# bank to `g(R)`; and the headline with China (`cn_m2` in `M`, `cn_pboc_assets` in `R`) removed,
# every stage recomputed on a deep copy of the parameters. The contribution is the level share at
# the start of each growth leg times the term's own growth, scaled by one common factor per leg
# so the parts add up exactly to `g` (docstring of `diagnostics._decompose`); the literal
# pre-registered product share(t-12) times own growth is recorded beside it with its residual.
# Nothing is excluded from the frozen index. Finding: cell c15.

# %%
cd = dg.china_dominance(obs, params, end=history_end, frame=frame)
res.record("china_dominance", cd, cell="c15")
for block, china in (("M", "cn_m2"), ("R", "cn_pboc_assets")):
    share = cd["level_share"][block][china]
    contribution = cd["contribution"][block][china]
    say(
        f"{china} level share of {block} at 2025 FX: mean {share['mean']:.3f}, first print {share['first']:.3f}, "
        f"last print {share['last']:.3f}",
        "c15",
    )
    say(
        f"{china} contribution to g({block}): mean {contribution['mean']:.4f}, min {contribution['min']:.4f}, "
        f"max {contribution['max']:.4f}; ratio of sums to g({block}) {cd['china_share_of_growth'][block][china]:.3f}",
        "c15",
    )
    say(
        f"max |sum of contributions - g({block})| {cd['max_abs_decomposition_error'][block]:.1e}; literal "
        f"share(t-12) x own growth leaves a residual of mean {cd['share_t12_times_own_g'][block]['residual_mean']:.4f} "
        f"and max abs {cd['share_t12_times_own_g'][block]['residual_max_abs']:.4f}",
        "c15",
    )
wc = cd["without_china"]
say(
    f"headline without China over {wc['n_common']} prints: mean |difference| {wc['mean_abs_difference']:.2f}, "
    f"max |difference| {wc['max_abs_difference']:.2f} (at {wc['period_of_max_abs_difference']}), "
    f"in a different band in {wc['share_in_a_different_band']:.3f} of months",
    "c15",
)
say(
    "band shares frozen / without China: "
    + ", ".join(f"{n} {wc['band_shares_frozen'][n]:.3f} / {wc['band_shares_without_china'][n]:.3f}" for n in wc["band_shares_frozen"]),
    "c15",
)

# %% [markdown]
# ## Month-of-year seasonality of the six-month M2 leg (D-18)
#
# For each M2 series as recorded (unadjusted values as published), the six-month leg
# `2 ln(L_t / L_(t-6))` over its growth span from `calendar.growth_start`;
# `R2 = SS_between(month of year) / SS_total`. China January and February are listed separately
# (Chinese New Year timing). The reference value is the expectation of R2 when month of year
# explains nothing, `11 / (n - 1)`. Finding: cell c17.

# %%
six = params["growth"]["legs"][0]
assert six["lag"] == 6, "the first growth leg is the six-month leg"
growth_start = params["calendar"]["growth_start"]
seasonality = {"leg": {"annualisation": six["annualisation"], "lag": six["lag"], "start": growth_start}, "series": {}}
for name in ("us_m2", "ea_m2", "jp_m2", "cn_m2"):
    leg = dg.six_month_leg(frame[f"agg.{name}"], start=growth_start, annualisation=six["annualisation"], lag=six["lag"])
    result = dg.seasonality_r2(leg)
    result["r2_if_month_of_year_explains_nothing"] = 11.0 / (result["n"] - 1)
    seasonality["series"][name] = result
    say(
        f"{name}: R2 {result['r2']:.3f} over {result['n']} months ({result['first']} to {result['last']}); "
        f"reference if month of year explains nothing {result['r2_if_month_of_year_explains_nothing']:.3f}",
        "c17",
    )
china = seasonality["series"]["cn_m2"]["by_month"]
seasonality["china_listed_separately"] = {"January": china["01"], "February": china["02"]}
assert dpre["seasonality"]["list_separately"] == ["China January", "China February"]
res.record("seasonality", seasonality, cell="c17")
for label, key in (("January", "01"), ("February", "02")):
    say(
        f"China {label}: {china[key]['n']} legs, mean {china[key]['mean']:.4f}, effect against the all-month mean "
        f"{china[key]['effect']:.4f}",
        "c17",
    )

# %% [markdown]
# ## Growth steps, reported with no adjustment (D-18, D-33)
#
# Log changes within two months either side of each date, for the monthly series and the weekly
# assets series, with the step month marked: euro area M2 (monthly) and Eurosystem assets (weekly)
# around 2015-01, 2023-01 and 2026-01; US M2 over 2020-04 to 2020-07 (the May 2020 reclassification);
# China M2 around 2011-10 and 2018-01; PBOC total assets around 2017-01 and 2021-08. For China and
# the PBOC the definition notes printed in the recorded tables are quoted from
# `research/phase1/inputs/census_pboc.json` (Chinese text as recorded; the English reading is the
# executor's, not a source statement). No value is altered or adjusted. Finding: cell c19.

# %%
census = json.loads(Path("research/phase1/inputs/census_pboc.json").read_text(encoding="utf-8"))
notes = census["definition_checks"]["notes_by_topic"]
readings = {
    "housing_fund_deposits_2011_10": (
        "From October 2011 the money supply includes deposits of housing provident fund centres and deposits of "
        "non-deposit financial institutions at deposit-taking financial institutions."
    ),
    "money_market_funds_2018_01": (
        "In January 2018 the central bank refined the statistical method for the money-market-fund part of the money "
        "supply, replacing money-market-fund deposits (including certificates of deposit) with money-market funds held "
        "by non-deposit-institution sectors; money and quasi-money data from 2017 in the table are the updated comparable data."
    ),
    "net_basis_2017": (
        "From 2017, local-currency accounts related to international financial organisations are shown as net positions."
    ),
    "sdr_allocation_2021_08": (
        "In August 2021, because the IMF made an SDR allocation, China's SDR holdings rose; at the end-August SDR/RMB "
        "rate this is RMB 267.9 billion (2679 in units of 100 million yuan), booked in the end-August item 'other foreign assets'."
    ),
}


def quoted(topic):
    first = notes[topic]["first_match"]
    return {
        "topic": topic,
        "note_as_recorded": first["note"],
        "reading_en": readings[topic],
        "reading_is": "the executor's reading, not a source statement",
        "fixture": first["fixture"],
        "tables_with_a_matching_note": notes[topic]["tables_with_a_matching_note"],
    }


def by_month(series, months):
    return {m: dg.growth_steps(series, [m]) for m in months}


spre = dpre["steps"]
us_range = [str(p) for p in pd.period_range(spre["us_m2"][0], spre["us_m2"][1], freq="M")]
weekly_ea = obs.loc[obs["series_id"] == "ea_eurosystem_assets"].set_index("obs_date")["value"]
steps = {
    "euro_area": {
        "ea_m2_monthly": by_month(frame["agg.ea_m2"], spre["euro_area"]),
        "ea_eurosystem_assets_weekly": by_month(weekly_ea, spre["euro_area"]),
    },
    "us_m2": {"months": us_range, "result": dg.growth_steps(frame["agg.us_m2"], us_range)},
    "china_m2": {
        "months": spre["china_m2"],
        "result": by_month(frame["agg.cn_m2"], spre["china_m2"]),
        "definition_notes": [quoted("housing_fund_deposits_2011_10"), quoted("money_market_funds_2018_01")],
        "pre_registered_note": spre["china_m2_note"],
    },
    "pboc_assets": {
        "months": spre["pboc_assets"],
        "result": by_month(frame["agg.cn_pboc_assets"], spre["pboc_assets"]),
        "definition_notes": [quoted("net_basis_2017"), quoted("sdr_allocation_2021_08")],
        "pre_registered_note": spre["pboc_assets_note"],
    },
    "adjustment_applied": False,
}
res.record("steps", steps, cell="c19")


def show(label, result):
    step = result["step_max_abs"]
    near = result["neighbour_median_abs"]
    say(
        f"{label}: largest |log change| in the step month(s) {step:.4f}; median |log change| of the other "
        f"{result['frequency']} rows within two months {near:.4f}",
        "c19",
    )


for series_name, per_month in steps["euro_area"].items():
    for month, result in per_month.items():
        show(f"{series_name} around {month}", result)
show("us_m2 over 2020-04 to 2020-07", steps["us_m2"]["result"])
for month, result in steps["china_m2"]["result"].items():
    show(f"cn_m2 around {month}", result)
for month, result in steps["pboc_assets"]["result"].items():
    show(f"cn_pboc_assets around {month}", result)

# %% [markdown]
# ## The five-Wednesday effect (RESEARCH A5)
#
# The standard deviation of month-to-month log changes of the US net liquidity level `F` in
# months with four Wednesdays against months with five. The monthly value of each weekly US input
# is the mean of the Wednesday observations in the month, so a fifth Wednesday changes the number
# of terms in the mean. The monthly `M` level is shown as a control (its monthly values do not
# depend on the number of Wednesdays). Finding: cell c21.

# %%
fw = {
    "F": dg.five_wednesday_effect(frame["F"]),
    "M_control": dg.five_wednesday_effect(frame["M"]),
}
res.record("five_wednesday_effect", fw, cell="c21")
for name, result in fw.items():
    say(
        f"{name}: sd of monthly log change {result['four']['sd']:.5f} in {result['four']['n']} four-Wednesday months, "
        f"{result['five']['sd']:.5f} in {result['five']['n']} five-Wednesday months "
        f"(ratio {result['sd_ratio_five_over_four']:.3f}); mean change {result['four']['mean']:.5f} / {result['five']['mean']:.5f}",
        "c21",
    )

# %% [markdown]
# ## The Japan M2 definition step (RESEARCH A4)
#
# The ratio of the two BOJ definitions at 2003-04 (M2+CDs from the Phase 0 fixture
# `tests/fixtures/boj/data_md02_m2cds_start.csv`, M2 from the inputs), the effect on `g(M)` at
# 2004-01 to 2004-03 of putting the three M2+CDs months on the M2 definition, and that effect
# divided by the pillar-2 `1.4826 * MAD` of the window ending at the first print. The
# counterfactual is a measurement only: it fabricates a value no source published and is not
# used. Finding: cell c23.

# %%
cds_text = Path("tests/fixtures/boj/data_md02_m2cds_start.csv").read_text(encoding="utf-8")
japan = dg.japan_m2_step(obs, params, cds_csv=cds_text, end=history_end, frame=frame, months=dpre["japan_m2_step"]["months"])
res.record("japan_m2_step", japan, cell="c23")
say(
    f"BOJ M2+CDs / M2 at 2003-04: {japan['m2_cds_2003_04']:.0f} / {japan['m2_2003_04']:.0f} = {japan['ratio_2003_04']:.5f}",
    "c23",
)
for row in japan["months"]:
    say(
        f"{row['month']}: effect on g(M) {row['effect_on_g_m']:.5f}; divided by the pillar-2 scale of the window "
        f"ending {japan['first_print']} ({japan['pillar2_scale_first_print']:.5f}) {row['effect_over_pillar2_scale']:.4f}",
        "c23",
    )
say(
    f"headline, counterfactual against frozen over {japan['headline']['n_common']} prints: max |difference| "
    f"{japan['headline']['max_abs_difference']:.4f} (at {japan['headline']['period_of_max_abs_difference']}), "
    f"band differs in {japan['headline']['share_in_a_different_band']:.3f} of months",
    "c23",
)

# %% [markdown]
# ## Legacy level check (D-11)
#
# The legacy transcript's dollar-index levels 101.88 and 103.41 are compared with the synthetic
# dollar index only if a text file of this repository (`docs/`, `BUILD_BRIEF.md`,
# `.planning/research/`) gives their dates in the same sentence. Nothing is fetched. Otherwise the
# check is recorded as not run, with the reason. Finding: cell c25.

# %%
legacy = dg.legacy_level_check(Path.cwd(), levels=dpre["legacy_level_check"]["legacy_levels"], obs=obs, params=params)
res.record("legacy_level_check", legacy, cell="c25")
say(f"legacy level check: {legacy['status']}", "c25")
if legacy["status"] == "not run":
    say(legacy["reason"], "c25")
    say("files naming a level without a date: " + ", ".join(legacy["files_naming_a_level_without_a_date"]), "c25")

# %% [markdown]
# ## Diagnostics reported elsewhere
#
# The 2020 distortion and the sanity episodes are measured on the history notebook `01_history`
# (plan 02-09); the flash and nowcast error distribution on `04_modes` (plan 02-10). They are not
# repeated here; the keys below point to them.

# %%
pointers = {
    "distortion_2020": ("01_history", "research/phase1/results/01_history.json"),
    "sanity_episodes": ("01_history", "research/phase1/results/01_history.json"),
    "mode_errors": ("04_modes", "research/phase1/results/04_modes.json"),
}
for key, (notebook, results_file) in pointers.items():
    res.record(
        key,
        {"pointer": notebook, "results_file": results_file, "reported_here": False},
        cell="c27",
    )
    say(f"{key}: reported in notebook {notebook} ({results_file})", "c27")

# %%
res.write("research/phase1/results/03_diagnostics.json")
print("wrote research/phase1/results/03_diagnostics.json")
