# %% [markdown]
# # 02 Variants: the pre-registered grid against the frozen run
#
# Purpose (plan 02-11, ROADMAP SC2, D-05, D-10, D-16). Every variant in the pre-registered
# grid (`research/phase1/preregistered.toml`, `[[variants.grid]]`) is run on the recorded
# inputs and compared with the frozen GLI v1.0 run on the months they have in common and on
# the variant's own span, with the pre-registered metrics and N stated each time.
#
# Variants are reported, not adopted: the methodology file and its hash are untouched, and
# no variant is recommended here. The owner judges at gate G2.
#
# Every number is current vintage (the history as published on the pull date). The dollar
# pillar is the synthetic dollar index.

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
print("current vintage; methodology sha256", methodology_sha)
print("history end", END, "| frozen prints N", FROZEN_METRICS["N"], "from", FROZEN_METRICS["first"], "to", FROZEN_METRICS["last"])
print("grid ids", len(variant_grid.VARIANT_IDS))

# %% [markdown] sources

# %%
# growth family: only the single six-month leg in this first slice
VARS["growth_6m"] = variant_grid.variant_entry("growth_6m", obs, params, FROZEN, PRE, end=END, cell="c03")
entry = VARS["growth_6m"]
print("growth_6m: own span N", entry["own"]["N"], entry["own"]["first"], "to", entry["own"]["last"])
print("growth_6m: common N", entry["common"]["N"], "mean abs headline diff", entry["common"]["mean_abs_diff"])
print("growth_6m: share of common months in a different band", entry["common"]["share_different_band"])

# %%
# the methodology file and the parameters are unchanged after the grid ran
assert params == params_before
_, sha_after = load_methodology()
assert sha_after == methodology_sha
rec.record("frozen", FROZEN_METRICS, cell="c04")
rec.record("variants", VARS, cell="c04")
rec.record("history_end", END, cell="c04")
rec.record("methodology_unchanged", True, cell="c04")
rec.write("research/phase1/results/02_variants.json")
print("recorded", sorted(rec.values))
