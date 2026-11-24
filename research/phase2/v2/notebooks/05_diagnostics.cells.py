# %% [markdown]
# # 05 Diagnostics, protocol version 2: the Stambaugh channel and the v1.1 band variant (described, not applied)
#
# What is run. Two diagnostics fixed by the hashed protocol (`[diagnostics]`), both reported and neither deciding.
#
# 1. The Stambaugh channel (protocol version 2, six targets; Bitcoin was removed by the owner on 2026-11-23). The index
# level is a persistent series, and the size of a level test is distorted when
# the innovation of its autoregression is correlated with the same-month return. For each of the six targets this
# notebook records the AR(1) coefficient of the level over the official prints, the correlation between the level's
# AR(1) innovation and the same-month return, and the number of pairs. Next to it, copied from the pinned design
# simulations file, the simulated sizes of the Hodrick 1B interval, the Newey-West interval and the resampling test
# at innovation correlations 0, -0.4 and -0.8, so the size distortion of the level tests is stated, not hidden.
#
# 2. The band variant. The band-trigger proposal that the owner carried to this phase as a named v1.1 candidate
# (empirical percentile edges instead of the frozen edges) is DESCRIBED here and nothing more: the mean forward log
# return at lag 0 by band, with a moving-block bootstrap 95 percent interval, under the frozen edges for the full
# and the out-of-sample prints, and under the percentile edges of the purged in-sample scores for the out-of-sample
# prints. It is no test, it is in no family, it has no effect on the frozen run or on the evidence bar, and it is
# not an adoption: adopting it would be a new methodology version with full recomputation and an overlap period.
#
# Reading rules. French US is a stand-in for the S&P 500, not the S&P 500 (D-03). Every value is current vintage
# (D-15). Nothing here is a forecast. No number in this notebook is typed: each comes from a cell that was run and is
# recorded in `research/phase2/v2/results/05_diagnostics.json` with the cell that computed it.

# %%
import nbrun2

nbrun2.print_hashes(version=2)

# %%
import csv
import hashlib
import json
import random
from pathlib import Path

import inference
import numpy as np
from liqindex import stages
from validate import panel as vp

results = nbrun2.Results("05_diagnostics", version=2)

panel = vp.load_panel(protocol_file=vp.PROTOCOL_FILE_V2)
protocol = panel.protocol
band_rules = protocol["diagnostics"]["band_variant"]
targets = [t["id"] for t in protocol["targets"]]
print(f"official prints: {len(panel.print_months)}; return months {panel.months[0]} to {panel.end_month}")
print(protocol["targets"][0]["caption"])

# The frozen band edges and names come from the frozen methodology file loaded by the panel (never typed here).
edges_frozen = [float(e) for e in panel.params["bands"]["edges"]]
band_names = list(panel.params["bands"]["names"])
assert edges_frozen == [float(e) for e in band_rules["edges_frozen"]], "protocol edges differ from the methodology file"

# The bands assigned from the level predictor must equal the frozen history's band column for every official print.
history_bands = {}
with open(protocol["frozen"]["history"], newline="", encoding="utf-8") as handle:
    for row in csv.DictReader(handle):
        if row["official"] == "true":
            history_bands[row["period"]] = row["band"]
level = panel.predictors["level"]
assigned = {m: stages.band_of(level[m], edges_frozen, band_names) for m in panel.print_months}
assert set(history_bands) == set(panel.print_months)
assert all(assigned[m] == history_bands[m] for m in panel.print_months), "level-based bands differ from the frozen band column"
print(f"bands from the level predictor equal the frozen band column for all {len(history_bands)} official prints")

results.record("n_prints", len(panel.print_months), cell="c02")
results.record("band_names", band_names, cell="c02")
results.record("edges_frozen", edges_frozen, cell="c02")
results.record("frozen_bands_equal_history", True, cell="c02")
results.record("frozen_bands_checked", len(history_bands), cell="c02")

