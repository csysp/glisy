# %% [markdown]
# # 03 Diagnostics (plan 02-12)
#
# The pre-registered diagnostics of gate G2 beyond band frequencies, correlations and the
# 2020 distortion (D-18, D-33), measured on the recorded inputs at **current vintage**
# (D-13). Definitions and thresholds are read from `[diagnostics.*]` in
# `research/phase1/preregistered.toml`, whose hash is printed in the first code cell.
# Every diagnostic is **reported, not applied**: no threshold below is a floor or an
# adjustment of the index (D-05), and the methodology file is read only. The dollar pillar
# is the "synthetic dollar index".
#
# Not measured here: the 2020 distortion and the sanity episodes (notebook `01_history`) and
# the flash and nowcast error distribution (notebook `04_modes`); cell c31 records pointers
# to them. Every finding below cites the cell that produced it.

# %%
import nbrun

nbrun.print_hashes()

# %%
import json
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

import diagnostics
from liqindex import pipeline
from liqio import inputs
from liqio.methodology_file import load_methodology

with open("research/phase1/preregistered.toml", "rb") as fh:
    prereg = tomllib.load(fh)
diag = prereg["diagnostics"]

params, methodology_sha = load_methodology()
obs = inputs.load_observations()
history_end = pipeline.last_complete_month(obs, params)
frame = pipeline.compute_monthly(obs, params, end=history_end)
x = frame[["x1", "x2", "x3"]]
prints = frame.index[frame["official"]]
bands = params["bands"]["names"]
results = nbrun.Results("03_diagnostics")
print("history end", history_end, "| print months", len(prints), prints[0], "to", prints[-1])

# %% [markdown]
# ## Effective weights
#
# For each print window, `EW_i = w_i cov(z_i, C) / var(C)` over the 120 in-window values
# (population moments), using the in-window clipped `z` and the composite `C` that the
# pipeline's own stage functions give on the same window. Nominal weights are 0.40, 0.35,
# 0.25.

# %%
ew = diagnostics.effective_weights(frame, x, params)
ew["note"] = (
    "population moments over the 120 in-window values of each print window; the shares of a window sum to 1; "
    "windows ending at official print months only"
)
results.record("effective_weights", ew, cell="c04")
print("nominal", ew["nominal"])
for key in ("mean", "min", "max"):
    print(key, [round(v, 4) for v in ew[key]])
print("windows", ew["n_windows"], "| undefined", ew["undefined"], "| max |sum-1|", ew["max_abs_sum_minus_one"])

# %% [markdown]
# **Finding (cell c04).** Over the 153 print windows (2014-01 to 2026-09) the effective
# weights average 0.510, 0.384 and 0.106 for pillars 1, 2 and 3, against the nominal 0.40,
# 0.35 and 0.25. Pillar 1 stays above its nominal weight in every window (0.440 to 0.610),
# pillar 3, the synthetic dollar index, stays below its nominal weight in every window
# (-0.021 to 0.180), and pillar 2 ranges from 0.302 to 0.458. The three shares of every
# window sum to 1 (largest deviation 3.3e-16, cell c04). Measured on the frozen method, the
# index behaves like a blend of roughly 51, 38 and 11 percent; nothing is changed because of
# it (D-05).

# %% [markdown]
# ## MAD floor and clip share
#
# Smallest `1.4826 * MAD` per pillar over the print windows and the share of windows below
# the flag of 0.002 (a reporting flag, never a floor). Clip share: print months with
# `|z_i(t)| = 3` and with `|Z(t)| = 3`, and clipped in-window `z` over all print windows.

# %%
mf = diagnostics.mad_floor(frame, x, params, threshold=diag["mad_floor"]["flag_threshold"])
own = (params["normalisation"]["mad_scale"] * frame.loc[prints, ["mad1", "mad2", "mad3"]]).min().to_numpy()
assert np.allclose(mf["min"], own, rtol=0, atol=1e-15), "the diagnostic windows differ from the pipeline's"
mf["unit"] = diag["mad_floor"]["unit"]
mf["note"] = "a reporting flag only; no floor is applied to the index (D-05)"
results.record("mad_floor", mf, cell="c07")
print("min 1.4826*MAD per pillar", [round(v, 6) for v in mf["min"]], "in", mf["min_month"])
print("share of windows below", mf["threshold"], [round(v, 4) for v in mf["share_below"]], "| zero-MAD windows", mf["zero_mad_windows"])

