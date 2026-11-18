# %% [markdown]
# # 02 Variants: the pre-registered grid against the frozen run
#
# Purpose (plan 02-11, ROADMAP SC2, D-05, D-10, D-16). Every variant in the pre-registered
# grid (`research/phase1/preregistered.toml`, `[[variants.grid]]`, 29 ids) is run on the
# recorded inputs and compared with the frozen GLI v1.0 run on the months they have in
# common and on the variant's own span, with the pre-registered metrics and N stated each
# time.
#
# Variants are reported, not adopted: the methodology file and its hash are untouched, and
# no variant is recommended or selected here. The owner judges at gate G2. Variants with
# their own second stage use their own composite, median and MAD, never the frozen run's
# yardstick. A variant differs from the frozen run only through a deep copy of the
# parameters, a transformed copy of the observations, or substitute stage functions in
# research code.
#
# Every number is current vintage (the history as published on the pull date). Every number
# in the markdown below is read from the output of the cell it cites; the markdown states
# what the cell shows in words. The dollar pillar is the synthetic dollar index.

# %%
import nbrun

nbrun.print_hashes()

import copy

import numpy as np
import pandas as pd

import variant_grid
from liqindex import pipeline
from liqio.inputs import load_observations
from liqio.methodology_file import load_methodology

params, methodology_sha = load_methodology()
params_before = copy.deepcopy(params)
PRE = variant_grid.load_prereg()
obs = load_observations()
END = pipeline.last_complete_month(obs, params)
FROZEN = pipeline.compute_monthly(obs, params, end=END)
FROZEN_METRICS = variant_grid.frozen_metrics(FROZEN, PRE)
rec = nbrun.Results("02_variants")
VARS = {}


def shares(values):
    return "/".join(f"{100 * v:.0f}" for v in values) if values else "-"


def table(family):
    """One row per variant of the family: N, span and the pre-registered metrics."""
    rows = []
    for vid in variant_grid.FAMILIES[family]:
        e = VARS[vid]
        if e["status"] == "frozen_run":
            f = FROZEN_METRICS
            rows.append(
                {"id": vid, "status": "frozen run", "N_own": f["N"], "own_span": f"{f['first']}..{f['last']}",
                 "shares_own": shares(f["band_shares"]), "tv_own": f["tv_distance"], "r12_own": f["r_z1_z2"]}
            )
        elif e["status"] == "not_run":
            rows.append({"id": vid, "status": "not run: " + e["reason"][:60]})
        else:
            o, c = e["own"], e["common"]
            rows.append(
                {"id": vid, "status": "run", "N_own": o["N"], "own_span": f"{o['first']}..{o['last']}",
                 "shares_own": shares(o["band_shares"]), "tv_own": o["tv_distance"], "r12_own": o["r_z1_z2"],
                 "N_common": c["N"], "shares_common": shares(c["band_shares"]),
                 "shares_frozen_common": shares(c["frozen_band_shares"]),
                 "tv_common": c["tv_distance"], "tv_frozen_common": c["frozen_tv_distance"],
                 "r12_common": c["r_z1_z2"], "r12_frozen_common": c["frozen_r_z1_z2"],
                 "mean_abs_diff": c["mean_abs_diff"], "max_abs_diff": c["max_abs_diff"],
                 "share_diff_band": c["share_different_band"]}
            )
    with pd.option_context("display.width", 400, "display.max_columns", 40, "display.max_colwidth", 90):
        print(pd.DataFrame(rows).set_index("id").round(3).T.to_string())


def run_family(family, cell):
    for vid in variant_grid.FAMILIES[family]:
        VARS[vid] = variant_grid.variant_entry(vid, obs, params, FROZEN, PRE, end=END, cell=cell)
    print("family", family, "- band shares are Crunch/Tightening/Neutral/Expanding/Abundant in percent; expected 16/15/38/15/16")
    table(family)


print("current vintage; methodology sha256", methodology_sha)
print("history end", END, "| frozen prints N", FROZEN_METRICS["N"], "from", FROZEN_METRICS["first"], "to", FROZEN_METRICS["last"])
print("frozen band shares", shares(FROZEN_METRICS["band_shares"]), "tv", round(FROZEN_METRICS["tv_distance"], 3), "r(z1,z2)", round(FROZEN_METRICS["r_z1_z2"], 3))
print("grid ids", len(variant_grid.VARIANT_IDS), "| families", len(variant_grid.FAMILIES))

