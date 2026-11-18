# %% [markdown]
# # 01 First real history of GLI v1.0 and the gate G2 measurements
#
# What was run. GLI v1.0 (the frozen methodology file, `methodology/gli-v1.0.toml`) is computed on the
# recorded publisher inputs under `research/phase1/inputs/` from 2003-01 to `history_end`, the last month
# in which every frozen input has a complete value. Official prints start in 2014-01; 2013-12 is computed
# as a warm-up row and is not an official print. Every value in this notebook is **current vintage**: the
# history as published on the pull date, not point-in-time vintages (D-13).
#
# Then the measurements that gate G2 asks for, each exactly as written in
# `research/phase1/preregistered.toml` before the first look: the band frequencies with moving-block
# bootstrap intervals (descriptive), the band trigger (surrogates through the full pipeline, with the
# rule that the real-pipeline calibration in notebook 00 selected), the correlation trigger and the other
# correlations, the 2020 distortion, the sanity episodes, the working-readings check (D-04) and one print
# recomputed by the independent plain-Python oracle. Each trigger is stated as met or not met with N.
#
# Reading rules. No number in this notebook is typed: each comes from a cell that was run and is recorded
# in `research/phase1/results/01_history.json` with the cell that computed it (D-21). Variants and
# diagnostics are reported, never adopted (D-05). The proposals the design report attaches to a met
# trigger are proposals for the owner at G2, not applied. No returns or price series is loaded, and no
# network call is made.

# %%
import nbrun

nbrun.print_hashes()

# %%
import json
import re
import tomllib

import goldens
import g2stats
import history_measures
import numpy as np
import pandas as pd
import plain_oracle
from IPython.display import Markdown, display
from liqindex import compare, pipeline, stages
from liqio import inputs
from liqio.methodology_file import load_methodology

results = nbrun.Results("01_history")

params, methodology_sha = load_methodology()
with open("research/phase1/preregistered.toml", "rb") as fh:
    prereg = tomllib.load(fh)
with open("research/phase1/results/calibration.json", encoding="utf-8") as fh:
    calibration = json.load(fh)["values"]

series = [spec["series_id"] for spec in params["inputs"].values()]
series += [member["series_id"] for member in params["dollar_index"]["members"]]
observations = inputs.load_observations(series)

history_end = pipeline.last_complete_month(observations, params)
frame = pipeline.compute_monthly(observations, params, end=history_end)
official = frame[frame["official"]]
n_prints = len(official)
edges = params["bands"]["edges"]
names = params["bands"]["names"]
window = params["normalisation"]["window"]

print(f"GLI v1.0, current vintage: inputs from {params['calendar']['inputs_start']}, history_end {history_end}")
print(f"months with a score: {int(frame['score'].notna().sum())}; official prints (N): {n_prints}")
print(f"first official print {official.index[0]}, last {official.index[-1]}; warm-up months {params['calendar']['warmup_months']}")

results.record("history_end", history_end, cell="c02")
results.record("n_prints", n_prints, cell="c02")
results.record("first_print", str(official.index[0]), cell="c02")
results.record("last_print", str(official.index[-1]), cell="c02")
results.record("months_with_score", int(frame["score"].notna().sum()), cell="c02")
results.record("warmup_months", params["calendar"]["warmup_months"], cell="c02")
results.record("band_names", names, cell="c02")
results.record("band_edges", edges, cell="c02")

# %%
# Monthly table: the warm-up row and every official print, current vintage.
variant_names = [k for k, v in params["weights"]["variants"].items() if isinstance(v, list)]
scored = frame[frame["score"].notna()]
table = []
for period, row in scored.iterrows():
    entry = {
        "period": str(period),
        "score": float(row["score"]),
        "display": str(row["display"]),
        "band": str(row["band"]),
        "sub1": float(row["sub1"]),
        "sub2": float(row["sub2"]),
        "sub3": float(row["sub3"]),
        "weight_sensitive": bool(row["weight_sensitive"]),
        "official": bool(row["official"]),
    }
    for name in variant_names:
        entry[f"score_{name}"] = float(row[f"score_{name}"])
        entry[f"band_{name}"] = str(row[f"band_{name}"])
    table.append(entry)