# %%
cs = diagnostics.clip_share(frame, x, params)
clip = params["normalisation"]["clip"]
own_t = (frame.loc[prints, ["z1", "z2", "z3"]].abs() >= clip).mean().to_numpy()
assert np.allclose(cs["z_t_share"], own_t), "z_i(t) clip share differs from the pipeline's columns"
own_z = (frame.loc[prints, "Z"].abs() >= clip).mean()
assert abs(cs["Z_share"] - own_z) < 1e-15, "Z(t) clip share differs from the pipeline's column"
cs["Z_count"] = int((frame.loc[prints, "Z"].abs() >= clip).sum())
cs["n_print_months"] = int(len(prints))
cs["note"] = diag["clip_share"]["note"]
results.record("clip_share", cs, cell="c08")
print("share of print months with |z_i(t)| = 3", [round(v, 4) for v in cs["z_t_share"]])
print("share with |Z(t)| = 3", round(cs["Z_share"], 4), "(", cs["Z_count"], "months )")
print("share of in-window z clipped", [round(v, 4) for v in cs["window_z_share"]])

# %% [markdown]
# **Findings (cells c07 and c08).** The smallest `1.4826 * MAD` is 0.0448 for pillar 1 (window
# ending 2014-09), 0.0096 for pillar 2 (2017-09) and 0.0648 for pillar 3 (2025-06); all are
# above the 0.002 flag, so no print window is below the flag and none has a MAD of zero
# (cell c07). `z_i(t)` is at the clip of 3 in 5.2 percent of print months for pillar 1 and 3.9
# percent for pillar 2, and never for pillar 3; `|Z(t)| = 3` in 8 of the 153 print months
# (5.2 percent; cell c08). Over all print windows 6.0, 4.0 and 0.6 percent of the in-window `z`
# of pillars 1, 2 and 3 are clipped (cell c08). The flag is reported only; no floor or extra
# clip is applied.

# %% [markdown]
# ## China dominance
#
# Level shares of `M` and `R` at 2025 FX, each term's contribution to `g(M)` and `g(R)` (an
# exact additive split, so the contributions sum to `g`; the pre-registered wording
# `share(t-12) * g_j` is recorded beside it), and the headline with `cn_m2` and
# `cn_pboc_assets` removed from `M` and `R` with every stage recomputed.

# %%
cd = diagnostics.china_dominance(obs, params, end=history_end)
nc = cd["without_china"]
china = {"M": "cn_m2", "R": "cn_pboc_assets"}
dominance = {}
for name in ("M", "R"):
    block = cd[name]
    gap = (block["contribution"].sum(axis=1) - frame[f"g.{name}"]).abs().max()
    assert gap < 1e-12, f"contributions do not sum to g({name}): {gap}"
    share, contribution = block["level_share"], block["contribution"].loc[prints]
    weight = contribution.abs().div(contribution.abs().sum(axis=1), axis=0)
    mean_g = float(frame.loc[prints, f"g.{name}"].mean())
    dominance[name] = {
        "regions": block["regions"],
        "level_share_at": {
            m: {c: float(share.loc[pd.Period(m, freq="M"), c]) for c in share.columns}
            for m in ("2004-01", "2014-01", "2020-01", history_end)
        },
        "mean_level_share_over_prints": {c: float(v) for c, v in share.loc[prints].mean().items()},
        "mean_contribution_over_prints": {c: float(v) for c, v in contribution.mean().items()},
        "mean_g_over_prints": mean_g,
        "china_share_of_mean_g": float(contribution[china[name]].mean() / mean_g),
        "china_mean_share_of_absolute_contributions": float(weight[china[name]].mean()),
        "china_largest_absolute_contributor_share_of_prints": float((weight.idxmax(axis=1) == china[name]).mean()),
        "simple_wording_max_abs_gap": float((block["simple_contribution"].loc[prints] - contribution).abs().max().max()),
        "exact_sum_max_abs_gap": float(gap),
    }