# %% [markdown] sources

# %%
run_family("normalisation", "c03")

# %% [markdown]
# Family normalisation (cell c03). The plain-z variant replaces median and 1.4826 MAD by mean and population standard deviation in both stages; the percentile variant replaces the normal CDF of z by the mid-rank percentile in the window. Both are scored on the same 153 print months as the frozen run (N is the same on the common months and on the variant's own span). The cell shows a mean absolute headline difference of about 4.5 points for plain z (largest 27.1) and about 3.6 for the percentile variant (largest 12.1); the share of common months that fall in a different band is 0.137 and 0.111. The total-variation distance from 16/15/38/15/16 is of the same size in all three (0.291 frozen, 0.304, 0.311), so neither variant moves the band shares toward the expected shares. r(z1, z2) is 0.737 frozen, 0.801 with plain z and 0.676 with percentiles. Reported, not adopted.

# %%
run_family("window", "c05")

# %% [markdown]
# Family window (cell c05). The window length changes the prints a great deal. window_60 has prints from 2008-12 (own span N 214); on the 153 months common with the frozen run its band shares are 24/18/40/8/10 against 36/24/26/2/12, with a total-variation distance of 0.127 against 0.291, a mean absolute headline difference of 9.7 points and 0.373 of the common months in a different band. window_180 has prints only from 2018-12 (N 94), so 2014 to 2018 cannot be covered; on those 94 months the frozen run has a distance of 0.264 and the variant 0.350. The expanding window (N 153) has a distance of 0.402 and a mean absolute difference of 7.4 points. N differs between rows, so rows are compared on their common months (the lower block of the table), not on their own spans. Reported, not adopted.

# %%
run_family("growth", "c07")

# %% [markdown]
# Family growth (cell c07). Single-leg growth replaces the 6- and 12-month blend. All three variants are scored on the 153 print months from 2014-01 (their windows are complete earlier, and the pre-registered print span starts at 2014-01). The three-month leg differs most from the frozen run: a mean absolute headline difference of 14.7 points (largest 63.9) and 0.484 of the months in a different band, against 6.1 points and 0.242 for the six-month leg and 7.1 points and 0.307 for the twelve-month leg. r(z1, z2) is 0.737 frozen, and 0.649, 0.776 and 0.487 for the six-month, twelve-month and three-month legs. Reported, not adopted.

# %%
run_family("weights", "c09")

# %% [markdown]
# Family weights (cell c09). The two weight variants use the same clipped pillar z as the frozen run and their own second stage, so r(z1, z2) is identical to the frozen value in all three rows (0.737) and only the composite and the headline move. The 45/35/20 weights change the headline by a mean of 1.6 points (largest 6.7; 0.078 of months in a different band) and equal weights by 2.9 points (largest 11.6; 0.144). The frozen run's own weight_sensitive flag is a separate diagnostic. Reported, not adopted.

# %%
run_family("pillar1_split", "c11")

# %% [markdown]
# Family pillar1_split (cell c11). Both variants change only pillar 1. The growth of the plain dollar sum of the US and foreign balance sheets differs from the frozen 50/50 split by a mean of 6.8 points (largest 27.5; 0.242 of months in a different band) and r(z1, z2) is 0.775 against 0.737. The US-only leg differs by 7.6 points (largest 27.7; 0.340 of months in a different band) and has r(z1, z2) 0.582, the lowest correlation between pillars 1 and 2 in the family. Reported, not adopted.

# %%
run_family("clip", "c13")

# %% [markdown]
# Family clip (cell c13). Removing the clip at 3 leaves the headline almost unchanged: a mean absolute difference of 0.01 points (largest 0.495) and no month in a different band, with identical band shares. It does change the pillar z: r(z1, z2) is 0.830 unclipped against 0.737 clipped, so the clip matters for the pillar correlation more than for the headline. Reported, not adopted.

# %%
run_family("month_end_stocks", "c15")

# %% [markdown]
# Family month_end_stocks (cell c15). Averaging the current and the previous month-end value of the four month-end stock inputs changes the headline by a mean of 1.9 points (largest 10.3; 0.124 of months in a different band), with N 153 on both spans. Reported, not adopted.

