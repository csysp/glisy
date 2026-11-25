"""The operations layer: one registry, projected onto REST, MCP and the CLI (D-06, D10, RA-1).

``OPERATIONS`` lists the operations of the report's interface table in table order. Each entry names
its request and response models, its handler and its REST method and path; the REST routes, the MCP
tools and the CLI verbs are loops over that registry and hold no logic of their own. ``Ops`` is the
executor every adapter calls: it validates a payload with the operation's request model, opens a
read-only connection for a handler, and turns every failure into a ``GliError`` with a fixed message
(nothing from an exception, a path or SQL ever reaches a caller). Handlers are synchronous functions:
FastAPI and the MCP SDK run them in worker threads, so they never run on the event loop.
"""

from __future__ import annotations

import contextlib
import logging
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from gli import readops
from gli.cli import Context
from gli.config import Settings
from gli.errors import GliError
from gli.models import LatestRequest, LatestView
from gli.store import open_reader

logger = logging.getLogger("gli.operations")

TOOL_PREFIX = "gli_"
HEAVY_SLOTS = 2
HEAVY_WAIT_S = 30.0


@dataclass(frozen=True)
class Operation:
    """One operation: its models, its handler ``handler(ops, request) -> response`` and its REST route."""

    name: str
    request: type[BaseModel]
    response: type[BaseModel]
    handler: Callable[[Ops, Any], BaseModel]
    method: str
    path: str
    description: str
    privileged: bool = False
    heavy: bool = False


def validation_fields(exc: ValidationError) -> list[str]:
    """The dotted names of the offending fields; never the input values or the messages."""
    return list(dict.fromkeys(".".join(str(part) for part in err["loc"]) for err in exc.errors() if err["loc"]))


class Ops:
    """Executes operations for the adapters: validation, read-only connections, error mapping."""

    def __init__(
        self,
        settings: Settings,
        ctx: Context,
        *,
        after_run: Callable[[BaseModel], None] | None = None,
        operations: Sequence[Operation] | None = None,
    ) -> None:
        self.settings = settings
        self.ctx = ctx
        self.after_run = after_run
        self.operations: tuple[Operation, ...] = tuple(OPERATIONS if operations is None else operations)
        self._heavy = threading.BoundedSemaphore(HEAVY_SLOTS)

    @contextlib.contextmanager
    def reader(self) -> Iterator[Any]:
        """A read-only connection (``query_only``) closed on exit; a missing store is a fault."""
        try:
            conn = open_reader(self.settings.db_path)
        except FileNotFoundError:
            raise GliError("fault") from None
        try:
            yield conn
        finally:
            conn.close()

    def operation(self, name: str) -> Operation:
        for op in self.operations:
            if op.name == name:
                return op
        raise GliError("not_found")

    def call(self, name: str, payload: Mapping[str, Any] | None = None) -> BaseModel:
        """Validate ``payload`` against the request model of ``name`` and run the operation."""
        op = self.operation(name)
        try:
            request = op.request.model_validate(dict(payload or {}))
        except ValidationError as exc:
            raise GliError("bad_request", fields=validation_fields(exc)) from None
        return self.run_op(op, request)

    def run_op(self, op: Operation, request: BaseModel) -> BaseModel:
        """Run the handler; a ``GliError`` passes through, anything else is logged by type and becomes ``fault``."""
        try:
            if op.heavy:
                with self._heavy_slot():
                    return op.handler(self, request)
            return op.handler(self, request)
        except GliError:
            raise
        except Exception as exc:
            logger.error("operation %s failed (%s)", op.name, type(exc).__name__)
            raise GliError("fault") from None

    @contextlib.contextmanager
    def _heavy_slot(self) -> Iterator[None]:
        if not self._heavy.acquire(timeout=HEAVY_WAIT_S):
            raise GliError("busy")
        try:
            yield
        finally:
            self._heavy.release()


# ---------------------------------------------------------------------------
# handlers
# ---------------------------------------------------------------------------


def _latest(ops: Ops, req: LatestRequest) -> LatestView:
    with ops.reader() as conn:
        return readops.latest(conn, kind=req.kind)


# ---------------------------------------------------------------------------
# the registry, in the order of the report's interface table
# ---------------------------------------------------------------------------

OPERATIONS: tuple[Operation, ...] = (
    Operation(
        name="latest",
        request=LatestRequest,
        response=LatestView,
        handler=_latest,
        method="GET",
        path="/v1/latest",
        description=(
            "The newest print of each kind (nowcast, flash, preliminary, final), or of one kind, "
            "with the regime derived from the stored official prints."
        ),
    ),
)


def by_name(name: str) -> Operation:
    for op in OPERATIONS:
        if op.name == name:
            return op
    raise KeyError(name)


def tool_name(op: Operation) -> str:
    return TOOL_PREFIX + op.name


__all__ = [
    "OPERATIONS",
    "TOOL_PREFIX",
    "Operation",
    "Ops",
    "by_name",
    "tool_name",
    "validation_fields",
]