base, rerun = frame.loc[prints], nc.loc[prints]
assert rerun["score"].notna().all()
delta = (rerun["score"] - base["score"]).abs()
dominance["headline_without_china"] = {
    "n_print_months": int(len(prints)),
    "mean_abs_score_difference": float(delta.mean()),
    "max_abs_score_difference": float(delta.max()),
    "max_abs_score_difference_month": str(delta.idxmax()),
    "share_of_months_in_a_different_band": float((rerun["band"] != base["band"]).mean()),
    "band_shares_with_china": {b: float((base["band"] == b).mean()) for b in bands},
    "band_shares_without_china": {b: float((rerun["band"] == b).mean()) for b in bands},
    "mean_score_with_china": float(base["score"].mean()),
    "mean_score_without_china": float(rerun["score"].mean()),
    "r_x1_with_without": float(base["x1"].corr(rerun["x1"])),
    "r_x2_with_without": float(base["x2"].corr(rerun["x2"])),
    "last_print": {
        "month": str(prints[-1]),
        "score_with_china": float(base["score"].iloc[-1]),
        "score_without_china": float(rerun["score"].iloc[-1]),
    },
}
dominance["note"] = (
    "level shares at constant 2025 FX; contribution is an exact additive split of the log growth (LMDI) so it sums to "
    "g(M) and g(R); the pre-registered share(t-12) * g_j is in simple_wording_max_abs_gap; nothing is applied to the index"
)
results.record("china_dominance", dominance, cell="c11")
for name in ("M", "R"):
    d = dominance[name]
    print(name, "mean level share over prints", {k: round(v, 3) for k, v in d["mean_level_share_over_prints"].items()})
    print(name, "China share of mean g", round(d["china_share_of_mean_g"], 3), "| mean share of absolute contributions", round(d["china_mean_share_of_absolute_contributions"], 3))
h = dominance["headline_without_china"]
print("headline without China: mean abs diff", round(h["mean_abs_score_difference"], 2), "max", round(h["max_abs_score_difference"], 2), "in", h["max_abs_score_difference_month"])
print("different band in", round(h["share_of_months_in_a_different_band"], 3), "of months; r(x1)", round(h["r_x1_with_without"], 3), "r(x2)", round(h["r_x2_with_without"], 3))
print("band shares with", {k: round(v, 3) for k, v in h["band_shares_with_china"].items()})
print("band shares without", {k: round(v, 3) for k, v in h["band_shares_without_china"].items()})

# %% [markdown]
# **Findings (cell c11).** At constant 2025 FX China M2 is on average 43.1 percent of `M` over
# the print months (15.9 percent at 2004-01, 49.7 percent at 2026-09), and China M2 is the
# largest absolute contributor to `g(M)` in 90.2 percent of print months; its contribution is
# 58.4 percent of the average `g(M)` and 59.7 percent of the average absolute contributions.
# The PBOC is 36.6 percent of `R` on average, 21.9 percent of the average `g(R)` and the
# largest contributor in 7.2 percent of print months. With `cn_m2` and `cn_pboc_assets`
# removed and every stage recomputed, the headline differs from the frozen one by 12.8 score
# points on average (largest 43.7, in 2016-07), 34.0 percent of print months fall in a
# different band, and the last print (2026-09) is 38.9 against 29.7. `x1` and `x2` with and
# without China correlate at 0.976 and 0.930. Band shares with and without China, in percent:
# Crunch 35.9 and 31.4, Tightening 24.2 and 13.7, Neutral 26.1 and 35.9, Expanding 2.0 and
# 3.3, Abundant 11.8 and 15.7. This is a sensitivity measurement; the index keeps China in.

# %% [markdown]
# ## Month-of-year seasonality of the six-month M2 leg
#
# For each unadjusted M2 series, `2 ln(L_t / L_(t-6))` over the growth span (2004-01 to the
# history end); `R2` is the between-month-of-year sum of squares over the total. China January
# and February are listed separately (Chinese New Year timing).

# %%
seasonal = {}
for name in ("us_m2", "ea_m2", "jp_m2", "cn_m2"):
    leg = diagnostics.m2_six_month_leg(frame[f"agg.{name}"], start=params["calendar"]["growth_start"])
    seasonal[name] = diagnostics.seasonality_r2(leg)
record = {
    "series": seasonal,
    "china_january": seasonal["cn_m2"]["january"],
    "china_february": seasonal["cn_m2"]["february"],
    "reason": diag["seasonality"]["reason"],
    "note": "six-month leg of the monthly M2 level in native currency (scale and FX cancel in the log ratio)",
}
results.record("seasonality", record, cell="c14")
for name, s in seasonal.items():
    print(name, "R2", round(s["r2"], 4), "n", s["n"], s["first"], "to", s["last"])
