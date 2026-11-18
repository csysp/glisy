# %% [markdown]
# # 02 Variants: the pre-registered grid, reported and not adopted
#
# Plan 02-11 (brief phase 1, D-10). Every variant named in the pre-registered file
# `research/phase1/preregistered.toml` (`[[variants.grid]]`, 29 ids in 11 families) is run
# on the recorded inputs and compared with the frozen run (GLI v1.0 as the methodology file
# defines it). Eleven of the 29 ids are the frozen choice itself; the other 18 are
# alternatives.
#
# Rules this notebook follows:
#
# - A variant is reported and not adopted (D-05). It runs by replacing a stage function,
#   by editing a deep copy of the methodology parameters, or by transforming a copy of the
#   observations, inside `research/phase1/variant_grid.py` (D-16). The methodology file and
#   its hash are unchanged afterwards (checked in the summary cell).
# - Variants with their own second stage use their own composite, median and MAD; a variant
#   never reuses the frozen run's yardstick.
# - Every number is at current vintage (D-13) and comes from this executed notebook through
#   `nbrun.Results` (D-21).
# - Each comparison states its N. The variant's own span is every month with a score,
#   except that the frozen warm-up month 2013-12 does not count as a print when it is a
#   variant's first scored month (so the frozen run's own span is its 153 official prints,
#   2014-01 to 2026-09). The common months are the print months of both the variant and the
#   frozen run. `tv` is the total-variation distance of the band shares from
#   16/15/38/15/16 on that run's own span, so `tv` of runs with different spans is not a
#   like-for-like comparison. `r12` is the correlation of the pillar z of pillar 1 and
#   pillar 2 over the span. `mean|d|` and `max|d|` are score points (0 to 100) on the common
#   months, `band chg` the share of common months in a different band.
# - The dollar pillar is the synthetic dollar index (D8).

# %%
import nbrun

nbrun.print_hashes()

# %%
import copy
import json
import sys

import variant_grid as vg
from liqindex import pipeline
from liqio.inputs import load_observations
from liqio.methodology_file import load_methodology

params, methodology_digest = load_methodology()
prereg = vg.load_prereg()
obs = load_observations()
params_before, obs_before = copy.deepcopy(params), obs.copy(deep=True)
end = pipeline.last_complete_month(obs, params)
frozen = vg.run_variant(vg.FROZEN_ID, obs, params, end=end)
frozen_stats = vg.frozen_metrics(frozen, prereg)
results = nbrun.Results("02_variants")
table = {}


def emit(text):
    """One write per cell, so the stored output does not depend on when the kernel flushes."""
    sys.stdout.write(text + "\n")


def family(name, cell):
    """Run every grid id of one family, record it in ``table`` and print the comparison."""
    entries = vg.run_family(name, obs, params, prereg, end=end, frozen_frame=frozen, cell=cell)
    table.update(entries)
    lines = [vg.format_family(entries, frozen_stats), ""]
    lines += [f"{variant_id}: {entry['note']}" for variant_id, entry in entries.items() if not entry["frozen"]]
    emit("\n".join(lines))


emit(
    f"last complete month (history end): {end}\n"
    f"grid ids: {len(vg.VARIANT_IDS)} | frozen ids: {len(vg.FROZEN_IDS)} | families: {len(vg.FAMILIES)}\n"
    f"frozen run, own span: {json.dumps(frozen_stats, sort_keys=True)}"
)

# %%
family("normalisation", "c03")

# %% [markdown]
# **Normalisation (cell c03).** Replacing the robust z by a plain z (window mean and
# population standard deviation) moves the headline by 4.47 points on average and 27.1 at
# most over the 153 common months, and puts 13.7 percent of them in a different band. The
# mid-rank percentile reading moves it by 3.58 points on average and 12.1 at most, with 11.1
# percent of months in a different band. Neither brings the band shares closer to
# 16/15/38/15/16 (`tv` 0.304 and 0.311, the frozen run 0.291), and the Expanding share stays
# at 2 or 3 percent in all three runs. The correlation between the pillar-1 and pillar-2 z
# is 0.801 with the plain z and 0.676 with the percentile reading, against 0.737. The
# normalisation choice changes individual prints and the band of 11 to 14 percent of the
# months but not the broad picture of the band shares. Not adopted.

# %%
family("window", "c05")