# %%
# The Stambaugh channel: AR(1) of the level over the official prints, and the correlation of its innovation with
# the same-month return of each target (month M of the print, a diagnostic, not a forecast pairing).
months = list(panel.print_months)
x = np.array([level[m] for m in months], dtype=float)
design = np.column_stack([np.ones(len(x) - 1), x[:-1]])
coef, *_ = np.linalg.lstsq(design, x[1:], rcond=None)
intercept, phi = float(coef[0]), float(coef[1])
innovation = x[1:] - design @ coef
rows = [panel.months.index(m) for m in months[1:]]  # the same-month return row of each innovation
print(f"AR(1) of the level over {len(x)} prints: coefficient {phi:.4f}, intercept {intercept:.4f}, {len(innovation)} innovations")

stambaugh = {}
for column, target in enumerate(targets):
    same_month = panel.monthly[rows, column]
    corr = float(np.corrcoef(innovation, same_month)[0, 1])
    stambaugh[target] = {"ar1": phi, "intercept": intercept, "innovation_corr": corr, "n": len(innovation)}
    print(f"{target}: innovation correlation with the same-month return {corr:+.4f} (n {len(innovation)})")

results.record("stambaugh", stambaugh, cell="c03")
results.record(
    "stambaugh_role",
    "descriptive diagnostic (protocol diagnostics): reported next to the design-simulation sizes, never deciding, in no family",
    cell="c03",
)

# %%
# The design-simulation sizes, copied from the pinned file at the three innovation correlations of the protocol.
DESIGN = "research/phase2/protocol_sims/design_sims.json"
pin = protocol["engine"]["sha256"][DESIGN]
design_bytes = Path(DESIGN).read_bytes()
design_sha = hashlib.sha256(design_bytes).hexdigest()
assert design_sha == pin, "design_sims.json differs from the engine pin in the protocol"
print(f"design_sims.json sha256 {design_sha} equals the protocol's engine pin")
sims = json.loads(design_bytes.decode("utf-8"))

wanted = [float(c) for c in sims["config"]["size_innovation_corr"]]
rows_by_key = {key: row for key, row in sims["size"].items() if float(row["innovation_corr"]) in wanted}
assert set(rows_by_key) == set(sims["size"])
by_corr = {}
for key, row in rows_by_key.items():
    by_corr.setdefault(str(row["innovation_corr"]), {})[key] = row
for corr, rows_here in by_corr.items():
    print(f"innovation correlation {corr}: {len(rows_here)} size rows")

design_sizes = {
    "source": DESIGN,
    "sha256": design_sha,
    "pinned_sha256": pin,
    "section": "size",
    "innovation_corrs": wanted,
    "config": {
        "size_n": sims["config"]["size_n"],
        "size_reps": sims["config"]["size_reps"],
        "rho": sims["config"]["rho"],
        "block": sims["config"]["block"],
        "note": sims["config"]["note"],
    },
    "rows": rows_by_key,
}
results.record("design_sizes", design_sizes, cell="c04")

# %%
# The band variant, described only (D-07). Mean forward log return at lag 0 by band, per target and horizon.
horizons = [int(h) for h in protocol["horizons"]["values"]]
BLOCK = int(band_rules["block"])
RESAMPLES = int(band_rules["resamples"])
SEED = int(band_rules["seed"])
percent_levels = edges_frozen  # the 16th, 31st, 69th and 84th percentiles: the frozen edge numbers read as percent levels
ROLE_BAND = "descriptive only (D-07): no test, in no family, no effect on the frozen run or the evidence bar"


def split_data(split, h):
    """Prints, level scores and the (prints x targets) forward sums of the lag 0 level cell of ``split`` at horizon ``h``."""
    specs = [s for s in vp.cell_specs(panel, "P", split) if s.cell.h == h]
    span = vp.split_span(panel, split)
    monthly = panel.monthly[span.first_row : span.last_row + 1]
    first = specs[0]
    assert all(s.prints == first.prints for s in specs)
    forward = np.column_stack([inference.forward_sums(monthly, s.cell.offsets, s.cell.lag, s.cell.h)[:, s.cell.target] for s in specs])
    assert [s.target_id for s in specs] == targets
    return list(first.prints), np.asarray(first.cell.x, dtype=float), forward


def band_numbers(scores, edges):
    """Band number of each score, lower-inclusive (an edge belongs to the band above it)."""
    return np.searchsorted(np.asarray(edges, dtype=float), np.asarray(scores, dtype=float), side="right")