for label in ("china_january", "china_february"):
    print(label, {k: round(v, 5) for k, v in record[label].items() if k != "n"})

# %% [markdown]
# **Findings (cell c14).** Month of year explains 29.5 percent of the variance of the six-month
# leg of Japan M2, 19.9 percent for China M2, 4.2 percent for US M2 and 1.9 percent for euro
# area M2 (273 months each, 2004-01 to 2026-09). The January effect for China M2 is +0.0120 and
# the February effect +0.0096 against the all-month mean of the leg (23 Januaries and 23
# Februaries each); the other months of China are in the results file. The leg is not
# seasonally adjusted anywhere in the method and nothing is adjusted here.

# %% [markdown]
# ## Growth steps (no adjustment)
#
# Monthly or weekly log changes within two months either side of each date; the step month is
# marked and nothing is altered. The robust z puts the step change on the scale of all changes
# of the same series (1.4826 times MAD, median removed). For China and the PBOC the definition
# notes printed with the tables are quoted from `census_pboc.json`.

# %%
st = diag["steps"]
census = json.loads(Path("research/phase1/inputs/census_pboc.json").read_text(encoding="utf-8"))
census_notes = census["definition_checks"]["notes_by_topic"]
census_jumps = census["definition_checks"]["jumps_reported_not_adjusted"]
weekly = inputs.read_series("ea_eurosystem_assets")
weekly = pd.Series([float(v) for _, v in weekly], index=[d for d, _ in weekly])
us_range = [str(p) for p in pd.period_range(*st["us_m2"], freq="M")]
steps = {
    "euro_area": {
        "ea_m2_monthly": diagnostics.growth_steps(frame["agg.ea_m2"], st["euro_area"]),
        "ea_eurosystem_assets_weekly": diagnostics.growth_steps(weekly, st["euro_area"]),
        "note": "the ECB data carries no break flags (docs/SOURCES.md); no adjustment applied",
    },
    "us_m2": {
        "months": us_range,
        "series": diagnostics.growth_steps(frame["agg.us_m2"], us_range),
        "note": st["us_m2_kind"],
    },
    "china_m2": {
        "series": diagnostics.growth_steps(frame["agg.cn_m2"], st["china_m2"]),
        "definition_notes": {
            "2011-10": census_notes["housing_fund_deposits_2011_10"]["first_match"],
            "2018-01": census_notes["money_market_funds_2018_01"]["first_match"],
        },
        "note": st["china_m2_note"],
    },
    "pboc_assets": {
        "series": diagnostics.growth_steps(frame["agg.cn_pboc_assets"], st["pboc_assets"]),
        "definition_notes": {
            "2017-01": census_notes["net_basis_2017"]["first_match"],
            "2021-08": census_notes["sdr_allocation_2021_08"]["first_match"],
        },
        "note": st["pboc_assets_note"],
    },
}
for series_name, jumps in (("cn_m2", "china_m2"), ("cn_pboc_assets", "pboc_assets")):
    mine = {e["month"]: e["step_log_change"] for e in steps[jumps]["series"]["steps"]}
    for entry in census_jumps[series_name]:
        if entry["month"] in mine:
            assert abs(mine[entry["month"]] - entry["log_change"]) < 1e-6, (series_name, entry["month"])
results.record("steps", steps, cell="c17")


def show(label, result):
    for entry in result["steps"]:
        z = entry["step_robust_z"]
        print(label, entry["month"], "step change", None if entry["step_log_change"] is None else round(entry["step_log_change"], 5), "robust z", None if z is None else round(z, 2))


show("ea_m2", steps["euro_area"]["ea_m2_monthly"])
show("ea_assets", steps["euro_area"]["ea_eurosystem_assets_weekly"])
show("us_m2", steps["us_m2"]["series"])
show("cn_m2", steps["china_m2"]["series"])
show("cn_assets", steps["pboc_assets"]["series"])