results.record("monthly_table", table, cell="c03")
results.record("weight_variant_names", variant_names, cell="c03")
shown = scored[["display", "band", "sub1", "sub2", "sub3", "weight_sensitive", "official"]].copy()
print(f"{len(table)} rows (the warm-up row 2013-12 and {n_prints} official prints); first and last 6:")
print(pd.concat([shown.head(6), shown.tail(6)]).to_string(float_format=lambda v: f"{v:.1f}"))
print("share of print months flagged weight-sensitive:", round(float(official["weight_sensitive"].mean()), 4))
results.record("weight_sensitive_share", float(official["weight_sensitive"].mean()), cell="c03")

# %%
# Charts (deterministic SVG, RESEARCH 7.4). Colours are an accessible categorical set; bands are drawn
# as thin edge lines plus the band names, no colour is needed to read the chart.
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

matplotlib.rcParams["svg.hashsalt"] = "gli-phase1"
matplotlib.rcParams["svg.fonttype"] = "none"
INK, MUTED = "#222222", "#767676"
BLUE, ORANGE, GREEN = "#0072B2", "#D55E00", "#009E73"

when = official.index.to_timestamp()

fig, ax = plt.subplots(figsize=(10, 4.6))
ax.plot(when, official["score"].to_numpy(), color=BLUE, linewidth=1.8)
for edge in edges:
    ax.axhline(edge, color=MUTED, linewidth=0.8, linestyle=(0, (4, 3)))
bounds = [0.0] + list(edges) + [100.0]
for name, lo, hi in zip(names, bounds[:-1], bounds[1:]):
    ax.text(when[-1], (lo + hi) / 2, "  " + name, va="center", ha="left", color=MUTED, fontsize=9)
ax.set_ylim(0, 100)
ax.set_xlim(when[0], when[-1])
ax.set_ylabel("GLI v1.0 headline (0 to 100)")
ax.set_title(f"GLI v1.0 headline, official prints {official.index[0]} to {official.index[-1]} (current vintage)", loc="left", color=INK, fontsize=11)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.subplots_adjust(right=0.88)
fig.savefig("docs/prototype/gli_history.svg", format="svg", metadata={"Date": None})
plt.close(fig)

fig, ax = plt.subplots(figsize=(10, 4.6))
labels = [
    ("z1", BLUE, "pillar 1, balance sheets (US net liquidity, foreign central banks)"),
    ("z2", ORANGE, "pillar 2, broad money"),
    ("z3", GREEN, "pillar 3, synthetic dollar index (sign reversed)"),
]
for col, colour, label in labels:
    ax.plot(when, official[col].to_numpy(), color=colour, linewidth=1.5, label=col + "  " + label)
clip = params["normalisation"]["clip"]
for level in (-clip, 0.0, clip):
    ax.axhline(level, color=MUTED, linewidth=0.8, linestyle=(0, (4, 3)) if level else "-")
ax.set_ylim(-clip - 0.2, clip + 0.2)
ax.set_xlim(when[0], when[-1])
ax.set_ylabel("pillar z (window-local robust z, clipped)")
ax.set_title(f"Pillar z at each print, {official.index[0]} to {official.index[-1]} (current vintage)", loc="left", color=INK, fontsize=11)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, frameon=False, fontsize=8)
fig.subplots_adjust(bottom=0.22)
fig.savefig("docs/prototype/pillars.svg", format="svg", metadata={"Date": None})
plt.close(fig)
print("wrote docs/prototype/gli_history.svg and docs/prototype/pillars.svg")
results.record("chart_files", ["docs/prototype/gli_history.svg", "docs/prototype/pillars.svg"], cell="c04")
results.record("chart_points", n_prints, cell="c04")