def describe(bands, forward, h):
    """Per band: count, and per target the mean forward return with a moving-block bootstrap 95 percent interval."""
    n = len(bands)
    index = inference.resample_index(n, BLOCK, inference.block_starts(n, BLOCK, RESAMPLES, random.Random(SEED)))
    drawn_bands, drawn_forward = bands[index], forward[index]  # (resamples, n), (resamples, n, targets)
    out = {}
    for k, name in enumerate(band_names):
        member = bands == k
        mask = drawn_bands == k
        counts = mask.sum(axis=1)
        defined = counts > 0
        sums = (mask[:, :, None] * drawn_forward).sum(axis=1)
        entry = {"count": int(member.sum()), "undefined_resamples": int((~defined).sum()), "defined_resamples": int(defined.sum()), "targets": {}}
        for column, target in enumerate(targets):
            if member.sum() == 0 or not defined.any():
                entry["targets"][target] = {"mean": None, "ci_low": None, "ci_high": None}
                continue
            means = sums[defined, column] / counts[defined]
            lo, hi = np.percentile(means, [2.5, 97.5])
            entry["targets"][target] = {"mean": float(forward[member, column].mean()), "ci_low": float(lo), "ci_high": float(hi)}
        out[name] = entry
    return out


def run_config(split, edges_for):
    by_horizon = {}
    for h in horizons:
        prints, scores, forward = split_data(split, h)
        edges = edges_for(h)
        bands = band_numbers(scores, edges)
        by_horizon[f"h{h}"] = {
            "n": len(prints),
            "first_print": prints[0],
            "last_print": prints[-1],
            "edges": [float(e) for e in edges],
            "bands": describe(bands, forward, h),
        }
    return by_horizon


def percentile_edges(h):
    _, in_sample_scores, _ = split_data("in_sample_purged", h)
    return [float(v) for v in np.percentile(in_sample_scores, percent_levels)]


configs = {
    "frozen_edges_full": {"edges": "frozen", "split": "full", "by_horizon": run_config("full", lambda h: edges_frozen)},
    "frozen_edges_out_of_sample": {"edges": "frozen", "split": "out_of_sample", "by_horizon": run_config("out_of_sample", lambda h: edges_frozen)},
    "percentile_edges_out_of_sample": {
        "edges": "percentiles of the purged in-sample scores",
        "split": "out_of_sample",
        "by_horizon": run_config("out_of_sample", percentile_edges),
    },
}
for name, config in configs.items():
    for h, block in config["by_horizon"].items():
        counts = {b: v["count"] for b, v in block["bands"].items()}
        empty = [b for b, v in counts.items() if v == 0]
        print(f"{name} {h}: N {block['n']}, edges {[round(e, 2) for e in block['edges']]}, counts {counts}, empty bands {empty}")

band_variant = {
    "role": ROLE_BAND,
    "statistic": band_rules["statistic"],
    "interval": band_rules["interval"],
    "block": BLOCK,
    "resamples": RESAMPLES,
    "seed": SEED,
    "percentile_levels": percent_levels,
    "band_names": band_names,
    "configs": configs,
}
results.record("band_variant", band_variant, cell="c05")

# %% [markdown]
# ## How to read this notebook
#
# The Stambaugh figures were produced by cell c03 and the copied design-simulation sizes by cell c04: the size of a
# level test is distorted when the level's innovation and the same-month return are correlated, the simulated sizes
# at innovation correlations 0, -0.4 and -0.8 show how large that distortion is at the sample sizes of the design
# file, and the measured correlations in cell c03 say where in that range each target falls. Both are descriptive
# and decide nothing. The band variant of cell c05 is the named v1.1 candidate described, not applied: each band
# reports its count, the mean forward log return of its prints and a moving-block bootstrap 95 percent interval
# (block 12, resamples that contain no print of a band are counted and left out of that band's interval, a band
# with no print reports a count of 0 and no values). The bands under the frozen edges were checked to equal the
# frozen history's band column for every official print. The intervals are descriptive, the number of prints in a
# band is often small, overlapping forward windows and a persistent level make neighbouring prints dependent, and
# nothing here is a test, a family member, a verdict or a forecast. French US is a stand-in for the S&P 500, not
# the S&P 500. The stored history is current vintage and the foreign-currency weights are constant 2025 means.

# %% [markdown] sources

# %%
results.write("research/phase2/v2/results/05_diagnostics.json")
print("wrote research/phase2/v2/results/05_diagnostics.json")
