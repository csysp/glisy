---
id: SEED-261213-scrollbar
status: dormant
planted: 2026-12-13
planted_during: Phase 5 G4 host work (owner request)
trigger_when: when planning the next change to the chart page window controls
scope: unknown
---

# SEED-261213-scrollbar: Replace the timeframe shift controls with a scroll bar and add 5y as a shiftable window

## Why This Matters

Owner request (2026-12-13): swap the date selection timeframe shift (Earlier, Later, Latest year and the start-month list, K183 to K185) for a scroll bar, and add the option for 5y as well, so a reader can drag a window across the history and shift a 5 year view, not only a 1 year view.

## Facts to design around
- **The shift is server-rendered per start offset.** Every 1y window is drawn by the server through `svg.render_svg`, so its geometry equals the stored renderer by construction. At 154 months with three overlay series that is 142 windows and a page of about 1.4 MB (839 KB without context). A scroll bar only changes the control; it still shows one of those pre-rendered windows, so the byte cost does not shrink.
- **5y costs much more.** The shift plan measured shifting 5y at 95 offsets and about 1.36 MB more at 154 months. Adding 5y roughly doubles the page again. Options to weigh: render fewer 5y offsets (a step of 3 or 12 months), draw the window in the script (needs a proven geometry match to Python; `toFixed` and Python disagree on rounding at .125), compress or serve the windows lazily (needs a data route, so a new api.py change and a CSP check), or cap the history. The 1.6 MB and 1.0 MB byte-budget tests would need a new decision row.
- **A scroll bar needs a range control.** An `<input type=range>` is the simplest form: its value is a start offset, it works from the keyboard, and the page rules allow it (no inline handlers; the nonce script adds the listener). Keep Latest year or a similar reset, and keep the start month read-out (for example "2024-04 to 2025-03") because a fiscal year needs a readable start. Decide whether the list stays as a fallback.
- **State in the URL hash** (`#span=1y&from=YYYY-MM`) must keep working across the 15-minute reload, with the same hostile-hash reset rule. A 5y window needs a `from` for the `5y` key, so the hash grammar and its tests grow.
- **Layering:** the month and year markers (K174) and the index overlay must follow whichever window is shown, rebased to 100 at its start, as they do now.
- **Page rules stay:** one nonce script and style, no inline handlers, no `src=` or `style=`, no `//`, no external hosts, text via `textContent`. The script hashes change, so new pins are needed, and `src/gli/svg.py` stays untouched so `gli verify` keeps passing.
- A dragged scroll bar fires many events. The script should only swap which pre-rendered window is visible (toggle `hidden`), never rebuild the DOM per event.
- Browser behaviour (range control layout, touch drag, `hashchange` from a drag) is not testable here and is the owner's check.

## Open questions
- 5y window: all 95 offsets, a coarser step, or script-drawn?
- Keep the start-month list beside the scroll bar, or remove Earlier, Later and the list?
- Does the scroll bar write the hash on every change, or only when released?
- What page size is acceptable (the budget tests currently cap at 1.6 MB)?

## Scope Estimate

**Unknown**: run `/gsd-capture --seed --enrich SEED-261213-scrollbar` to estimate effort.