# %%
# Band frequencies with moving-block-bootstrap intervals (descriptive only, D-15).
expected = prereg["expected_band_shares"]["shares"]
bi = prereg["band_intervals"]
indicators = history_measures.band_indicators(official["score"].to_numpy(), edges)
counts = indicators.sum(axis=0)
shares = indicators.mean(axis=0)
tv_observed = g2stats.tv_distance(shares, expected)
intervals = {}
for block in [bi["block_length"]] + list(bi["sensitivity_block_lengths"]):
    intervals[block] = g2stats.mbb_band_ci(indicators, block=block, resamples=bi["resamples"], seed=bi["seed"])
rows = []
for k, name in enumerate(names):
    rows.append(
        {
            "band": name,
            "expected": expected[k],
            "count": int(counts[k]),
            "share": float(shares[k]),
            "b12": f"[{intervals[12]['lower'][k]:.3f}, {intervals[12]['upper'][k]:.3f}]",
            "b6": f"[{intervals[6]['lower'][k]:.3f}, {intervals[6]['upper'][k]:.3f}]",
            "b24": f"[{intervals[24]['lower'][k]:.3f}, {intervals[24]['upper'][k]:.3f}]",
        }
    )
print(f"band frequencies over N = {n_prints} official prints (current vintage); intervals are descriptive, anti-conservative, and never decide the trigger")
print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.3f}"))
print(f"total-variation distance of the realised shares from the expected shares: {tv_observed:.4f}")
results.record("band_counts", [int(v) for v in counts], cell="c05")
results.record("band_shares", [float(v) for v in shares], cell="c05")
results.record("band_shares_expected", expected, cell="c05")
results.record("tv_distance_observed", tv_observed, cell="c05")
results.record("band_intervals_b12", intervals[12], cell="c05")
results.record("band_intervals_b6", intervals[6], cell="c05")
results.record("band_intervals_b24", intervals[24], cell="c05")

# %%
# G2 band trigger: surrogates of x1..x3 through the full two-stage pipeline, under the rule selected by
# the real-pipeline calibration (notebook 00). The rule is applied, never chosen here.
trigger = prereg["band_trigger"]
rule_used = calibration["selected_rule"]["value"]
max_count = calibration["max_count"]["value"]
x_start = pd.Period(params["calendar"]["first_print"], "M") - (window - 1)
x_signals = frame.loc[x_start:, ["x1", "x2", "x3"]].to_numpy(dtype=float)
assert x_signals.shape[0] == (window - 1) + n_prints


def score_fn(x):
    return pipeline.score_from_signals(x, params)["score"]


observed_run = np.asarray(score_fn(x_signals), dtype=float)
observed_matches_frame = bool(np.allclose(observed_run, official["score"].to_numpy(), rtol=1e-12, atol=1e-12))
print(f"x1..x3 from {x_start} to {history_end}: {x_signals.shape[0]} months = {window - 1} + N; the pipeline on them reproduces the frame's prints: {observed_matches_frame}")
print(f"rule selected by the calibration: {rule_used}")

if rule_used == "not_determinable":
    band_trigger = {
        "skipped": "the calibration selected not_determinable, so the band-trigger verdict is not determinable; only the descriptive intervals are shown",
        "rule_used": rule_used,
    }
    band_trigger_met, tv_obs, count_ge, p_value = None, None, None, None
    print(band_trigger["skipped"])
else:
    band_trigger = g2stats.surrogate_trigger(
        x_signals,
        score_fn,
        edges=edges,
        expected=expected,
        surrogates=trigger["surrogates"],
        seed=trigger["seed"],
        max_count=max_count,
    )
    band_trigger["rule_used"] = rule_used
    band_trigger["surrogates"] = trigger["surrogates"]
    band_trigger["seed"] = trigger["seed"]
    band_trigger_met = bool(band_trigger["met"])
    tv_obs, count_ge, p_value = band_trigger["tv_obs"], band_trigger["count_ge"], band_trigger["p_value"]
    print(
        f"tv_obs {tv_obs:.4f}; surrogate distances at least that large: {count_ge} of {trigger['surrogates']} "
        f"(rule {rule_used}: met iff at most {max_count}); Monte Carlo p = {p_value:.4f}"
    )
    q = band_trigger["tv_star_quantiles"]
    print(f"surrogate distance quantiles p05 {q['p05']:.4f}, p50 {q['p50']:.4f}, p95 {q['p95']:.4f}")
