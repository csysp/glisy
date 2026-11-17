# Resume log: Phase 2 (brief phase 1, notebook prototype)

Hand-over between Claude sessions, newest last.

## Session 2 resumes after the other Claude (cloud session, 2026-11-17)

### Where this session started
- The other Claude session had worked on `origin/claude/charming-galileo-7m5f3p` (6 commits, tip `ea10168`, "docs(02): draft phase plans (pending plan check)"). My branch `claude/admiring-meitner-yupx2k` was at `3aebb90`; the other branch was a pure fast-forward of it, so it was merged with `--ff-only` and pushed.
- Done by the other session: Phase 2 context and discussion log, owner decisions K36 (formula in research code only until G2) and K37 (goldens from publisher values), working readings K38 and K40 (go to G2, not decided), deviation K39 (history fixtures under `tests/fixtures_history/`), research (D-23..D-34), pattern map, validation strategy, 15 draft plans 02-01 to 02-15 in 8 waves.
- Not done: plan check, any execution. No `research/phase1/` code or fixtures existed.

### What this session did first
- Ran the two deterministic probes (84 verify commands: no findings) and the plan checker: 0 blockers, 1 warning (02-02 lists 68 files, mostly generated data), 1 info (02-05 is `autonomous: true` but can hit a blocking stop). No plan revision. Plans accepted as written.
- Started wave execution at wave 1 (02-01).

### Where this session left off
Progress log (newest last):
- Wave 1 (02-01 scaffold) merged. All 46 transitive packages added to `uv.lock` checked: PyPI registry, hashes recorded; runtime `dependencies = []` unchanged.
- Wave 2 (02-02 inputs, 02-03 China inputs, 02-04 pre-registered rules `preregistered.toml`, SHA-256 67972ef4...) merged, plus follow-up 02-03b (PBOC Balance Sheet retries, census regenerated). Gate after merge: 574 fast tests, scrub 0 hits (843 files), build ok, no `src/gli`, 143 of 300 requests used.
- Findings to disclose at G2: the old PBOC file path answers 404 intermittently; China total assets use BIS x10 for 73 months (2002-12 and 2009-01 to 2014-12) because the 2009-2014 Balance Sheet pages still 404 after two attempts each; China M2 is single-source; PBOC-vs-BIS maximum relative difference 1.235e-6 (six months above 1e-6); a seam at 2005-12 to 2006-01 (z 4.03) not investigated; Phase 0 plausibility bands too narrow for the full history (proposal in the census, not adopted).
- The census file records the live request count: any later plan that adds requests means `census_pboc.py` must be re-run.
- Wave 3 (02-05) merged: `methodology/gli-v1.0.toml`, SHA-256 829b56937576071afc713c6fc68f87c470485a2ae78c8269cf56d068f3800f8c (matches its .sha256; the loader refuses a changed file; 6 mutations refused). Gate after merge: 625 fast tests, scrub 0 hits (845 files), no `src/gli`. K38/K40 readings are in the file, labelled working readings for G2. Do not edit the file: a change is `gli-v1.1.toml`.
- Wave 4 (02-06 formula `research/phase1/liqindex/`, 02-07 independent oracle `tests/oracle/` + hand golden tier `tests/golden/gli-v1.0/hand/`) merged. Independence verified by grep (0 cross references). Gate after merge: 709 fast tests, scrub 0 hits (848 files), methodology hash unchanged, no `src/gli`. Caveat: the oracle author also wrote the hand derivations, so real independence evidence comes from the 02-08 comparison with the separately written formula.
- Wave 5 (02-08) merged: formula vs independent oracle agree on all 168 months x 58 columns (9,744 cells, max relative difference 6.751e-13); formula reproduces the whole hand tier; one discrepancy found and fixed in the formula (`calendar.warmup_months` was ignored; no effect on the frozen v1.0); no tolerance loosened, no hand value edited (verified by git diff of frozen paths). Synthetic goldens `tests/golden/gli-v1.0/synthetic/` written; regenerating them is byte-identical. Gate after merge: 755 fast + 1 slow test, scrub 0 hits (852 files), methodology hash unchanged.
- Limit to remember: agreement between formula and oracle cannot show a misreading shared by every reader of the spec.
- Next: wave 6 (02-09 real history and trigger calibration, 02-10 flash/nowcast, 02-11 variant grid, 02-12 diagnostics), wave 7 (02-13 freeze, 02-14 PROTOTYPE.md), wave 8 (02-15, G2 checkpoint).

(Where this session left off is updated at the end of each wave.)
