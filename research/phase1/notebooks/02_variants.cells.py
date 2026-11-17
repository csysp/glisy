# %% [markdown]
# # 02 Variants: the pre-registered grid, reported and not adopted
#
# Tracer version: one variant (6-month growth only) through the real pipeline, compared with
# the frozen run. Every number is at current vintage (D-13).

# %%
import nbrun

nbrun.print_hashes()

# %%
import json

import variant_grid as vg
from liqindex import pipeline
from liqio.inputs import load_observations
from liqio.methodology_file import load_methodology

params, methodology_digest = load_methodology()
prereg = vg.load_prereg()
obs = load_observations()
end = pipeline.last_complete_month(obs, params)
frozen = vg.run_variant(vg.FROZEN_ID, obs, params, end=end)
frozen_stats = vg.frozen_metrics(frozen, prereg)
results = nbrun.Results("02_variants")
table = {}
print("last complete month", end)
print("frozen run, own span:", json.dumps(frozen_stats, sort_keys=True))

# %%
table.update(vg.run_family("growth", obs, params, prereg, end=end, frozen_frame=frozen, cell="c03", only=["growth_6m"]))
print(vg.format_family(table, frozen_stats))

# %% [markdown]
# The variant is reported next to the frozen run; none is adopted (the methodology file and
# its hash are unchanged).

# %% [markdown] sources

# %%
results.record("end_month", end, cell="c02")
results.record("frozen", frozen_stats, cell="c02")
results.record("variants", {k: v for k, v in table.items()}, cell="c03")
results.write("research/phase1/results/02_variants.json")
print("recorded", sorted(table))
