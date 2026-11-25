"""Request and response models of the operations (D-06, RA-2).

These pydantic models are the single source of the REST OpenAPI document, the MCP tool schemas and
the CLI JSON: each adapter is generated from them and contains no logic of its own. Responses carry
the standing line (D12); requests refuse unknown fields.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from gli.readops import LatestView, StatusView
from gli.runner import RunReport

PERIOD_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
KIND = Literal["nowcast", "flash", "preliminary", "final"]


class Request(BaseModel):
    """Base of every request: unknown fields are refused, a field may be given by name or alias."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class LatestRequest(Request):
    kind: KIND | None = Field(default=None, description="show only this kind of print")


__all__ = [
    "KIND",
    "PERIOD_PATTERN",
    "LatestRequest",
    "LatestView",
    "Request",
    "RunReport",
    "StatusView",
]