results.record("rule_used", rule_used, cell="c06")
results.record("band_trigger", band_trigger, cell="c06")
results.record("band_trigger_met", band_trigger_met, cell="c06")
results.record("tv_obs", tv_obs, cell="c06")
results.record("count_ge", count_ge, cell="c06")
results.record("p_value", p_value, cell="c06")
results.record("band_trigger_observed_matches_frame", observed_matches_frame, cell="c06")

# %%
# Correlation trigger and the other correlations (pre-registered: block 12, 10000 resamples, seed 20261120).
ct = prereg["correlation_trigger"]
block, resamples, corr_seed = (int(v) for v in re.search(r"block (\d+), (\d+) resamples, seed (\d+)", ct["interval"]).groups())
r_z12 = g2stats.mbb_corr_ci(official["z1"], official["z2"], block=block, resamples=resamples, seed=corr_seed)
correlation_trigger_met = bool(r_z12["r"] > ct["threshold"])
growth = frame.loc[pd.Period(params["calendar"]["growth_start"], "M") :]
r_x12 = g2stats.mbb_corr_ci(growth["x1"], growth["x2"], block=block, resamples=resamples, seed=corr_seed)
r_z13 = g2stats.mbb_corr_ci(official["z1"], official["z3"], block=block, resamples=resamples, seed=corr_seed)
r_z23 = g2stats.mbb_corr_ci(official["z2"], official["z3"], block=block, resamples=resamples, seed=corr_seed)
for label, out in (("r(z1, z2)", r_z12), ("r(x1, x2) from growth start", r_x12), ("r(z1, z3)", r_z13), ("r(z2, z3)", r_z23)):
    print(f"{label} = {out['r']:.4f}, 95% block-bootstrap interval [{out['lower']:.4f}, {out['upper']:.4f}], N = {out['n']}, undefined resamples {out['undefined']}")
print(f"correlation trigger (r(z1, z2) > {ct['threshold']}, strict, point estimate): met = {correlation_trigger_met}")
results.record("r_z1_z2", r_z12["r"], cell="c07")
results.record("r_z1_z2_interval", r_z12, cell="c07")
results.record("correlation_trigger_met", correlation_trigger_met, cell="c07")
results.record("correlation_threshold", ct["threshold"], cell="c07")
results.record("r_x1_x2", r_x12["r"], cell="c07")
results.record("r_x1_x2_interval", r_x12, cell="c07")
results.record("r_z1_z3", r_z13["r"], cell="c07")
results.record("r_z1_z3_interval", r_z13, cell="c07")
results.record("r_z2_z3", r_z23["r"], cell="c07")
results.record("r_z2_z3_interval", r_z23, cell="c07")

# %%
# 2020 distortion (pre-registered definition; reported, never applied, D-05).
dd = prereg["diagnostics"]["distortion_2020"]
distortion = history_measures.distortion_2020(
    frame,
    frame[["x1", "x2", "x3"]],
    params,
    exclude=tuple(dd["exclude"]),
    first_month=dd["first_print_month"],
)
records = []
for period, row in distortion.iterrows():
    record = {"period": str(period)}
    for key, val in row.items():
        record[key] = bool(val) if key == "band_changed" else (int(val) if key in ("excluded_count", "band_with", "band_without") else float(val))
    records.append(record)
