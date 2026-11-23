# %% [markdown]
# # 02 The confirmatory family P, protocol version 2: the index level at lag 0 against six targets at four horizons
#
# What is run. Family P is the only confirmatory family (D-16): the level of the official index print for month M
# (the predictor `level`) against the forward cumulative log return of each of the six targets of protocol version
# 2 (the Kenneth R. French Data Library market returns; Bitcoin was removed by the owner on 2026-11-23) over the
# horizons the protocol lists, starting at the first admissible return month M+2 (lag 0; D-08). That is 24 cells.
# Each cell is run on the splits of the protocol: in sample (purged, ending at the protocol's `is_end`), out of
# sample (from the protocol's `oos_start`) and on the full sample. The pre-registered engine and the runner
# `validate.run.run_family` are used exactly as they stand: null-imposed circular moving-block resampling at the
# protocol's block, resample count and seed; the Westfall-Young step-down max-T adjusted p at the family's alpha;
# the Holm and Benjamini-Hochberg cross-checks; the Hodrick 1B and Newey-West interval columns; the minimum
# detectable correlations (power); and the pre-registered label of every cell (D-09, D-13).
#
# Reading rules. Every one of the 24 cells is recorded for every split, whether or not it shows anything (D-04).
# No number in this notebook is typed: each comes from a cell that was run and is recorded in
# `research/phase2/v2/results/02_primary.json` with the cell that computed it. Nothing here is a forecast. French US
# is a stand-in for the S&P 500, not the S&P 500 (D-03). The index values are the current vintage (D-15). The lag 1
# companion cells are members of family S2 and are reported by the later notebook of the secondary families, not
# computed twice here.

# %%
import nbrun2

nbrun2.print_hashes(version=2)

# %%
from validate import panel as vp
from validate import run as vr

results = nbrun2.Results("02_primary", version=2)

panel = vp.load_panel(protocol_file=vp.PROTOCOL_FILE_V2)
protocol = panel.protocol
assert protocol["meta"]["version"] == 2

family_alpha = float(protocol["families"]["P"]["alpha"])
horizons = [int(h) for h in protocol["horizons"]["values"]]
lag = int(protocol["families"]["P"]["lags"][0])
predictor = protocol["families"]["P"]["predictors"][0]
p_cell_ids = [f"P|{t['id']}|h{h}|l{lag}|{predictor}" for t in protocol["targets"] for h in horizons]

assert len(p_cell_ids) == int(protocol["families"]["P"]["cells"])
print(f"family P: {len(p_cell_ids)} cells, alpha {family_alpha}, targets {len(protocol['targets'])}, horizons {horizons}")

results.record("family_alpha", family_alpha, cell="c02")
results.record("p_cell_ids", p_cell_ids, cell="c02")

# %%
# In sample (purged): prints whose whole window ends on or before the protocol's is_end.
def label_counts(result):
    counts = {}
    for cell in result["cells"]:
        counts[cell["label"]] = counts.get(cell["label"], 0) + 1
    return counts


def show(result):
    print(
        f"{result['split']}: {result['n_cells']} cells, critical value {result['critical_value']}, "
        f"survivors {result['survivors']}, labels {label_counts(result)}"
    )


p_in_sample_purged = vr.run_family(panel, "P", "in_sample_purged")
show(p_in_sample_purged)
results.record("p_in_sample_purged", p_in_sample_purged, cell="c03")

# %%
# Out of sample: prints with reference month on or after the protocol's oos_start whose window ends on or before E.
p_out_of_sample = vr.run_family(panel, "P", "out_of_sample")
show(p_out_of_sample)
results.record("p_out_of_sample", p_out_of_sample, cell="c04")

# %%
# Full sample: every print whose window ends on or before E.
p_full = vr.run_family(panel, "P", "full")
show(p_full)
results.record("p_full", p_full, cell="c05")

# %% [markdown]
# ## The evidence bar (D-05, D-16)
#
# The evidence bar applies to family P only. Weaker disclaimer wording than the standing line is allowed only if a
# cell of family P survives the in-sample family-wise correction and keeps its sign and its significance out of
# sample. The next cell prints the rule exactly as the pre-registered protocol states it; it is read from the
# protocol, not retyped here. The runner `validate.run.run_evidence_bar` applies it to the purged in-sample and the
# out-of-sample resamplings and records the survivors, whether each kept its sign, the one-sided out-of-sample p
# of each survivor, the threshold, the passing cells and the verdict. Secondary families (S1, S2), sub-samples,
# sensitivities and the lag 1 companion are reported elsewhere and cannot create a pass.

# %%
print(protocol["evidence_bar"]["steps"])
print("oos_alpha", protocol["evidence_bar"]["oos_alpha"])

# %%
evidence_bar = vr.run_evidence_bar(panel)
print(
    f"survivors {evidence_bar['survivors']}, threshold {evidence_bar['threshold']}, "
    f"passing {[c['cell_id'] for c in evidence_bar['passing']]}, met {evidence_bar['met']}"
)
results.record("evidence_bar", evidence_bar, cell="c08")
results.record("evidence_bar_met", bool(evidence_bar["met"]), cell="c08")

# %% [markdown]
# ## How to read this notebook
#
# Cells c03 to c05 hold the 24 cells of family P on the purged in-sample, the out-of-sample and the full splits,
# each with every column the protocol registers: the Pearson r, the slope per +10 index points, R squared, the raw
# resampling p, the step-down max-T adjusted p, the Holm p, the Benjamini-Hochberg q (a screen with no decision
# weight), the Hodrick 1B and Newey-West intervals, the minimum detectable correlations at the family level and at
# the single-cell level, and the pre-registered label. A cell is "significant at the family level" only when its
# adjusted p is at most the family alpha. A cell that is not is "not determined" unless its whole Hodrick interval
# lies strictly inside plus or minus the minimum detectable correlation. Cell c08 holds the verdict of the
# evidence bar and every intermediate number it used. The full-sample cells are descriptive of the whole history and
# play no part in the bar. French US is a stand-in for the S&P 500, not the S&P 500. Nothing here is a forecast.

# %% [markdown] sources

# %%
results.write("research/phase2/v2/results/02_primary.json")
print("wrote research/phase2/v2/results/02_primary.json")
