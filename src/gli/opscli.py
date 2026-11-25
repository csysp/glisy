"""CLI verbs generated from the operations registry (plan 05-13, D-06, RA-1).

``history``, ``components``, ``explain``, ``recompute`` and ``methodology`` are projected from
``gli.operations.OPERATIONS`` like the REST routes and the MCP tools: one flag per request-model field
(named from the alias or the field name), one validation path (``Ops.call`` validates the payload with the
operation's request model), one error taxonomy. ``--json`` prints the same JSON the other surfaces return,
success or error. Failures print fixed messages only; no exception text, value or path reaches the output
(T-5-44). Only the standard library, pydantic and gli modules are imported here: no fastapi, uvicorn or mcp.
"""

from __future__ import annotations

import argparse
import typing
from collections.abc import Callable
from pathlib import Path
from typing import Any

from gli import operations, readops
from gli.cli import EXIT_FAULT, EXIT_OK
from gli.config import ConfigError, load_settings
from gli.errors import EXIT_CODE, MESSAGES, GliError

_DEST_PREFIX = "req_"


def _flag(field_name: str, alias: str | None) -> str:
    return "--" + (alias or field_name).replace("_", "-")


def _is_bool(annotation: Any) -> bool:
    return annotation is bool


def _is_list(annotation: Any) -> bool:
    return typing.get_origin(annotation) is list


def _fields(name: str) -> dict[str, Any]:
    return dict(operations.by_name(name).request.model_fields)


def _add_arguments(name: str, parser: argparse.ArgumentParser) -> None:
    """One flag per request-model field; only the flags a caller gave reach the payload."""
    for field_name, field in _fields(name).items():
        help_text = field.description or ""
        dest = _DEST_PREFIX + field_name
        flag = _flag(field_name, field.alias)
        if _is_bool(field.annotation):
            parser.add_argument(flag, dest=dest, action="store_true", default=argparse.SUPPRESS, help=help_text)
        elif _is_list(field.annotation):
            parser.add_argument(
                flag, dest=dest, default=argparse.SUPPRESS, metavar="A,B,C", help=f"{help_text} (comma-separated)"
            )
        else:
            parser.add_argument(flag, dest=dest, default=argparse.SUPPRESS, help=help_text)


def _payload(name: str, args: argparse.Namespace) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    for field_name, field in _fields(name).items():
        dest = _DEST_PREFIX + field_name
        if not hasattr(args, dest):
            continue
        value = getattr(args, dest)
        if _is_list(field.annotation) and isinstance(value, str):
            value = value.split(",")  # the request model coerces the items and names a bad one by field
        payload[field.alias or field_name] = value
    return payload


# -- text forms ---------------------------------------------------------------------------------


def _history_text(view: Any) -> list[str]:
    lines = [f"history ({view.kind}): {view.count} point(s)" + (", truncated" if view.truncated else "")]
    for p in view.points:
        lines.append(f"  {p.ref_period} {p.kind} r{p.revision}: {p.display} {p.band} ({p.origin}, asof {p.asof_date})")
    if view.message:
        lines.append(view.message)
    return lines


def _components_text(view: Any) -> list[str]:
    lines = readops._print_lines(view.print)
    for pillar in view.print.pillars:
        sub = "n/a" if pillar.sub is None else f"{pillar.sub:.1f}"
        z = "n/a" if pillar.z is None else f"{pillar.z:+.3f}"
        lines.append(f"  pillar {pillar.id} ({pillar.name}): sub-score {sub}, z {z}")
    lines.append(f"  base weights: {', '.join(f'{w:g}' for w in view.weights_base)}")
    lines.append(f"  series digests: {len(view.series)}")
    return lines


def _effect_line(label: str, effect: Any) -> str:
    if effect is None:
        return f"  {label}: not separable"
    return f"  {label}: score {effect.score_change:+.2f}, Z {effect.Z_change:+.3f}"


