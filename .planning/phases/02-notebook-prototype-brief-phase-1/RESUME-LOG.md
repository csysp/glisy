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
- Next: wave 3 (02-05, methodology file), then waves 4 to 8 ending at the G2 checkpoint (02-15).

(Where this session left off is updated at the end of each wave.)
