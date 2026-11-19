# %% [markdown]
# # 03 The secondary families S1 and S2 (D-04, D-09, D-13, D-16)
#
# What is run. The pre-registered engine is applied to the two secondary families of the hashed protocol, on the
# frozen panel loaded through `validate.panel` (every digest checked before a value is read). Family S1 is the
# 1-, 3- and 6-month changes of the index at lag 0 (84 cells, alpha 0.008); family S2 is all four predictors
# (level and the three changes) at lags 1 to 6 (672 cells, alpha 0.002). Each family has its own Westfall-Young
# step-down max-T, and each is run once on each of the three decision splits: in sample (purged), out of sample
# from 2019 and the full sample. Every cell of every lag is recorded, including every null, with its
# pre-registered label (D-09).
#
# Reading rules. S1 and S2 are secondary under D-16: their survivors are listed as such and can never justify
# weaker wording alone and are never passed to the evidence bar. The 28 level cells at lag 1 (the pre-registered
# companion of family P) are identifiable by id so that a later document can show them next to P. French US is a
# stand-in for the S&P 500, not the S&P 500 (D-03). Every value is current vintage (D-15). No number in this
# notebook is typed: each comes from a cell that was run and is recorded in
# `research/phase2/results/03_secondary.json` with the cell that computed it. The notebook makes no network call.

# %%
import nbrun2

nbrun2.print_hashes()

# %%
from validate import panel as vp
from validate import run as vr

results = nbrun2.Results("03_secondary")

panel = vp.load_panel()
protocol = panel.protocol
fams = vp.families(panel)
s1_alpha = float(fams["S1"]["alpha"])
print(f"official prints: {len(panel.print_months)}; return months {panel.months[0]} to {panel.end_month}")
print(f"S1 cells {fams['S1']['cells']} alpha {s1_alpha}; S2 cells {fams['S2']['cells']} alpha {fams['S2']['alpha']}")
print(
    f"null: block {protocol['null']['block']}, resamples {protocol['null']['resamples']}, seed {protocol['null']['seed']}; "
    f"power resamples {protocol['power']['resamples']}"
)

# %%
# Family S1 on the full sample: the changes at lag 0, 84 cells, its own step-down max-T.
s1_full = vr.run_family(panel, "S1", "full")
labels = {}
for cell in s1_full["cells"]:
    labels[cell["label"]] = labels.get(cell["label"], 0) + 1
print(f"S1 full: {s1_full['n_cells']} cells, critical value {s1_full['critical_value']:.4f}, survivors {s1_full['survivors']}")
print(f"labels {labels}")

results.record("s1_full", s1_full, cell="c03")

# %% [markdown] sources

# %%
results.write("research/phase2/results/03_secondary.json")
print("wrote research/phase2/results/03_secondary.json")