summary = {
    "first_print_month": str(distortion.index[0]),
    "last_print_month": str(distortion.index[-1]),
    "prints": int(len(distortion)),
    "excluded_range": dd["exclude"],
    "excluded_months_in_range": int((pd.Period(dd["exclude"][1], "M") - pd.Period(dd["exclude"][0], "M")).n + 1),
    "max_excluded_count": int(distortion["excluded_count"].max()),
    "max_excluded_share": float(distortion["excluded_share"].max()),
    "max_abs_headline_change": float(distortion["headline_change"].abs().max()),
    "month_of_max_abs_headline_change": str(distortion["headline_change"].abs().idxmax()),
    "prints_with_a_band_change": [str(p) for p in distortion.index[distortion["band_changed"].to_numpy()]],
    "log_scale_ratio_range": {
        name: [float(distortion[f"log_scale_ratio{name}"].min()), float(distortion[f"log_scale_ratio{name}"].max())] for name in ("1", "2", "3")
    },
    "log_scale_ratio_at_last_print": {name: float(distortion[f"log_scale_ratio{name}"].iloc[-1]) for name in ("1", "2", "3")},
    "roll_off": dd["roll_off"],
}
print(f"2020 distortion, {summary['prints']} prints from {summary['first_print_month']} to {summary['last_print_month']} (current vintage)")
print(f"excluded range {dd['exclude']} holds {summary['excluded_months_in_range']} months; largest share of a window {summary['max_excluded_share']:.4f}")
print(f"largest absolute headline change {summary['max_abs_headline_change']:.2f} points at {summary['month_of_max_abs_headline_change']}; prints whose band would change: {len(summary['prints_with_a_band_change'])}")
print("log scale ratio (with / without) range per pillar:", {k: [round(v, 3) for v in r] for k, r in summary["log_scale_ratio_range"].items()})
print("roll-off:", dd["roll_off"])
print(distortion[["excluded_count", "log_scale_ratio1", "log_scale_ratio2", "log_scale_ratio3", "score_with", "score_without", "headline_change"]].iloc[::6].to_string(float_format=lambda v: f"{v:.3f}"))
results.record("distortion_2020", records, cell="c08")
results.record("distortion_2020_summary", summary, cell="c08")

# %%
# Sanity episodes: sign and size of each pillar signal and z; no returns or price data.
episodes = history_measures.episode_summary(frame, prereg["diagnostics"]["sanity_episodes"]["episodes"], history_end=history_end)
for ep in episodes:
    print(f"{ep['episode']} ({ep['months']} months, current vintage)")
    for col in ("x1", "x2", "x3", "z1", "z2", "z3", "score"):
        stats = ep[col]
        if stats["n"]:
            print(f"  {col}: mean {stats['mean']:.4f}, min {stats['min']:.4f}, max {stats['max']:.4f} (n {stats['n']})")
        else:
            print(f"  {col}: no values")
results.record("sanity_episodes", episodes, cell="c09")

# %%
# Working-readings check (D-04): where the real data meets the K38 and K40 working readings.
provenance = {sid: inputs.read_provenance(sid) for sid in series}
census = {"provenance": provenance}
checks = history_measures.working_readings_check(frame, census, params)
for entry in checks:
    print(f"[{entry['status']}] {entry['check']}")
    print("   ", json.dumps(entry["detail"], default=str)[:600])
results.record("working_readings_check", checks, cell="c10")

# %%
# Second route: the first print recomputed by the independent plain-Python oracle from the long-format real inputs.
long_rows = list(observations[["series_id", "obs_date", "value"]].itertuples(index=False, name=None))
month = str(official.index[0])
oracle_row = plain_oracle.compute(long_rows, params, end=month)[month]
formula_row = dict(goldens.frame_to_records(frame))[month]
exact_keys, float_keys = goldens.comparison_keys(list(frame.columns))
problems = compare.compare_rows(oracle_row, formula_row, exact_keys=exact_keys, float_keys=float_keys)
largest, where = 0.0, None
for key in float_keys:
    a, b = formula_row[key], oracle_row[key]
    if a is not None and b is not None and a != b:
        rel = abs(a - b) / max(abs(b), 1e-300)
        if rel > largest:
            largest, where = rel, key
shown_columns = ["D", "F", "R", "M", "x1", "x2", "x3", "z1", "z2", "z3", "C", "Z", "score", "display", "band"]
print(f"first print {month}: formula (pandas) against the plain-Python oracle, current vintage")
for key in shown_columns:
    print(f"  {key:>8}  formula {formula_row[key]!s:>24}  oracle {oracle_row[key]!s:>24}")