def _explain_text(view: Any) -> list[str]:
    lines = [
        f"explain {view.kind} {view.period} against {view.vs_kind} {view.vs_period}",
        f"  score {view.vs_score:.2f} -> {view.score:.2f} ({view.score_change:+.2f})",
        _effect_line("data effect", view.data_effect),
        _effect_line("revision effect", view.revision_effect),
    ]
    if view.decomposition_note:
        lines.append(f"  note: {view.decomposition_note}")
    if view.methodology_changed:
        lines.append("  the methodology differs between the two prints")
    return lines


def _recompute_text(view: Any) -> list[str]:
    return [
        f"recompute {view.kind} {view.period} (print {view.print_id}, {view.origin}); never stored",
        f"  weights {', '.join(f'{w:g}' for w in view.weights)} (base {', '.join(f'{w:g}' for w in view.base_weights)})",
        f"  stored: {view.stored.display} {view.stored.band}",
        f"  recomputed: {view.recomputed.display} {view.recomputed.band}",
        f"  {view.note}",
    ]


def _methodology_text(view: Any) -> list[str]:
    lines = [
        f"methodology {view.version} sha256 {view.sha256[:12]} (from the {view.source})",
        f"  base weights: {', '.join(f'{w:g}' for w in view.weights_base)}",
        f"  bands: {', '.join(f'{n} to {e:g}' for n, e in zip(view.band_names, view.band_edges, strict=False))}, {view.band_names[-1]}",
        f"  normalisation: {view.window_months} months, clip {view.clip:g}",
        f"  headline: {view.headline}",
    ]
    lines.extend(f"  pillar {p.id}: {', '.join(t.aggregate for t in p.terms)}" for p in view.pillars)
    if view.params is not None:
        lines.append("  full parameters: use --json")
    return lines


_TEXT: dict[str, Callable[[Any], list[str]]] = {
    "history": _history_text,
    "components": _components_text,
    "explain": _explain_text,
    "recompute": _recompute_text,
    "methodology": _methodology_text,
}


def _text(name: str, view: Any) -> str:
    lines = _TEXT[name](view)
    lines.append(view.disclaimer)
    return "\n".join(lines) + "\n"


# -- the verbs ----------------------------------------------------------------------------------


def _main(name: str, args: argparse.Namespace, ctx: Any) -> int:
    try:
        settings = load_settings(ctx.env, db=args.db, methodology=args.methodology)
    except ConfigError as exc:  # the text names variables, never values
        ctx.stderr.write(f"gli: {exc}\n")
        return EXIT_FAULT
    if not Path(settings.db_path).is_file():
        ctx.stderr.write(f"gli: no store at {args.db}\n")
        return EXIT_FAULT
    ops = operations.Ops(settings, ctx)
    try:
        view = ops.call(name, _payload(name, args))
    except GliError as err:
        if args.json:
            ctx.stdout.write(err.body().model_dump_json(indent=2) + "\n")
        else:
            named = f" ({', '.join(err.fields)})" if err.fields else ""
            ctx.stderr.write(f"gli: {MESSAGES[err.code]}{named}\n")
        return EXIT_CODE[err.code]
    ctx.stdout.write((view.model_dump_json(indent=2) + "\n") if args.json else _text(name, view))
    return EXIT_OK


def _verb(name: str) -> tuple[Callable[[argparse.ArgumentParser], None], Callable[[argparse.Namespace, Any], int]]:
    """``(<name>_arguments, <name>_main)`` for the registry operation ``name``."""
    operations.by_name(name)  # an unknown operation fails at import, not at run time

    def arguments(parser: argparse.ArgumentParser) -> None:
        _add_arguments(name, parser)

    def main(args: argparse.Namespace, ctx: Any) -> int:
        return _main(name, args, ctx)

    arguments.__name__ = f"{name}_arguments"
    main.__name__ = f"{name}_main"
    return arguments, main


history_arguments, history_main = _verb("history")
components_arguments, components_main = _verb("components")
explain_arguments, explain_main = _verb("explain")
recompute_arguments, recompute_main = _verb("recompute")
methodology_arguments, methodology_main = _verb("methodology")

__all__ = [
    "components_arguments",
    "components_main",
    "explain_arguments",
    "explain_main",
    "history_arguments",
    "history_main",
    "methodology_arguments",
    "methodology_main",
    "recompute_arguments",
    "recompute_main",
]
