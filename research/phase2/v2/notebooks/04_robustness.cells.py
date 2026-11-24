# %% [markdown]
# # 04 Robustness, protocol version 2: the pre-registered sub-samples and sensitivities of family P
#
# What is run. Family P of protocol version 2 (the index level at lag 0 against the six targets at horizons 1, 3, 6
# and 12 months, 24 cells; Bitcoin was removed by the owner on 2026-11-23) is re-run exactly as
# `validate.run.run_family` runs it for the decision splits, on the four pre-registered descriptive sub-samples of
# the protocol (`[subsamples]`): the out-of-sample prints without the prints of the distortion range, the
# full-sample prints without that range, the prints before the range and the prints from the range on. It is also
# re-run for the pre-registered sensitivities (`[sensitivities]`): the unpurged in-sample split, and the block
# lengths 3 and 12 on the in-sample purged and the full split. The range, its two end months, the block lengths and
# the resampling settings (block, resamples, seed) all come from the hashed protocol and the frozen panel; the
# engine is the pinned one.
#
# Reading rules. Every result here is a descriptive companion of family P. A sub-sample or a sensitivity is reported
# next to the verdict; it cannot create a pass and it cannot remove one (D-04, protocol `[evidence_bar]` companions).
# The verdict itself lives only in the primary notebook. French US is a stand-in for the S&P 500, not the S&P 500
# (D-03). Labels are the pre-registered ones: significant at the family level, effects at or above the minimum
# detectable correlation excluded, or not determined (D-09). Every value is current vintage (D-15). No number in this
# notebook is typed: each comes from a cell that was run and is recorded in
# `research/phase2/v2/results/04_robustness.json` with the cell that computed it.

# %%
import nbrun2

nbrun2.print_hashes(version=2)

# %%
import power_rules
from validate import panel as vp
from validate import run as vr

results = nbrun2.Results("04_robustness", version=2)

panel = vp.load_panel(protocol_file=vp.PROTOCOL_FILE_V2)
protocol = panel.protocol
assert protocol["meta"]["version"] == 2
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

# %%
# The sensitivities of the protocol (`[sensitivities]`), all of family P, all reported and never deciding:
# the unpurged in-sample split, and the two other block lengths on the in-sample purged and the full split.
ROLE_SENSITIVITY = "descriptive sensitivity of P; reported and never deciding; cannot change the evidence bar"

unpurged = vr.run_family(panel, "P", "in_sample_unpurged")
unpurged["role"] = ROLE_SENSITIVITY
n_unpurged = sorted({cell["n"] for cell in unpurged["cells"]})
print(f"in_sample_unpurged: {unpurged['n_cells']} cells, N {n_unpurged}, survivors at the family alpha {len(unpurged['survivors'])}")

block_sensitivity = {}
for block in protocol["sensitivities"]["blocks"]:
    block_sensitivity[str(block)] = {}
    for split in ("in_sample_purged", "full"):
        outcome = vr.run_family(panel, "P", split, block=int(block))
        assert outcome["block"] == int(block)
        assert outcome["resamples"] == int(protocol["null"]["resamples"]) and outcome["seed"] == int(protocol["null"]["seed"])
        outcome["role"] = ROLE_SENSITIVITY
        block_sensitivity[str(block)][split] = outcome
        print(
            f"block {block}, {split}: {outcome['n_cells']} cells, critical value {outcome['critical_value']:.4f}, "
            f"survivors at the family alpha {len(outcome['survivors'])}"
        )

labels = {cell["label"] for cell in unpurged["cells"]}
for by_split in block_sensitivity.values():
    for outcome in by_split.values():
        labels |= {cell["label"] for cell in outcome["cells"]}
print("labels used:", sorted(labels))
assert labels <= {power_rules.LABEL_SIGNIFICANT, power_rules.LABEL_NOT_DETERMINED, power_rules.LABEL_EXCLUDED}

results.record("unpurged_in_sample", unpurged, cell="c04")
results.record("block_sensitivity", block_sensitivity, cell="c04")
results.record("block_sensitivity_lengths", [int(b) for b in protocol["sensitivities"]["blocks"]], cell="c04")

# %% [markdown]
# ## How to read this notebook
#
# The sub-sample results were produced by cell c03 and the unpurged split and the block-length sensitivities by cell
# c04. Each is a descriptive companion of family P with the role string recorded next to it; none of them is a test
# of the evidence bar, none carries a verdict and none can create or remove a pass. The sample sizes (N per cell)
# are in each cell record; with fewer prints, and with the same persistent index level, the minimum detectable
# correlations are larger, so most cells are expected to be labelled not determined (D-09). The unpurged split lets
# some windows reach into 2019, which is why it is not the in-sample split of the decision. The block-length runs
# keep the protocol's resamples and seed and change only the block. The stored history is current vintage and the
# foreign-currency weights are constant 2025 means applied to all history (protocol, alignment). French US is a
# stand-in for the S&P 500, not the S&P 500. Nothing here is a forecast.

# %% [markdown] sources

# %%
results.write("research/phase2/v2/results/04_robustness.json")
print("wrote research/phase2/v2/results/04_robustness.json")
