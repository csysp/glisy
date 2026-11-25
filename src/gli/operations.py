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

from gli import methodology_io, opsanalysis, opsread, prints, readops, runner
from gli.cli import Context
from gli.config import ConfigError, Settings
from gli.errors import GliError
from gli.lock import Busy
from gli.models import (
    ComponentsRequest,
    ComponentsView,
    ExplainRequest,
    ExplainView,
    HistoryRequest,
    HistoryView,
    LatestRequest,
    LatestView,
    MethodologyRequest,
    MethodologyView,
    PillarDefinition,
    PillarTerm,
    RecomputeRequest,
    RecomputeView,
    RunReport,
    RunRequest,
    StatusRequest,
    StatusView,
)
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


def _status(ops: Ops, req: StatusRequest) -> StatusView:
    with ops.reader() as conn:
        params = readops._params_for(conn, ops.settings.methodology_path)
        return readops.status(conn, params, now=ops.ctx.now(), deadman_days=ops.settings.deadman_days)


def _methodology_in_force(conn: Any, path: Any) -> tuple[dict[str, Any], str, str]:
    """``(parameters, sha256, source)`` the way ``readops._params_for`` resolves them, keeping the hash."""
    row = conn.execute("SELECT methodology_hash FROM print ORDER BY print_id DESC LIMIT 1").fetchone()
    if row is None:
        row = conn.execute("SELECT sha256 FROM methodology ORDER BY stored_at DESC, rowid DESC LIMIT 1").fetchone()
    if row is not None:
        return prints.load_params(conn, row[0]), row[0], "store"
    params, sha, _body = methodology_io.load_methodology(path)
    return params, sha, "file"


def _numbers(values: Any) -> list[float]:
    return [float(v) for v in values]


def _methodology(ops: Ops, req: MethodologyRequest) -> MethodologyView:
    with ops.reader() as conn:
        params, sha, source = _methodology_in_force(conn, ops.settings.methodology_path)
    weights = params["weights"]
    variants = {
        name: _numbers(value)
        for name, value in weights.get("variants", {}).items()
        if isinstance(value, list)  # the section also holds a prose ``rule`` entry
    }
    pillars = [
        PillarDefinition(
            id=pid,
            terms=[PillarTerm(aggregate=t["aggregate"], weight=float(t["weight"])) for t in params["pillars"][pid]["terms"]],
        )
        for pid in params["pillars"]["order"]
    ]
    return MethodologyView(
        version=str(params["meta"]["version"]),
        sha256=sha,
        source=source,  # type: ignore[arg-type]
        weights_base=_numbers(weights["base"]),
        weight_variants=variants,
        band_edges=_numbers(params["bands"]["edges"]),
        band_names=[str(n) for n in params["bands"]["names"]],
        window_months=int(params["normalisation"]["window"]),
        clip=float(params["normalisation"]["clip"]),
        pillars=pillars,
        inputs=list(params["inputs"]),
        headline=str(params["headline"]["score"]),
        params=params if req.include_params else None,
    )


def _run(ops: Ops, req: RunRequest) -> RunReport:
    try:
        report = runner.run_once(ops.settings, ctx=ops.ctx, force=req.force, fetch=req.fetch)
    except Busy:
        raise GliError("busy") from None
    except ConfigError:
        raise GliError("fault") from None
    if ops.after_run is not None:
        try:
            ops.after_run(report)
        except Exception as exc:  # a notification problem never fails a run that finished
            logger.error("after_run hook failed (%s)", type(exc).__name__)
    return report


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
    Operation(
        name="history",
        request=HistoryRequest,
        response=HistoryView,
        handler=opsread.history,
        method="GET",
        path="/v1/history",
        description=(
            "One official point per reference month, oldest first (final over preliminary, live over "
            "backfill); asof keeps only prints whose asof_date is on or before it (point in time)."
        ),
    ),
    Operation(
        name="components",
        request=ComponentsRequest,
        response=ComponentsView,
        handler=opsread.components,
        method="GET",
        path="/v1/components",
        description=(
            "One print with its pillar sub-scores and z-space contributions, series digests, input "
            "ages, carry detail and base weights."
        ),
    ),
    Operation(
        name="explain",
        request=ExplainRequest,
        response=ExplainView,
        handler=opsanalysis.explain,
        method="GET",
        path="/v1/explain",
        description=(
            "Why a print moved: the change from the comparison print (default the previous month) split "
            "into a data effect and a revision effect, per pillar, in z and in contribution."
        ),
        heavy=True,
    ),
    Operation(
        name="recompute",
        request=RecomputeRequest,
        response=RecomputeView,
        handler=opsanalysis.recompute,
        method="POST",
        path="/v1/recompute",
        description=(
            "What-if weights, never stored: the three pillar weights are applied to a stored print's own "
            "snapshot through the one formula; with the base weights the stored print is reproduced."
        ),
        heavy=True,
    ),
    Operation(
        name="status",
        request=StatusRequest,
        response=StatusView,
        handler=_status,
        method="GET",
        path="/v1/freshness",
        description=(
            "Freshness of every consumed series, the last run, the live marker and the prints "
            "the planner would store now."
        ),
    ),
    Operation(
        name="methodology",
        request=MethodologyRequest,
        response=MethodologyView,
        handler=_methodology,
        method="GET",
        path="/v1/methodology",
        description=(
            "The methodology in force: version, SHA-256, weights and variants, band edges and "
            "names, pillar definitions; the full parameters on request."
        ),
    ),
    Operation(
        name="run",
        request=RunRequest,
        response=RunReport,
        handler=_run,
        method="POST",
        path="/v1/runs",
        description="Fetch the sources and store the prints now due (privileged: needs the bearer token).",
        privileged=True,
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
