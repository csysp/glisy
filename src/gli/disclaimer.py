"""The standing line and the origin and vintage-basis texts every print carries (D12, RD-4, T-4-44).

``STANDING_LINE`` is the sentence the service carries on every response until the owner approves
other wording at gate G3. Its source of truth is ``research/phase2/disclaimer.toml`` (``standing``,
with ``in_force = "standing"``); the package cannot read a repository path at run time, so the
text is copied here and ``tests/service/test_svc_prints.py`` pins both constants to that file.
Changing the wording is one edit of that file at G3 and one edit here, caught by the pin.

The origin text and the vintage-basis text say how a print was made, so a back-test value is never
read as a live official print: ``origin`` is ``live`` (computed by the service from data it
fetched) or ``backfill`` (computed afterwards from stored history), and ``vintage_policy`` says
which stored vintages the numbers came from.
"""

from __future__ import annotations

STANDING_LINE = "The index has not been shown to forecast returns."
IN_FORCE = "standing"

BACKFILL_NOTE = (
    "Back-test value computed from backfilled history; not a live official print. "
    "US series use ALFRED vintages where the policy says so; other sources start vintages "
    "at the service's first fetch."
)

ORIGIN_TEXT = {
    "live": "Live print: computed by the service from data it fetched, using the stored vintages named in its link.",
    "backfill": BACKFILL_NOTE,
}

_POLICY_TEXT = {
    "strict": (
        "only rows the service had seen by the print's cutoff are used, each as first recorded, "
        "so the value is what the service could have published then"
    ),
    "latest": (
        "this is a back-test: every series is read at its current stored vintage, so later "
        "revisions are included and the value is not what was knowable at the time"
    ),
    "us_pit": (
        "this is a back-test: the US series from FRED (Federal Reserve total assets, Treasury "
        "General Account, M2 and the H.10 exchange rates) use ALFRED point-in-time vintages, and "
        "other sources start vintages at {first_fetch}"
    ),
}


def vintage_basis_text(policy: str, *, first_fetch: str | None = None) -> str:
    """One sentence naming the vintage policy and what it means for the value.

    ``first_fetch`` (a date text) states when the service's own vintages began for sources with no
    point-in-time archive; without it the text says "the service's first fetch".
    """
    if policy not in _POLICY_TEXT:
        raise ValueError(f"unknown vintage policy {policy!r}")
    when = f"the service's first fetch ({first_fetch})" if first_fetch else "the service's first fetch"
    return f"Vintage basis {policy}: " + _POLICY_TEXT[policy].format(first_fetch=when) + "."


__all__ = ["BACKFILL_NOTE", "IN_FORCE", "ORIGIN_TEXT", "STANDING_LINE", "vintage_basis_text"]
