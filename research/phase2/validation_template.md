# Validation of GLI v1.0 against returns (brief phase 2)

Status: results for the owner, awaiting gate G3. Every number below is the current vintage of the data, read from an executed notebook's results file or from the pre-registered protocol; the marker after a number names the notebook cell or file it came from. Until the owner decides at G3, the standing line applies to every response and nothing in this document is adopted.

## Evidence bar verdict

**Evidence bar: {{verdict:evidence_bar}}** (family {{protocol:evidence_bar.family}}; in-sample survivors: {{02_primary:evidence_bar.survivors|len}}; threshold for an out-of-sample pass: {{02_primary:evidence_bar.threshold|.4f?}}).

The pre-registered rule: {{protocol:evidence_bar.steps}}

{{table:02_primary:evidence_bar}}

## Proposed disclaimer wording

The standing sentence, carried on every response until G3: "{{disclaimer:standing}}"

The proposed sentence, computed by the pre-registered wording rule from the verdict above: "{{disclaimer:proposed}}"

The sentence in force now: "{{disclaimer:in_force}}"

This is a proposal for the owner to approve or leave at G3. Nothing is adopted here; the change, if the owner makes it, is one edit of the `in_force` key in `research/phase2/disclaimer.toml`.
