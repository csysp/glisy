"""Request and response models of the operations (D-06, RA-2).

These pydantic models are the single source of the REST OpenAPI document, the MCP tool schemas and
the CLI JSON: each adapter is generated from them and contains no logic of its own. Responses carry
the standing line (D12); requests refuse unknown fields.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from gli import disclaimer
from gli.readops import LatestView, StatusView
from gli.runner import RunReport

PERIOD_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
KIND = Literal["nowcast", "flash", "preliminary", "final"]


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
    "KIND",
    "PERIOD_PATTERN",
    "LatestRequest",
    "LatestView",
    "MethodologyRequest",
    "MethodologyView",
    "PillarDefinition",
    "PillarTerm",
    "Request",
    "RunReport",
    "RunRequest",
    "StatusRequest",
    "StatusView",
]
