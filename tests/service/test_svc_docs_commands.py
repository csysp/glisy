"""The draft docs contain only commands that exist (plan 05-15, RO-1, RA-1, T-5-50, T-5-51).

``docs/README.md`` is a draft (finalised in Phase 6 under RQ-2). This module reads it and checks, against the
code and not against a copy of the code:

* every ``gli`` command in a fenced block parses with the real parser: the dispatcher's own parser from
  ``cli._build_parser`` plus the verb module's ``<prefix>_arguments``, so a verb or a flag that does not
  exist is a usage error here exactly as it is on the command line;
* the operations table equals the registry (names, methods, paths, tool names, verbs);
* every ``GLI_`` variable the README names is read somewhere in the code, and every variable ``config.py``
  names is in the README;
* the standing line is quoted exactly as the code carries it, neither forbidden dollar-index name appears
  (built from halves, D8), and there is no secret-shaped token and no URL outside loopback and angle-bracket
  placeholders.

The checks are functions of the text (``documented_commands``, ``parse_problems``, ``text_problems``), so the
tests also feed them planted bad text and require them to report it.
"""

from __future__ import annotations

import importlib
import io
import re
import shlex
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from gli import cli, disclaimer
from gli.operations import OPERATIONS, tool_name

TOOL_PREFIX = "gli_"
README = "README.md"
DOCS = (README,)  # RUNBOOK.md and SKILL.md join in task 2

FENCE = re.compile(r"^```[^\n]*\n(.*?)^```", re.S | re.M)
CRON_FIELDS = re.compile(r"^\s*(?:[0-9*/,\-]+\s+){5}")
ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
SEPARATORS = {"&&", "||", ";", "|"}
UV_RUN_OPTIONS_WITH_VALUE = {"--group", "--with", "--python", "-p", "--project", "--directory"}
GLI_VARIABLE = re.compile(r"GLI_[A-Z0-9]+(?:_[A-Z0-9]+)*")
SECRET_SHAPE = re.compile(r"(?<![A-Za-z0-9])[a-z0-9]{32}(?![A-Za-z0-9])")
URL = re.compile(r"https?://\S+")
LOOPBACK = {"127.0.0.1", "localhost", "[::1]"}
FORBIDDEN = ("DX" + "Y", "US" + "DX")
FORBIDDEN_PHRASE = "no " + "relationship"
MARKDOWN_LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


# -- the checks, as functions of text ---------------------------------------------------------------


def _logical_lines(block: str) -> list[str]:
    """The lines of a fenced block with backslash continuations joined; comment lines dropped."""
    lines: list[str] = []
    pending = ""
    for raw in block.splitlines():
        line = raw.rstrip()
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        line = (pending + line).strip()
        pending = ""
        if line and not line.startswith("#"):
            lines.append(line)
    if pending.strip():
        lines.append(pending.strip())
    return lines


def _segments(tokens: list[str]) -> list[list[str]]:
    out: list[list[str]] = [[]]
    for token in tokens:
        if token in SEPARATORS:
            out.append([])
        else:
            out[-1].append(token)
    return [seg for seg in out if seg]


def _gli_argv(segment: list[str]) -> list[str] | None:
    """``["gli", ...]`` when the segment runs gli (directly, after env assignments, or through ``uv run``)."""
    while segment and ENV_ASSIGNMENT.match(segment[0]):
        segment = segment[1:]
    if segment[:2] == ["uv", "run"]:
        segment = segment[2:]
        while segment and segment[0].startswith("-"):
            segment = segment[2:] if segment[0] in UV_RUN_OPTIONS_WITH_VALUE else segment[1:]
    return segment if segment and segment[0] == "gli" else None


def documented_commands(text: str) -> list[list[str]]:
    """Every gli command in the fenced code blocks of ``text``, as an argv list starting with ``gli``.

    Recognised: a line starting with ``gli``, one starting with ``uv run gli`` (``uv run`` and its options
    dropped), environment assignments before either, crontab lines (the five time fields dropped) and
    commands joined with ``&&``, ``;`` or ``|``. Line continuations are joined and ``#`` comments dropped.
    """
    commands: list[list[str]] = []
    for block in FENCE.findall(text):
        for line in _logical_lines(block):
            line = line[2:] if line.startswith("$ ") else line
            line = CRON_FIELDS.sub("", line, count=1)
            tokens = shlex.split(line, comments=True)
            for segment in _segments(tokens):
                argv = _gli_argv(segment)
                if argv is not None:
                    commands.append(argv)
    return commands


