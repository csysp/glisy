# %% [markdown]
# # 04 Robustness: the pre-registered sub-samples and sensitivities of family P
#
# What is run. Family P (the index level at lag 0 against the seven targets at horizons 1, 3, 6 and 12 months, 28
# cells) is re-run exactly as `validate.run.run_family` runs it for the decision splits, on the four pre-registered
# descriptive sub-samples of the protocol (`[subsamples]`): the out-of-sample prints without the prints of the
# distortion range, the full-sample prints without that range, the prints before the range and the prints from the
# range on. It is also re-run for the pre-registered sensitivities (`[sensitivities]`): the unpurged in-sample
# split, the block lengths 3 and 12 on the in-sample purged and the full split, and the Bitcoin month-end taken one
# day earlier (Bitcoin cells only). The range, its two end months, the block lengths, the shift and the resampling
# settings (block, resamples, seed) all come from the hashed protocol and the frozen panel; the engine is the
# pinned one.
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

# %%
# The Bitcoin month-end sensitivity: the price stamped on the second-to-last calendar day of each month instead of
# the last. The daily fixture is hashed against the freeze manifest before it is read; only the Bitcoin column of
# the panel is replaced; only the Bitcoin cells are kept.
import hashlib
from dataclasses import replace
from pathlib import Path

import numpy as np
import returns_loader

FIXTURE = "tests/fixtures_returns/coinmetrics/priceusd_btc_1d.json"
BITCOIN_ID = "btc_coinmetrics"
entry = next(f for f in panel.freeze["files"] if f["fixture"] == "coinmetrics/priceusd_btc_1d.json")
assert entry["target"] == BITCOIN_ID
fixture_sha = hashlib.sha256(Path(FIXTURE).read_bytes()).hexdigest()
assert fixture_sha == entry["sha256"], "the daily Bitcoin fixture differs from the freeze manifest"
print(f"daily fixture sha256 {fixture_sha} equals the freeze manifest's entry")

daily = returns_loader.load_bitcoin_daily("tests/fixtures_returns", "priceusd_btc_1d")
shift_days = int(protocol["sensitivities"]["bitcoin_shift_days"])
shifted_returns = returns_loader.bitcoin_month_end_log_returns(daily, shift_days=shift_days)
unshifted_returns = returns_loader.bitcoin_month_end_log_returns(daily)

column = returns_loader.TARGET_IDS.index(BITCOIN_ID)
# Sanity: the unshifted rebuild over the panel months is the frozen Bitcoin column.
rebuilt = np.array([unshifted_returns[m] for m in panel.months])
frozen_gap = float(np.max(np.abs(rebuilt - panel.monthly[:, column])))
print(f"largest gap between the unshifted rebuild and the frozen Bitcoin column: {frozen_gap:.3e}")
assert frozen_gap < 1e-9

shifted_monthly = panel.monthly.copy()
shifted_monthly[:, column] = [shifted_returns[m] for m in panel.months]
shifted_panel = replace(panel, monthly=shifted_monthly)
changed = int(np.sum(~np.isclose(shifted_monthly, panel.monthly), axis=0)[column])
untouched = bool(np.array_equal(np.delete(shifted_monthly, column, axis=1), np.delete(panel.monthly, column, axis=1)))
print(f"Bitcoin months whose return changed: {changed} of {len(panel.months)}; other six columns untouched: {untouched}")
assert untouched


def bitcoin_cells(source_panel, split, role):
    outcome = vr.run_family(source_panel, "P", split)
    kept = [cell for cell in outcome["cells"] if cell["target"] == BITCOIN_ID]
    assert [cell["h"] for cell in kept] == [int(h) for h in protocol["horizons"]["values"]]
    return {
        "split": split,
        "family": "P",
        "block": outcome["block"],
        "resamples": outcome["resamples"],
        "seed": outcome["seed"],
        "role": role,
        "cells": kept,
    }


bitcoin_shift = {
    "shift_days": shift_days,
    "daily_fixture": FIXTURE,
    "daily_fixture_sha256": fixture_sha,
    "freeze_manifest_sha256_entry": entry["sha256"],
    "hash_matches": fixture_sha == entry["sha256"],
    "months_changed": changed,
    "role": ROLE_SENSITIVITY,
}
bitcoin_shift_reference = {"role": "the same Bitcoin cells without the shift, from the same code, for comparison only; " + ROLE_SENSITIVITY}
for split in ("full", "out_of_sample"):
    bitcoin_shift[split] = bitcoin_cells(shifted_panel, split, ROLE_SENSITIVITY)
    bitcoin_shift_reference[split] = bitcoin_cells(panel, split, bitcoin_shift_reference["role"])
    for shifted, plain in zip(bitcoin_shift[split]["cells"], bitcoin_shift_reference[split]["cells"]):
        print(f"{split} h{shifted['h']}: r {plain['r']:+.4f} unshifted, {shifted['r']:+.4f} shifted; N {shifted['n']}")

results.record("bitcoin_shift", bitcoin_shift, cell="c05")
results.record("bitcoin_shift_reference", bitcoin_shift_reference, cell="c05")

# %% [markdown]
# ## How to read this notebook
#
# The sub-sample results were produced by cell c03, the unpurged split and the block-length sensitivities by cell
# c04 and the Bitcoin month-end shift by cell c05. Each is a descriptive companion of family P with the role string
# recorded next to it; none of them is a test of the evidence bar, none carries a verdict and none can create or
# remove a pass. The sample sizes (N per cell) are in each cell record; with fewer prints, and with the same
# persistent index level, the minimum detectable correlations are larger, so most cells are expected to be labelled
# not determined (D-09). The unpurged split lets some windows reach into 2019, which is why it is not the
# in-sample split of the decision. The block-length runs keep the protocol's resamples and seed and change only the
# block. The Bitcoin shift replaces only the Bitcoin column (the daily fixture is hash-checked against the freeze
# manifest first) and keeps only the four Bitcoin cells; the unshifted reference next to it comes from the same
# code. The stored history is current vintage and the foreign-currency weights are constant 2025 means applied to
# all history (protocol, alignment). French US is a stand-in for the S&P 500, not the S&P 500. Nothing here is a
# forecast.

# %% [markdown] sources

# %%
results.write("research/phase2/results/04_robustness.json")
print("wrote research/phase2/results/04_robustness.json")