print(f"{len(frame.columns)} columns compared, {len(problems)} mismatches, largest relative difference {largest:.3e} at {where}")
results.record(
    "second_route_first_print",
    {
        "month": month,
        "columns_compared": len(frame.columns),
        "mismatches": problems,
        "largest_relative_difference": largest,
        "largest_relative_difference_column": where,
        "formula_score": formula_row["score"],
        "oracle_score": oracle_row["score"],
        "formula_band": formula_row["band"],
        "oracle_band": oracle_row["band"],
    },
    cell="c11",
)

# %%
# The two G2 trigger statements, produced from the recorded values (cells c05 to c07), with N.
gm = prereg["g2_response"]
wording = trigger["wording_not_met"]
lines = []
if band_trigger_met is None:
    band_line = (
        f"**Band trigger: not determinable.** The real-pipeline calibration (notebook 00, cell c04) selected `{rule_used}`, "
        f"so no verdict is given; the descriptive intervals of cell c05 are shown instead (N = {n_prints}, current vintage)."
    )
elif band_trigger_met:
    band_line = (
        f"**Band trigger: met.** The realised band shares are far from 16/15/38/15/16: total-variation distance {tv_obs:.4f}, "
        f"{count_ge} of {trigger['surrogates']} surrogate distances at least that large (rule `{rule_used}`, met iff at most {max_count}), "
        f"Monte Carlo p = {p_value:.4f}, N = {n_prints} (cell c06, current vintage). "
        f"Proposal for the owner at G2, not applied: {gm['band_met']}."
    )
else:
    band_line = (
        f"**Band trigger: not met, {wording}.** Total-variation distance {tv_obs:.4f}; {count_ge} of {trigger['surrogates']} surrogate "
        f"distances at least that large (rule `{rule_used}`, met iff at most {max_count}), Monte Carlo p = {p_value:.4f}, N = {n_prints} "
        f"(cell c06, current vintage). With about twelve years of overlapping prints this test has little power: not met is not evidence that the bands behave as intended."
    )
if correlation_trigger_met:
    corr_line = (
        f"**Correlation trigger: met.** r(z1, z2) = {r_z12['r']:.4f} exceeds {ct['threshold']}; 95% block-bootstrap interval "
        f"[{r_z12['lower']:.4f}, {r_z12['upper']:.4f}], N = {r_z12['n']} (cell c07, current vintage). Proposal for the owner at G2, not applied: {gm['correlation_met']}."
    )
else:
    corr_line = (
        f"**Correlation trigger: not met.** r(z1, z2) = {r_z12['r']:.4f} does not exceed {ct['threshold']}; 95% block-bootstrap interval "
        f"[{r_z12['lower']:.4f}, {r_z12['upper']:.4f}], N = {r_z12['n']} (cell c07, current vintage)."
    )
share_line = "Band shares over the N prints (cell c05, current vintage): " + ", ".join(
    f"{name} {share:.3f} (expected {exp:.2f})" for name, share, exp in zip(names, shares, expected)
) + f"; N = {n_prints}."
for line in (band_line, corr_line, share_line):
    display(Markdown(line))
    print(line)
results.record("statement_band_trigger", band_line, cell="c12")
results.record("statement_correlation_trigger", corr_line, cell="c12")
results.record("statement_band_shares", share_line, cell="c12")

# %% [markdown]
# ## How to read this notebook
#
# The statements above were produced by cell c12 from the values of cells c05, c06 and c07; the charts
# were written by cell c04; the 2020 distortion, the episodes and the working-readings check are cells c08,
# c09 and c10; the second route is cell c11. Every number is current vintage.
#
# Limits that apply to every reading: about twelve years of overlapping, autocorrelated prints carry little
# power, so a trigger that is not met means "not detectably far", never "fine"; the descriptive intervals are
# anti-conservative and never decide a trigger; the weight variants, the 2020 diagnostic and every other
# diagnostic are reported and never adopted (D-05); the working readings K38 and K40 are readings for gate G2,
# not decisions, and the open owner items K24, K26, K27, K30 and K33 are decided nowhere in this notebook.
# The proposals attached to a met trigger are for the owner at G2 and are not applied.

# %% [markdown] sources

# %%
results.write("research/phase1/results/01_history.json")
print("wrote research/phase1/results/01_history.json")