def parse_problems(argv: list[str]) -> list[str]:
    """Problems with one documented command, from the real parser; ``[]`` when it parses.

    Mirrors ``cli.main``: the verb is the first word that is a verb, its module is imported, the module adds
    its own arguments to that verb's sub-parser, then the whole line is parsed. A usage error is reported
    without anything reaching the terminal.
    """
    shown = " ".join(argv)
    args = argv[1:]
    parser, verb_parsers = cli._build_parser({})
    verb = next((a for a in args if a in cli.VERBS), None)
    if verb is None:
        return [] if args == ["--version"] else [f"{shown}: no such verb"]
    module_name, prefix = cli.VERBS[verb]
    add = getattr(importlib.import_module(module_name), f"{prefix}_arguments", None)
    if add is not None:
        add(verb_parsers[verb])
    err = io.StringIO()
    try:
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            parser.parse_args(args)
    except SystemExit as exc:
        if exc.code == 0:
            return []
        reason = [line for line in err.getvalue().splitlines() if "error:" in line]
        return [f"{shown}: {reason[-1].strip() if reason else 'usage error'}"]
    return []


def operations_table(text: str) -> list[tuple[str, str, str, str, str]]:
    """The rows ``(operation, method, path, tool, verb)`` of the operations table in ``text``."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and cells[1].split(" ")[0] in ("GET", "POST") and cells[2].startswith(TOOL_PREFIX):
            method, _, path = cells[1].partition(" ")
            rows.append((cells[0], method, path, cells[2], cells[3].removeprefix("gli ")))
    return rows


def registry_table() -> list[tuple[str, str, str, str, str]]:
    return [(op.name, op.method, op.path, tool_name(op), op.name) for op in OPERATIONS]


def _code_variables(root: Path) -> set[str]:
    """Every ``GLI_`` name that appears in the code, the scripts, the compose file or the Dockerfile."""
    names: set[str] = set()
    for path in [*(root / "src" / "gli").rglob("*.py"), *(root / "scripts").glob("*"), root / "compose.yaml", root / "Dockerfile"]:
        if path.is_file():
            names.update(GLI_VARIABLE.findall(path.read_text(encoding="utf-8", errors="replace")))
    return names


def _bad_urls(text: str) -> list[str]:
    bad = []
    for url in URL.findall(text):
        host = url.split("://", 1)[1].split("/", 1)[0]
        name = host.split("]", 1)[0] + "]" if host.startswith("[") else host.split(":", 1)[0]
        if not (name.startswith("<") or name in LOOPBACK):
            bad.append(url)
    return bad


def text_problems(text: str) -> list[str]:
    """Problems that hold for every draft: names, secrets, URLs."""
    problems = []
    lowered = re.sub(r"https?://\S+", "", text).lower()
    for word in FORBIDDEN:
        if word.lower() in lowered:
            problems.append("a forbidden dollar-index name appears")
    if FORBIDDEN_PHRASE in text.lower():
        problems.append(f"the phrase {FORBIDDEN_PHRASE!r} appears")
    if SECRET_SHAPE.search(text):
        problems.append("a 32-character token-shaped string appears")
    if "ts.net" in text:
        problems.append("a real tailnet name appears")
    problems.extend(f"a URL outside loopback and placeholders: {url}" for url in _bad_urls(text))
    return problems


# -- fixtures -----------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def docs_dir(repo_root) -> Path:
    return Path(repo_root) / "docs"


def _text(docs_dir: Path, name: str) -> str:
    return (docs_dir / name).read_text(encoding="utf-8")


# -- tests: the README ----------------------------------------------------------------------------------


@pytest.mark.parametrize("name", DOCS)
def test_every_documented_command_parses(docs_dir, name):
    commands = documented_commands(_text(docs_dir, name))
    assert commands, f"{name} documents no gli command"
    problems = [p for argv in commands for p in parse_problems(argv)]
    assert not problems, problems


def test_readme_documents_the_quick_start_commands(docs_dir):
    commands = documented_commands(_text(docs_dir, README))
    verbs = {argv[1] for argv in commands}
    assert {"backfill", "run", "latest", "status", "verify", "serve", "mcp"} <= verbs
    assert ["gli", "latest", "--json"] in commands
    assert any(argv[:2] == ["gli", "backfill"] and "--recorded-history" in argv for argv in commands)


def test_readme_names_every_verb(docs_dir):
    text = _text(docs_dir, README)
    missing = [verb for verb in cli.VERBS if f"gli {verb}" not in text]
    assert not missing, missing


def test_readme_operations_table_equals_the_registry(docs_dir):
    assert operations_table(_text(docs_dir, README)) == registry_table()


def test_readme_variables_match_the_code(docs_dir, repo_root):
    text = _text(docs_dir, README)
    documented = set(GLI_VARIABLE.findall(text))
    in_code = _code_variables(Path(repo_root))
    in_config = set(GLI_VARIABLE.findall((Path(repo_root) / "src" / "gli" / "config.py").read_text(encoding="utf-8")))
    assert not documented - in_code, sorted(documented - in_code)
    assert not in_config - documented, sorted(in_config - documented)


def test_readme_quotes_the_standing_line_in_force(docs_dir):
    assert disclaimer.IN_FORCE == "standing"
    assert disclaimer.STANDING_LINE in _text(docs_dir, README)


@pytest.mark.parametrize("name", DOCS)
def test_drafts_carry_no_forbidden_name_secret_or_real_url(docs_dir, name):
    assert text_problems(_text(docs_dir, name)) == []


@pytest.mark.parametrize("name", DOCS)
def test_drafts_say_they_are_drafts_and_links_resolve(docs_dir, name):
    text = _text(docs_dir, name)
    assert "Draft (GSD Phase 5). Finalised in Phase 6 (RQ-2)." in text
    for target in MARKDOWN_LINK.findall(text):
        if "://" not in target:
            assert (docs_dir / target).is_file(), target


# -- tests: the checks can fail ---------------------------------------------------------------------------


def test_a_planted_unknown_verb_is_reported():
    commands = documented_commands("```sh\nuv run gli frobnicate --json\n```\n")
    assert commands == [["gli", "frobnicate", "--json"]]
    assert parse_problems(commands[0])


def test_a_planted_unknown_flag_is_reported():
    commands = documented_commands("```sh\ngli history --bogus\n```\n")
    problems = parse_problems(commands[0])
    assert problems and "--bogus" in problems[0]


def test_a_planted_bad_choice_is_reported_and_a_good_line_is_not():
    assert parse_problems(["gli", "backfill", "--policy", "nonsense"])
    assert parse_problems(["gli", "backfill", "--policy", "latest", "--recorded-history", "."]) == []
    assert parse_problems(["gli", "latest", "--json"]) == []


def test_command_extraction_handles_uv_cron_continuations_and_chains():
    text = (
        "```sh\n"
        "uv run --group research gli latest --json\n"
        "30 8 * * 1 cd <install-dir> && GLI_DB=<store> gli run --json\n"
        "gli verify \\\n  --replay --json  # check\n"
        "echo gli not-a-command\n"
        "```\n"
        "gli ignored --outside-a-fence\n"
    )
    assert documented_commands(text) == [
        ["gli", "latest", "--json"],
        ["gli", "run", "--json"],
        ["gli", "verify", "--replay", "--json"],
    ]


def test_a_planted_operations_table_drift_is_reported():
    good = "".join(f"| `{n}` | {m} {p} | `{t}` | `gli {v}` |\n" for n, m, p, t, v in registry_table())
    assert operations_table(good) == registry_table()
    assert operations_table(good.replace("/v1/freshness", "/v1/status")) != registry_table()


def test_planted_text_problems_are_reported():
    assert text_problems("The " + FORBIDDEN[0] + " fell.")
    assert text_problems("there is " + FORBIDDEN_PHRASE + " here")
    assert text_problems("key " + "a1" * 16)
    assert text_problems("see https://example.invalid/x")
    assert text_problems("host my-box.tail1234.ts.net")
    assert text_problems("fine: http://127.0.0.1:8080/mcp and https://<your-tailnet-name>/mcp") == []