# %% [markdown]
# **Window (cell c05).** Window length moves the band shares a lot. With 60
# months there are 214 prints (2008-12 to 2026-09); on the 153 months it shares with the
# frozen run it differs by 9.69 points on average and 28.6 at most and changes the band in
# 37.3 percent of them, and its own band shares are 20/19/41/7/12 (`tv` 0.114 on its own,
# longer, span). With 180 months the first print is 2018-12, so 2014 to 2018 cannot be
# covered; on its 94 prints, all common with the frozen run, it differs by 5.70 points on
# average (16.4 at most), changes the band in 22.3 percent and has 48 percent Crunch. The
# expanding window (153 prints) differs by 7.45 points on average, 36.0 at most, changes the
# band in 28.1 percent and has 52 percent Crunch (`tv` 0.402). A shorter window gives more
# Neutral and the longer and expanding windows give more Crunch on these data; this notebook
# does not test why. The `tv` of the 60-month and 180-month rows are on spans of 214 and 94
# months, not on the frozen 153. Not adopted.

# %%
family("growth", "c07")

# %% [markdown]
# **Growth (cell c07).** The growth horizon matters a good deal. The 3-month leg differs from
# the frozen blend by 14.7 points on average and 63.9 at most over the 153 common months and
# changes the band in 48.4 percent of them; its pillar-1 and pillar-2 z correlate at 0.441
# (frozen 0.737). The 12-month leg differs by 7.08 points on average (24.3 at most) and
# changes the band in 30.7 percent; the 6-month leg by 6.14 points on average (29.1 at most)
# and 24.2 percent. A shorter lag needs less history, so the 6-month and 3-month runs have
# 160 and 163 prints (first prints 2013-06 and 2013-03); their `tv` of 0.234 and 0.175 are on
# those longer spans. Not adopted.

# %%
family("weights", "c09")

# %% [markdown]
# **Weights (cell c09).** These are the two weight variants the frozen index already carries
# on every print (D5): same clipped pillar z, own second stage. 45/35/20 differs by 1.64
# points on average (6.74 at most) and changes the band in 7.8 percent of the 153 months;
# equal weights by 2.91 points on average (11.6 at most) and 14.4 percent. The correlation of
# the pillar z (0.737) is unchanged because the pillar z are. Apart from the clip and the
# input-level choices below, these are the smallest effects of the grid. Not adopted.

# %%
family("pillar1_split", "c11")

# %% [markdown]
# **Pillar-1 split (cell c11).** Growth of the plain dollar sum of the US and foreign balance
# sheets differs from the frozen 50/50 split by 6.81 points on average (27.5 at most) and
# changes the band in 24.2 percent of the 153 months; the US leg alone by 7.60 points on
# average (27.7 at most) and 34.0 percent, with its pillar-1 and pillar-2 z correlating at
# 0.582 (frozen 0.737). The split is as influential as the window and growth choices. Whether
# the foreign legs dominate a dollar sum (the design report's reason for the split) is a
# diagnostic of plan 02-12, not shown here. Not adopted.

# %%
family("clip", "c13")

# %% [markdown]
# **Clip (cell c13).** Removing the clip at both stages changes the headline by 0.00998
# points on average and 0.495 at most over the 153 months, with no month in a different band
# and identical band shares. The clipped pillar z correlate less (0.737) than the unclipped
# ones (0.830). At the headline the clip at 3 has almost no effect on this history. Not
# adopted.

# %%
family("month_end_stocks", "c15")

# %% [markdown]
# **Month-end stocks (cell c15).** Using the mean of the current and the previous month-end
# for the four month-end stock inputs (euro-area M2, Bank of Japan assets, PBOC assets, China
# M2) changes the headline by 1.93 points on average (10.3 at most) and the band in 12.4
# percent of the 153 months. Chinese M2 has no previous month-end for 2003-01, so that month
# is missing, which does not change the first print (2014-01, 153 prints). A modest effect,
# larger than those of the Japan M2, China assets and ON RRP choices below. Not adopted.

# %%
family("japan_m2_2003", "c17")

# %% [markdown]
# **Japan M2 in 2003 (cell c17).** Dropping the three BOJ M2+CDs months of 2003-01 to 2003-03
# removes the first two prints (2014-01 and 2014-02: first computable print 2014-03, 151
# prints). On the 151 common months the headline differs by exactly 0: every window ending
# 2014-03 or later starts after the three affected growth months (2004-01 to 2004-03), so the
# splice enters only the two earliest prints. K33 stays open for the owner; this variant does
# not decide it. Not adopted.

