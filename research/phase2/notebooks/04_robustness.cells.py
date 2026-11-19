# %% [markdown]
# # 04 Robustness: the pre-registered sub-samples and sensitivities of family P
#
# What is run. Family P (the index level at lag 0 against the seven targets at horizons 1, 3, 6 and 12 months, 28
# cells) is re-run exactly as `validate.run.run_family` runs it for the decision splits, on the four pre-registered
# descriptive sub-samples of the protocol (`[subsamples]`): the out-of-sample prints without the prints of the
# distortion range, the full-sample prints without that range, the prints before the range and the prints from the
# range on. The range, its two end months and the resampling settings (block, resamples, seed) all come from the
# hashed protocol and the frozen panel; the engine is the pinned one.
#
# Reading rules. Every result here is a descriptive companion of family P. A sub-sample or a sensitivity is reported
# next to the verdict; it cannot create a pass and it cannot remove one (D-04, protocol `[evidence_bar]` companions).
# The verdict itself lives only in the primary notebook. French US is a stand-in for the S&P 500, not the S&P 500
# (D-03). Labels are the pre-registered ones: significant at the family level, effects at or above the minimum
# detectable correlation excluded, or not determined (D-09). Every value is current vintage (D-15). No number in this
# notebook is typed: each comes from a cell that was run and is recorded in
# `research/phase2/results/04_robustness.json` with the cell that computed it.

# %%
import nbrun2

nbrun2.print_hashes()

# %%
import power_rules
from validate import panel as vp
from validate import run as vr

results = nbrun2.Results("04_robustness")

panel = vp.load_panel()
protocol = panel.protocol
exclude = protocol["subsamples"]["exclude"]

print(f"official prints: {len(panel.print_months)}; return months {panel.months[0]} to {panel.end_month}")
print(f"distortion range excluded in the sub-samples: {exclude[0]} to {exclude[1]} ({protocol['subsamples']['exclude_reason']})")
print(protocol["targets"][0]["caption"])

ROLE_COMPANION = "descriptive companion of P; cannot change the evidence bar"

results.record("subsample_exclude", list(exclude), cell="c02")
results.record("subsample_exclude_reason", protocol["subsamples"]["exclude_reason"], cell="c02")
results.record("subsample_sets", list(protocol["subsamples"]["sets"]), cell="c02")

# %%
# Family P on the four pre-registered sub-samples, with the protocol's own resampling settings.
SUBSAMPLE_SPLITS = ("out_of_sample_ex_distortion", "full_ex_distortion", "before_distortion", "from_distortion")

subsamples = {}
for split in SUBSAMPLE_SPLITS:
    outcome = vr.run_family(panel, "P", split)
    outcome["role"] = ROLE_COMPANION
    subsamples[split] = outcome
    n_by_h = {}
    for cell in outcome["cells"]:
        n_by_h.setdefault(f"h{cell['h']}", set()).add(cell["n"])
    print(
        f"{split}: {outcome['n_cells']} cells, N by horizon "
        f"{ {h: sorted(v) for h, v in n_by_h.items()} }, survivors at the family alpha {len(outcome['survivors'])}"
    )

labels = sorted({cell["label"] for outcome in subsamples.values() for cell in outcome["cells"]})
print("labels used:", labels)
assert set(labels) <= {power_rules.LABEL_SIGNIFICANT, power_rules.LABEL_NOT_DETERMINED, power_rules.LABEL_EXCLUDED}

spans = {split: vp.split_span(panel, split).as_dict() for split in SUBSAMPLE_SPLITS}
for split, span in spans.items():
    print(f"{split}: return months {span['first_month']} to {span['last_month']} ({span['n_months']} months)")

results.record("subsamples", subsamples, cell="c03")
results.record("subsample_spans", spans, cell="c03")

# %% [markdown]
# ## How to read this notebook
#
# The sub-sample results were produced by cell c03. Each sub-sample is a descriptive companion of family P with the
# role string recorded next to it; none of them is a test of the evidence bar, none carries a verdict and none can
# create or remove a pass. The sample sizes (N per cell) are in each cell record; with fewer prints, and with the
# same persistent index level, the minimum detectable correlations are larger, so most cells are expected to be
# labelled not determined (D-09). The stored history is current vintage and the foreign-currency weights are
# constant 2025 means applied to all history (protocol, alignment). French US is a stand-in for the S&P 500, not
# the S&P 500. Nothing here is a forecast.

# %% [markdown] sources

# %%
results.write("research/phase2/results/04_robustness.json")
print("wrote research/phase2/results/04_robustness.json")
