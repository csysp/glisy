# Synthetic service fixtures

EVERY FILE UNDER THIS DIRECTORY IS SYNTHETIC. None is a publisher response, none was ever fetched,
and none belongs under `tests/fixtures` (which holds only recorded responses). Each body has a
sidecar (`<name>.meta.json`) with `"synthetic": true`, the generator that wrote it
(`generated_by`) and the recorded files it was derived from (`derived_from`). The sidecar key
`fetched_utc` holds the sentinel `1970-01-01T00:00:00Z`, which means "never fetched".

## Why these files exist

The service reads FRED vintages through the keyed v1 `series/observations` route with a real-time
range (one request per series and page). No keyed v1 response has ever been recorded: the project has
no API key (D-07), and a request without a key answers 400 (`tests/fixtures/fred/v1_observations_no_key.json`).
The row shape `{realtime_start, realtime_end, date, value}`, the value `"."` for a missing value, the
end date `9999-12-31` for a current row and the paging fields `count`, `offset` and `limit` are
documentation-level knowledge only. This is assumption **A1** (brief phase 4 research; recorded in
`docs/DECISIONS.md` by plan 04-16). The documents here reproduce that shape so the parser and the
paging logic can be tested offline.

**The first keyed live run must record a real v1 response and replace these files.** Until then no
result may be presented as proof that the live v1 shape is as assumed.

## Generator

`tests/service/svc_synthetic.py`, function `build_committed`. Every number is derived from a recorded
file at generation time; none is typed. `tests/service/test_svc_fixtures_service.py` regenerates all
six files into a temporary directory and compares them byte for byte, so a hand edit fails the test.
The files are marked `-text` in `.gitattributes` and scanned by `research/phase0/scrub_check.py`.

## Files

| File | Derived from (recorded) | What it is |
|---|---|---|
| `fred_v1/WALCL_rt_page1.json` | `tests/fixtures/alfred/downloaddata_post_walcl.zip` | Page 1 (offset 0, limit 5) of a WALCL real-time document built from the recorded vintage matrix (vintages 2020-01-09, 2020-01-16, 2020-01-23). |
| `fred_v1/WALCL_rt_page1.meta.json` | same | Sidecar of page 1: canonical request URL without any key, `sha256` of the body, `synthetic: true`. |
| `fred_v1/WALCL_rt_page2.json` | `tests/fixtures/alfred/downloaddata_post_walcl.zip` | Page 2 (offset 5, limit 5) of the same document, 3 rows; holds the observation 2020-01-15 first known at vintage 2020-01-16 and 2020-01-22 first known at 2020-01-23. |
| `fred_v1/WALCL_rt_page2.meta.json` | same | Sidecar of page 2. |
| `fred_v1/WTREGEN_rt.json` | `tests/fixtures/alfred/vintage_wtregen_20251105.csv`, `tests/fixtures/alfred/vintage_wtregen_20251204.csv` | A WTREGEN real-time document with two vintages per observation: the recorded unit switch (957.990 at vintage 2025-11-05, 957990 at vintage 2025-12-04 for 2025-10-29). |
| `fred_v1/WTREGEN_rt.meta.json` | same | Sidecar of the WTREGEN document. |

The three documents also carry `"synthetic": true` in their body, so a body separated from its
sidecar still says what it is.

## svg/ (synthetic golden renders)

The three files under `svg/` are renders of SYNTHETIC points by `src/gli/svg.py` (`render_svg`). The
points are typed in `tests/service/test_svc_chart_svg.py`; the files contain no data from any source,
no publisher response and no recorded value, and have no sidecar. They are compared byte for byte by
that test and are written only by the renderer (`GLI_WRITE_SVG_GOLDENS=1`), never edited by hand. The
rule for this directory is `svg_problems` in `tests/service/test_svc_fixtures_service.py`: every file
under `svg/` ends in `.svg` and is listed here, and no other top-level directory exists besides
`fred_v1/` and `svg/`.

| File | What it is |
|---|---|
| `svg/official_backfill_and_live.svg` | Nine synthetic official points: six back-test (dashed) and three live (solid), scores including 0.0, 16.0, 84.0 and 100.0. |
| `svg/single_point.svg` | One synthetic live point. |
| `svg/empty.svg` | No point: the axes, the bands and the text "no official print yet". |

## Rules

- Never copy a file from here into `tests/fixtures`, and never record a synthetic file as evidence of a
  publisher response.
- No sidecar URL holds an API key parameter; the integrity test rejects one.