# %% [markdown]
# **Findings (cell c17; no adjustment applied).** Euro area M2 shows no step at 2015-01
# (change +0.0045, robust z 0.14), 2023-01 (-0.0069, z -2.22) or 2026-01 (+0.0004, z -0.71).
# Weekly Eurosystem assets have large changes in the enlargement months 2015-01 (largest weekly
# change +0.0301, z 5.36) and 2026-01 (+0.0253, z 4.48) but not in 2023-01 (-0.0082, z -1.59);
# the ECB data carries no break flags, so these changes cannot be attributed to the
# enlargements from this data. US M2 rises by +0.0628 in 2020-04 (z 10.62), +0.0381 in 2020-05
# (z 6.12), +0.0188 in 2020-06 (z 2.59) and +0.0081 in 2020-07 (z 0.65); the May 2020
# reclassification is not separable from the pandemic surge here. China M2 changes by +0.0367
# in 2011-10 (z 3.05) and +0.0179 in 2018-01 (z 0.95). PBOC total assets change by +0.0132 in
# 2017-01 (z 0.34) and -0.0027 in 2021-08 (z -0.75), so the 2017 net basis and the August 2021
# SDR allocation (recorded in the table note as 267.9 billion yuan under other foreign
# assets) do not stand out as jumps. The table notes for these four dates, quoted in Chinese in
# the results file, say respectively: housing provident fund centre deposits and some
# non-deposit institutions' deposits are included in M2 from 2011-10; the money market fund
# part of M2 is measured differently from 2018-01; accounts relating to international financial
# organisations are shown on a net basis from 2017; the IMF SDR allocation raised SDR holdings
# in 2021-08. The four changes for China and the PBOC agree with the census values of plan
# 02-03 to six decimals (asserted in cell c17).

# %% [markdown]
# ## Robust-to-plain scale ratio, weight sensitivity and the five-Wednesday effect
#
# `1.4826 * MAD / sd` per pillar per window end (about 1 for Gaussian data, below 1 for fat
# tails); the share of print months flagged weight-sensitive (the base and the two variant
# weights are not all in one band); and the spread of month-to-month log changes of the US net
# liquidity level `F` in four-Wednesday and five-Wednesday months.

# %%
rp = diagnostics.robust_plain_ratio(frame, x, params)
rp["note"] = "population standard deviation (ddof 0) over each print window"
results.record("robust_plain_ratio", rp, cell="c20")
for key in ("mean", "min", "median", "max"):
    print("robust/plain", key, [round(v, 3) for v in rp[key]])

# %%
ws = diagnostics.weight_sensitivity(frame)
results.record("weight_sensitivity", ws, cell="c21")
print("weight-sensitive print months", ws["n_flagged"], "of", ws["n_print"], "=", round(ws["share"], 4))

# %%
fw = {
    "all_months": diagnostics.five_wednesday_effect(frame["F"]),
    "print_months": diagnostics.five_wednesday_effect(frame["F"].loc[pd.Period("2013-12", freq="M") :]),
    "note": "F is a monthly mean of Wednesday values; changes are classified by the Wednesday count of the later month",
}
results.record("five_wednesday_effect", fw, cell="c22")
for span in ("all_months", "print_months"):
    r = fw[span]
    print(span, "4-Wednesday n", r["four"]["n"], "sd", round(r["four"]["sd"], 5), "| 5-Wednesday n", r["five"]["n"], "sd", round(r["five"]["sd"], 5), "| ratio", round(r["sd_ratio_five_over_four"], 3))

# %% [markdown]
# **Findings (cells c20, c21 and c22).** The ratio of `1.4826 * MAD` to the plain standard
# deviation averages 0.593, 0.809 and 0.957 for pillars 1, 2 and 3 over the print windows
# (ranges 0.315 to 0.922, 0.627 to 1.075 and 0.858 to 1.087), so the robust scale is well
# below the plain one for pillar 1 (cell c20). 33 of the 153 print months (21.6 percent) are
# flagged weight-sensitive (cell c21). Month-to-month log changes of `F` are about twice as
# spread in five-Wednesday months as in four-Wednesday months: standard deviation 0.0608 over
# 99 changes against 0.0263 over 185 changes for all months, and 0.0398 over 54 against 0.0216
# over 99 from 2013-12 (ratios 2.31 and 1.84; cell c22). The cause is not examined here.

# %% [markdown]
# ## Japan M2 definition step
#
# The BOJ M2 series starts at 2003-04; the frozen default uses the discontinued M2+CDs values
# for 2003-01 to 2003-03 (D-26, a working reading; K33 stays open). The ratio of the two
# definitions at 2003-04 comes from the inputs file and the Phase 0 BOJ fixture. The
# counterfactual that rescales the three months by that ratio is a measurement only.

