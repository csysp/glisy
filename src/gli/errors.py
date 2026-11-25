"""One error taxonomy for REST, MCP and the CLI (D-06, T-5-04).

``GliError(code)`` carries a code and, for a bad request, the names of the offending fields. Its body
(``ErrorBody``) uses a fixed message per code: it never contains a request value, a path, SQL or the
text of an exception. "No print yet for this period" (``no_print_yet``) is a distinct code from a fault
(``fault``). The tables map a code to the REST status and to the CLI exit code.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Literal

from pydantic import BaseModel, Field

from gli import disclaimer

CODES = ("no_print_yet", "bad_request", "not_found", "unauthorized", "busy", "fault")

MESSAGES = {
    "no_print_yet": "no print yet for this period",
    "bad_request": "the request is not valid",
    "not_found": "no such resource",
    "unauthorized": "a valid bearer token is required",
    "busy": "another run holds the lock",
    "fault": "the service could not complete the request",
}

HTTP_STATUS = {
    "no_print_yet": 404,
    "bad_request": 400,
    "not_found": 404,
    "unauthorized": 401,
    "busy": 409,
    "fault": 500,
}

# CLI exit codes: no_print_yet is 3 (K150), a bad request is a usage error (64), busy is 4 like ``gli run``.
EXIT_CODE = {
    "no_print_yet": 3,
    "bad_request": 64,
    "not_found": 64,
    "unauthorized": 1,
    "busy": 4,
    "fault": 1,
}


class ErrorBody(BaseModel):
    """The error JSON every surface returns."""

    code: Literal["no_print_yet", "bad_request", "not_found", "unauthorized", "busy", "fault"]
    message: str
    fields: list[str] = Field(default_factory=list)
    disclaimer: str = disclaimer.STANDING_LINE


class GliError(Exception):
    """A failure with a code from ``CODES``; ``fields`` names request fields, never their values."""

    def __init__(self, code: str, *, fields: Iterable[str] = ()) -> None:
        if code not in CODES:
            raise ValueError("unknown error code")
        super().__init__(code)
        self.code = code
        self.fields = tuple(dict.fromkeys(str(f) for f in fields if str(f)))

    def body(self) -> ErrorBody:
        return ErrorBody(code=self.code, message=MESSAGES[self.code], fields=list(self.fields))  # type: ignore[arg-type]


__all__ = ["CODES", "EXIT_CODE", "HTTP_STATUS", "MESSAGES", "ErrorBody", "GliError"]
