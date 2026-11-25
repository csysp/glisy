"""Request and response models of the operations (D-06, RA-2).

These pydantic models are the single source of the REST OpenAPI document, the MCP tool schemas and
the CLI JSON: each adapter is generated from them and contains no logic of its own. Responses carry
the standing line (D12); requests refuse unknown fields.
"""

from __future__ import annotations

import datetime
import math
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from gli import disclaimer
from gli.readops import LatestView, PillarView, PrintView, StatusView
from gli.runner import RunReport

PERIOD_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
KIND = Literal["nowcast", "flash", "preliminary", "final"]
HISTORY_KIND = Literal["official", "nowcast", "flash", "preliminary", "final"]
HISTORY_LIMIT = 1000
HISTORY_RULE = (
    "One point per reference month, oldest first. Official means a preliminary or final print: the "
    "final over the preliminary, then a live print over a backfill print, then the highest revision. "
    "With asof, only prints whose asof_date is on or before asof are kept, so the answer is what had "
    "been published by that date. A backfill print is a back-test, not a live official print."
)
RECOMPUTE_NOTE = "what-if on the stored snapshot; never stored"


class Request(BaseModel):
    """Base of every request: unknown fields are refused, a field may be given by name or alias."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class LatestRequest(Request):
    kind: KIND | None = Field(default=None, description="show only this kind of print")


class StatusRequest(Request):
    """``status`` takes no arguments."""


class MethodologyRequest(Request):
    include_params: bool = Field(default=False, description="add the full parameter mapping")


class RunRequest(Request):
    force: bool = Field(default=False, description="fetch even when a source was fetched recently")
    fetch: bool = Field(default=True, description="false computes from stored data only")


class HistoryRequest(Request):
    from_: str | None = Field(
        default=None, alias="from", pattern=PERIOD_PATTERN, description="first reference month, YYYY-MM"
    )
    to: str | None = Field(default=None, pattern=PERIOD_PATTERN, description="last reference month, YYYY-MM")
    asof: datetime.date | None = Field(
        default=None, description="keep only prints whose asof_date is on or before this date, YYYY-MM-DD"
    )
    kind: HISTORY_KIND = Field(
        default="official", description="official (preliminary or final), or one kind of print"
    )
    limit: int = Field(default=HISTORY_LIMIT, ge=1, le=HISTORY_LIMIT, description="newest months to return")


class HistoryPoint(BaseModel):
    print_id: int
    kind: str
    ref_period: str
    revision: int
    origin: str
    asof_date: str
    score: float
    display: str
    band: str
    degraded: bool
    inputs_hash: str
    methodology_hash: str
    backtest: bool


class HistoryView(BaseModel):
    from_period: str | None = None
    to_period: str | None = None
    asof: str | None = None
    kind: str
    rule: str = HISTORY_RULE
    count: int
    truncated: bool = False
    points: list[HistoryPoint] = Field(default_factory=list)
    message: str | None = None
    disclaimer: str = disclaimer.STANDING_LINE


class ComponentsRequest(Request):
    period: str | None = Field(
        default=None, pattern=PERIOD_PATTERN, description="reference month, YYYY-MM; default the newest official print"
    )
    kind: KIND | None = Field(default=None, description="show this kind of print")


class SeriesDigestView(BaseModel):
    series_id: str
    n_rows: int
    first_obs: str | None = None
    last_obs: str | None = None
    max_known_at: str | None = None
    series_digest: str
    source_keys: list[str] = Field(default_factory=list)


class ComponentsView(BaseModel):
    print: PrintView
    weights_base: list[float] = Field(default_factory=list)
    yardstick_month: str | None = None
    ages: dict[str, int | None] = Field(default_factory=dict)
    carry_detail: dict[str, Any] = Field(default_factory=dict)
    fresh_units: Any = None
    series: list[SeriesDigestView] = Field(default_factory=list)
    disclaimer: str = disclaimer.STANDING_LINE


class RecomputeRequest(Request):
    period: str | None = Field(
        default=None,
        pattern=PERIOD_PATTERN,
        description="reference month, YYYY-MM; default the newest official print",
    )
    kind: KIND | None = Field(default=None, description="use this kind of print")
    weights: list[float] = Field(
        min_length=3,
        max_length=3,
        description="the three pillar weights, non-negative and not all zero; normalised to sum 1",
    )

    @field_validator("weights")
    @classmethod
    def _weights_usable(cls, value: list[float]) -> list[float]:
        if any(not math.isfinite(w) or w < 0 for w in value) or sum(value) <= 0:
            raise ValueError("weights")  # the message never reaches a caller: only the field name does
        return value


class RecomputeOutcome(BaseModel):
    score: float
    display: str | None = None
    band: str | None = None
    Z: float | None = None


class RecomputeView(BaseModel):
    print_id: int
    period: str
    kind: str
    origin: str
    weights: list[float]
    base_weights: list[float]
    stored: RecomputeOutcome
    recomputed: RecomputeOutcome
    stored_in_store: Literal[False] = False
    note: str = RECOMPUTE_NOTE
    disclaimer: str = disclaimer.STANDING_LINE


class PillarTerm(BaseModel):
    aggregate: str
    weight: float


class PillarDefinition(BaseModel):
    id: str
    terms: list[PillarTerm] = Field(default_factory=list)


class MethodologyView(BaseModel):
    """The methodology in force: its version, hash and the parts a caller needs to read a print.

    Every value is read from the methodology parameters (sections meta, weights, bands, normalisation,
    pillars, inputs and headline); none is typed here.
    """

    version: str
    sha256: str
    source: Literal["store", "file"]
    weights_base: list[float]
    weight_variants: dict[str, list[float]]
    band_edges: list[float]
    band_names: list[str]
    window_months: int
    clip: float
    pillars: list[PillarDefinition]
    inputs: list[str]
    headline: str
    params: dict[str, Any] | None = None
    disclaimer: str = disclaimer.STANDING_LINE


__all__ = [
    "HISTORY_KIND",
    "HISTORY_LIMIT",
    "HISTORY_RULE",
    "KIND",
    "PERIOD_PATTERN",
    "RECOMPUTE_NOTE",
    "ComponentsRequest",
    "ComponentsView",
    "HistoryPoint",
    "HistoryRequest",
    "HistoryView",
    "LatestRequest",
    "LatestView",
    "MethodologyRequest",
    "MethodologyView",
    "PillarDefinition",
    "PillarTerm",
    "PillarView",
    "PrintView",
    "RecomputeOutcome",
    "RecomputeRequest",
    "RecomputeView",
    "Request",
    "RunReport",
    "RunRequest",
    "SeriesDigestView",
    "StatusRequest",
    "StatusView",
]