# %%
fixture = diagnostics.read_m2cds_fixture("tests/fixtures/boj/data_md02_m2cds_start.csv")
jp_inputs = dict(inputs.read_series("jp_m2"))
for month in params["inputs"]["jp_m2"]["definition_step_months"]:
    assert float(jp_inputs[month]) == fixture[month], "inputs hold the M2+CDs values for the step months"
jp = diagnostics.japan_m2_step(
    obs, params, frame, end=history_end, m2cds_2003_04=fixture["2003-04"], months=diag["japan_m2_step"]["months"]
)
jp["fixture"] = "tests/fixtures/boj/data_md02_m2cds_start.csv"
results.record("japan_m2_step", jp, cell="c25")
print("M2 2003-04", jp["m2_2003_04"], "M2+CDs 2003-04", jp["m2cds_2003_04"], "ratio", round(jp["ratio"], 6))
print("effect on g(M)", {k: round(v, 6) for k, v in jp["effect_gM"].items()})
print("pillar-2 scale", {k: round(v, 5) for k, v in jp["scale"].items()})
print("effect over first-print scale", {k: round(v, 4) for k, v in jp["effect_over_scale"]["2014-01"].items()})
print("months inside the window ending 2014-01", jp["month_in_window"]["2014-01"])

# %% [markdown]
# **Findings (cell c25).** At 2003-04 BOJ M2 is 6,767,067 and the discontinued M2+CDs is
# 6,795,761 (units of 100 million yen), a ratio of 0.995778. Rescaling the three step months
# by that ratio would change `g(M)` by -0.000516, -0.000512 and -0.000508 at 2004-01, 2004-02
# and 2004-03 (the 12-month leg only; no other month is touched). Against the pillar-2 scale
# `1.4826 * MAD` of the first print window (ending 2014-01, 0.01325) that is -0.0389, -0.0386
# and -0.0384 of one scale unit, about 4 percent. The window ending 2014-01 starts at 2004-02,
# so it holds the last two of the three months; the warm-up window ending 2013-12 (scale
# 0.01346) holds all three. This is a measurement of the K33 choice, not an adjustment.

# %% [markdown]
# ## Legacy dollar-index level check
#
# D-11: the synthetic dollar index against the legacy transcript's 101.88 and 103.41, attempted
# only if their dates are determinable from files in this repository. The search reads only
# repository text (`docs/`, `BUILD_BRIEF.md`, `.planning/research/`) and fetches nothing.

# %%
legacy = diagnostics.legacy_level_check(
    Path.cwd(),
    obs=obs,
    params=params,
    levels=diag["legacy_level_check"]["legacy_levels"],
    skip=("docs/PROTOTYPE.md",),
)
legacy.pop("files_searched")
legacy["search_roots"] = list(diagnostics.LEGACY_ROOTS)
results.record("legacy_level_check", legacy, cell="c28")
print("status", legacy["status"])
print("reason", legacy.get("reason"))
print("level mentions without a date", legacy["mentions_without_a_date"])

# %% [markdown]
# **Finding (cell c28).** Not run. The two legacy levels appear 11 times in 3 repository files
# (`docs/GLI-design-report.md` and two files under `.planning/research/`), and no sentence
# that holds one of them also holds a calendar date naming a day, so the date of the legacy
# level is not determinable from this repository (D-11). No synthetic dollar index level was
# compared with 101.88 or 103.41 and no result is claimed either way. The direction of the
# dollar pillar is tested separately on synthetic data.

# %% [markdown]
# ## Pointers
#
# Pre-registered diagnostics reported by other notebooks.

# %%
pointer = "research/phase1/results/{}.json"
results.record(
    "distortion_2020",
    {"reported_in": "01_history", "results_file": pointer.format("01_history"), "note": "plan 02-09"},
    cell="c31",
)
results.record(
    "sanity_episodes",
    {"reported_in": "01_history", "results_file": pointer.format("01_history"), "note": "plan 02-09"},
    cell="c31",
)
results.record(
    "mode_errors",
    {"reported_in": "04_modes", "results_file": pointer.format("04_modes"), "note": "plan 02-10"},
    cell="c31",
)
print("pointers recorded for distortion_2020, sanity_episodes, mode_errors")

# %% [markdown] sources

# %%
results.write("research/phase1/results/03_diagnostics.json")
print("wrote", len(results.values), "values")