# %%
run_family("japan_m2_2003", "c17")

# %% [markdown]
# Family japan_m2_2003 (cell c17). Without the splice the three definition_step months are missing, so Japan growth is missing for 2004-01 to 2004-03 and the first computable print moves to 2014-03: N is 151 against 153, and the first two frozen prints (2014-01 and 2014-02) are lost. On the 151 common months the headline is identical to the frozen run (mean and largest absolute difference 0.000 in the table), because later windows no longer contain 2004-01 to 2004-03. The 2003 splice therefore only touches the first two prints. K33 stays open for the owner. Reported, not adopted.

# %%
run_family("china_assets", "c19")

# %% [markdown]
# Family china_assets (cell c19). Using BIS for every month it covers, instead of the PBOC table where it has the month, gives the same band shares and a headline difference of 0.000 at three decimals (N 153); the two sources agree to rounding in the inputs files. Reported, not adopted.

# %%
run_family("dollar_pillar", "c21")

# %% [markdown]
# Family dollar_pillar (cell c21). The Federal Reserve broad dollar index has its own span from 2017-01 (N 117), so 2014 to 2016 is not covered. On those 117 months the headline differs from the frozen synthetic dollar index run by a mean of 2.0 points (largest 8.7; 0.111 of months in a different band). The band shares are 38/18/26/1/16 for the variant against 36/22/26/1/15 for the frozen run on the same months, and r(z1, z2) is the same (0.782) because pillar 3 does not enter it. Reported, not adopted.

# %%
run_family("on_rrp_rule", "c23")

# %% [markdown]
# Family on_rrp_rule (cell c23). The operation-day average, with zero for months without operations, differs from the Wednesday stock by a mean of 0.35 points (largest 1.7; 0.013 of months in a different band), N 153 on both spans. This is the K40 reported variant; K38 remains a working reading for G2. Reported, not adopted.

# %%
# every variant in one view: own span and common months, headline differences against the frozen run
rows = []
for vid in variant_grid.VARIANT_IDS:
    e = VARS[vid]
    if e["status"] != "run":
        rows.append({"id": vid, "status": e["status"]})
        continue
    rows.append({"id": vid, "N_own": e["own"]["N"], "N_common": e["common"]["N"],
                 "mean_abs_diff": e["common"]["mean_abs_diff"], "max_abs_diff": e["common"]["max_abs_diff"],
                 "share_diff_band": e["common"]["share_different_band"]})
with pd.option_context("display.width", 200, "display.max_rows", 60):
    print(pd.DataFrame(rows).set_index("id").round(3).to_string())
print("frozen ids point to the frozen run:", sorted(v for v, e in VARS.items() if e["status"] == "frozen_run"))
print("not run:", sorted(v for v, e in VARS.items() if e["status"] == "not_run"))

# %% [markdown]
# What the grid shows, and what it does not
#
# Cell c25 lists every variant with N on its own span and on the common months. Eleven ids are the frozen configuration and point to the frozen run; 18 were run and none was marked not run, because every inputs file the variants need exists. The largest headline differences against the frozen run come from the three-month growth leg, the window length and the expanding window; the smallest come from the Japan no-splice, China BIS, clip and ON RRP variants. Where N differs from the frozen 153 (window_60, window_180, jp_m2_no_splice, dollar_fed_broad), the rows are compared on the common months, not on the own spans.
#
# No variant is adopted. The methodology file, its hash, the pre-registered file and the formula package are unchanged after the grid ran (cell c27 checks the parameters and the hash). Nothing in this notebook selects or recommends a variant; whether any difference matters is for the owner at gate G2. Variants carry only the readings recorded in their notes (norm_percentile, window_expanding, stocks_two_month_mean, dollar_fed_broad, rrp_opday_average).

# %%
# the methodology file and the parameters are unchanged after the grid ran
assert params == params_before
_, sha_after = load_methodology()
assert sha_after == methodology_sha
assert set(VARS) == set(variant_grid.VARIANT_IDS)
rec.record("frozen", FROZEN_METRICS, cell="c27")
rec.record("variants", VARS, cell="c27")
rec.record("history_end", END, cell="c27")
rec.record("methodology_unchanged", True, cell="c27")
rec.write("research/phase1/results/02_variants.json")
print("recorded", sorted(rec.values))