# %%
family("china_assets", "c19")

# %% [markdown]
# **China assets (cell c19).** Using BIS for every month it covers instead of the PBOC table
# value changes the headline by 1.24e-05 points on average and 7.84e-05 at most over the 153
# months, with no month in a different band. The two sources agree to about one part in a
# million where both exist, so the choice has no visible effect at the headline. Not adopted.

# %%
family("dollar_pillar", "c21")

# %% [markdown]
# **Dollar pillar (cell c21).** The Fed broad dollar index (DTWEXBGS; the input file exists, so
# this variant ran) starts in 2006-01, so its growth starts in 2007-01 and its first window
# ends 2016-12: 118 prints (2016-12 to 2026-09), all common with the frozen run. The
# pre-registered text says "from 2017-01"; the data give 2016-12 as the first scored month
# and that month is counted as a print here (it is not a warm-up month of the frozen
# calendar). The headline differs from the synthetic dollar index version by 1.99 points on
# average (8.70 at most) and the band in 11.0 percent of those 118 months. Not adopted.

# %%
family("on_rrp_rule", "c23")

# %% [markdown]
# **ON RRP rule (cell c23).** The mean of operation-day totals (a month with no operation
# counts as zero) against the frozen Wednesday stock changes the headline by 0.35 points on
# average (1.69 at most) and the band in 1.3 percent (two) of the 153 months. The literal
# operation-day reading has a small effect. Not adopted.

# %%
assert list(table) == list(vg.VARIANT_IDS), "every pre-registered id is reported, in grid order"
assert params == params_before and obs.equals(obs_before), "no variant changed the parameters or the observations"
again, again_digest = load_methodology()
assert again_digest == methodology_digest
status = {s: [k for k, e in table.items() if e["status"] == s] for s in ("frozen_run", "run", "not_run")}
ranking = sorted(
    ((k, table[k]["metrics"]["common_months"]["mean_abs_headline_diff"]) for k in status["run"]),
    key=lambda kv: (-kv[1], kv[0]),
)
emit(
    f"methodology file sha256 after the grid: {again_digest} (unchanged)\n"
    f"variants reported: {len(table)} | frozen run: {len(status['frozen_run'])} | run: {len(status['run'])}"
    f" | not run: {len(status['not_run'])}\n"
    f"adopted: {[k for k, e in table.items() if e['adopted']]}\n\n"
    + vg.format_family(table, frozen_stats)
    + "\n\nranked by mean absolute headline difference on the common months (score points):\n"
    + "\n".join(f"  {variant_id:<26}{value:.3g}" for variant_id, value in ranking)
)

# %% [markdown]
# **Summary (cell c25).** All 29 pre-registered ids are reported: 11 are the frozen run, 18
# ran, none was not run. The 18 alternatives differ from the frozen headline by between 0 and
# 14.7 points on average over the common months. The largest effects come from the growth
# horizon (3-month leg 14.7), the 60-month window (9.69), the pillar-1 split (US only 7.60,
# dollar sum 6.81), the expanding window (7.45) and the 12-month and 6-month legs (7.08,
# 6.14). The smallest are the clip (0.00998) and three input-level choices: BIS for China
# assets (1.24e-05), the Japan M2 splice (0, it only removes two prints) and the ON RRP rule
# (0.35). No alternative has a `tv` below 0.114: the two smallest, 0.114 (60-month window,
# own span of 214 months) and 0.175 (3-month leg, 163 months), are on different spans from
# the frozen 153 months and are reported as found, not as a reason to choose them. Every
# alternative is not adopted: the methodology file, its
# hash and the pre-registered file are unchanged, and the decision on any of them belongs to
# the owner at gate G2.

# %% [markdown] sources

# %%
results.record("end_month", end, cell="c02")
results.record("frozen", frozen_stats, cell="c02")
results.record("variants", table, cell="c25")
results.record("ranking_mean_abs_headline_diff", [[k, v] for k, v in ranking], cell="c25")
results.record("methodology_unchanged", again_digest == methodology_digest, cell="c25")
results.write("research/phase1/results/02_variants.json")
emit(f"recorded {len(table)} variants; {len(ranking)} with metrics")
