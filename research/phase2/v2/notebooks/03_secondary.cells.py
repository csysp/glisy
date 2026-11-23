# %% [markdown]
# # 03 The secondary families S1 and S2, protocol version 2 (D-04, D-09, D-13, D-16)
#
# What is run. The pre-registered engine is applied to the two secondary families of the hashed protocol version 2
# (six targets, Bitcoin removed by the owner on 2026-11-23), on the frozen panel loaded through `validate.panel`
# (every digest checked before a value is read). Family S1 is the 1-, 3- and 6-month changes of the index at lag 0
# (72 cells, alpha 0.008); family S2 is all four predictors (level and the three changes) at lags 1 to 6 (576
# cells, alpha 0.002). Each family has its own Westfall-Young step-down max-T, and each is run once on each of the
# three decision splits: in sample (purged), out of sample from 2019 and the full sample. Every cell of every lag is
# recorded, including every null, with its pre-registered label (D-09).
#
# Reading rules. S1 and S2 are secondary under D-16: their survivors are listed as such and can never justify
# weaker wording alone and are never passed to the evidence bar. The 24 level cells at lag 1 (the pre-registered
# companion of family P) are identifiable by id so that a later document can show them next to P. French US is a
# stand-in for the S&P 500, not the S&P 500 (D-03). Every value is current vintage (D-15). No number in this
# notebook is typed: each comes from a cell that was run and is recorded in
# `research/phase2/v2/results/03_secondary.json` with the cell that computed it. The notebook makes no network call.

# %%
import nbrun2

nbrun2.print_hashes(version=2)

# %%
from validate import panel as vp
from validate import run as vr

results = nbrun2.Results("03_secondary", version=2)

panel = vp.load_panel(protocol_file=vp.PROTOCOL_FILE_V2)
protocol = panel.protocol
assert protocol["meta"]["version"] == 2
fams = vp.families(panel)
s1_alpha = float(fams["S1"]["alpha"])
print(f"official prints: {len(panel.print_months)}; return months {panel.months[0]} to {panel.end_month}")
print(f"S1 cells {fams['S1']['cells']} alpha {s1_alpha}; S2 cells {fams['S2']['cells']} alpha {fams['S2']['alpha']}")
print(
    f"null: block {protocol['null']['block']}, resamples {protocol['null']['resamples']}, seed {protocol['null']['seed']}; "
    f"power resamples {protocol['power']['resamples']}"
)

# %%
# Family S1 on the full sample: the changes at lag 0, 72 cells, its own step-down max-T.
s1_full = vr.run_family(panel, "S1", "full")
labels = {}
for cell in s1_full["cells"]:
    labels[cell["label"]] = labels.get(cell["label"], 0) + 1
print(f"S1 full: {s1_full['n_cells']} cells, critical value {s1_full['critical_value']:.4f}, survivors {s1_full['survivors']}")
print(f"labels {labels}")

results.record("s1_full", s1_full, cell="c03")

# %%
# Family S1 in sample (purged) and out of sample from 2019: the same 72 cells, each split resampling its own months.
s1_in_sample_purged = vr.run_family(panel, "S1", "in_sample_purged")
s1_out_of_sample = vr.run_family(panel, "S1", "out_of_sample")
for name, run in (("in_sample_purged", s1_in_sample_purged), ("out_of_sample", s1_out_of_sample)):
    print(f"S1 {name}: {run['n_cells']} cells, critical value {run['critical_value']:.4f}, survivors {run['survivors']}")

results.record("s1_in_sample_purged", s1_in_sample_purged, cell="c04")
results.record("s1_out_of_sample", s1_out_of_sample, cell="c04")

# %%
# Family S2 in sample (purged): all four predictors at lags 1 to 6, 576 cells, its own step-down max-T.
s2_in_sample_purged = vr.run_family(panel, "S2", "in_sample_purged")
print(f"S2 in_sample_purged: {s2_in_sample_purged['n_cells']} cells, critical value {s2_in_sample_purged['critical_value']:.4f}, survivors {s2_in_sample_purged['survivors']}")

results.record("s2_in_sample_purged", s2_in_sample_purged, cell="c05")

# %%
# Family S2 out of sample from 2019.
s2_out_of_sample = vr.run_family(panel, "S2", "out_of_sample")
print(f"S2 out_of_sample: {s2_out_of_sample['n_cells']} cells, critical value {s2_out_of_sample['critical_value']:.4f}, survivors {s2_out_of_sample['survivors']}")

results.record("s2_out_of_sample", s2_out_of_sample, cell="c06")

# %%
# Family S2 on the full sample.
s2_full = vr.run_family(panel, "S2", "full")
print(f"S2 full: {s2_full['n_cells']} cells, critical value {s2_full['critical_value']:.4f}, survivors {s2_full['survivors']}")

results.record("s2_full", s2_full, cell="c07")

# %%
# The lag 1 level companion of family P (D-16): the 24 level cells of S2 at lag 1, one per target and horizon.
# They are members of S2 and keep their S2-adjusted values; they are only identified here.
companion_lag1_ids = [c["cell_id"] for c in s2_full["cells"] if c["lag"] == 1 and c["predictor"] == "level"]
print(f"lag 1 level companion cells: {len(companion_lag1_ids)}")

# Survivors per family and split (secondary: listed as such, never passed to the evidence bar).
runs = {
    "S1": {"in_sample_purged": s1_in_sample_purged, "out_of_sample": s1_out_of_sample, "full": s1_full},
    "S2": {"in_sample_purged": s2_in_sample_purged, "out_of_sample": s2_out_of_sample, "full": s2_full},
}
secondary_survivors = {fam: {split: run["survivors"] for split, run in by_split.items()} for fam, by_split in runs.items()}

# Label counts per family and split, straight from the stored labels.
label_counts = {}
for fam, by_split in runs.items():
    label_counts[fam] = {}
    for split, run in by_split.items():
        counts = {}
        for cell in run["cells"]:
            counts[cell["label"]] = counts.get(cell["label"], 0) + 1
        label_counts[fam][split] = counts
        print(f"{fam} {split}: survivors {len(run['survivors'])}, labels {counts}")

results.record("companion_lag1_ids", companion_lag1_ids, cell="c08")
results.record("secondary_survivors", secondary_survivors, cell="c08")
results.record("label_counts", label_counts, cell="c08")

# %% [markdown]
# ## How to read this notebook
#
# Every cell of families S1 and S2 is recorded for each of the three decision splits, with its observed r, the
# slope per +10 index points, R squared, the raw resampling p, the step-down max-T adjusted p inside its own
# family, the Holm and Benjamini-Hochberg cross-checks, the Hodrick 1B and Newey-West intervals, the minimum
# detectable correlations and the pre-registered label. A cell is significant at the family level only when its
# adjusted p is at most its family's alpha (0.008 for S1, 0.002 for S2); every other cell is labelled by the
# pre-registered power rule and none is dropped. Survivors of S1 and S2 are secondary: under D-16 they cannot
# justify weaker wording alone and are not passed to the evidence bar, which is computed on family P only in
# another notebook. The lag 1 level cells of S2 are identified by `companion_lag1_ids` so they can be shown next
# to family P with their S2-adjusted values; they cannot create a pass. French US is a stand-in for the S&P 500,
# not the S&P 500. The stored history is current vintage and the foreign-currency weights are constant 2025
# means (protocol, alignment).

# %% [markdown] sources

# %%
results.write("research/phase2/v2/results/03_secondary.json")
print("wrote research/phase2/v2/results/03_secondary.json")
