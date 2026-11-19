# Validation of GLI v1.0 against returns (brief phase 2)

Status: results for the owner, awaiting gate G3. Every number below is the current vintage of the data, read from an executed notebook's results file or from the pre-registered protocol; the marker after a number names the notebook cell or file it came from. Until the owner decides at G3, the standing line applies to every response and nothing in this document is adopted.

## Evidence bar verdict

**Evidence bar: not met<!-- cell:02_primary/c08 -->** (family P<!-- file:research/phase2/protocol.toml -->; in-sample survivors: 0<!-- cell:02_primary/c08 -->; threshold for an out-of-sample pass: not defined<!-- cell:02_primary/c08 -->).

The pre-registered rule: Survivors are the cells of family P whose in-sample purged step-down max-T adjusted p is at most the family alpha. A survivor passes when its out-of-sample r keeps the in-sample sign and its one-sided out-of-sample resampling p (in the in-sample sign direction, resampling out-of-sample months only) is at most oos_alpha divided by the number of survivors. This is Bonferroni over the survivors, that is the first Holm step applied to every survivor, the conservative reading of Holm, exactly as power_rules.evidence_bar computes it. The bar is met when at least one survivor passes.<!-- file:research/phase2/protocol.toml -->

| In-sample survivor (cell id) | Target | Keeps its in-sample sign out of sample | Out-of-sample one-sided resampling p | Passes (p at most the threshold) |
|---|---|---|---|---|
| none: no cell of family P was significant at the family level in sample | - | - | - | - |

<!-- cell:02_primary/c08 --> <!-- file:research/phase2/protocol.toml -->

## Proposed disclaimer wording

The standing sentence, carried on every response until G3: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The proposed sentence, computed by the pre-registered wording rule from the verdict above: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

The sentence in force now: "The index has not been shown to forecast returns.<!-- file:research/phase2/disclaimer.toml -->"

This is a proposal for the owner to approve or leave at G3. Nothing is adopted here; the change, if the owner makes it, is one edit of the `in_force` key in `research/phase2/disclaimer.toml`.
