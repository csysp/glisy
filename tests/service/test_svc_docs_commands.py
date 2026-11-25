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
RUNBOOK = "RUNBOOK.md"
SKILL = "SKILL.md"
DOCS = (README, RUNBOOK, SKILL)
SKILL_MAX_CHARS = 2000  # OpenClaw's cap on server-instruction text; the skill file is kept under it as well
G4_HEADING = "G4 (not run yet)"
HOST_WORDS = ("docker", "tailscale", "openclaw", "build-and-check")

FENCE = re.compile(r"^[ \t]*```[^\n]*\n(.*?)^[ \t]*```", re.S | re.M)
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
INLINE_CODE = re.compile(r"`([^`\n]+)`")
INLINE_FLAG = re.compile(r"^--[a-z][a-z-]*$")
REST_PATH = re.compile(r"(?<![A-Za-z_.\-])/(?:v1(?:/[A-Za-z0-9_{}.\-]+)*|healthz|mcp)(?![A-Za-z0-9_\-])")
TOOL_NAME = re.compile(r"(?<![A-Za-z0-9_])gli_[a-z]+(?![A-Za-z0-9_])")
REPO_PATH = re.compile(
    r"(?<![A-Za-z0-9_./<-])((?:src|tests|scripts|docs|methodology|research)/[A-Za-z0-9_./\-]*[A-Za-z0-9_]|compose\.yaml|Dockerfile)"
)
OTHER_ROUTES = {"/healthz", "/mcp", "/v1/prints/{print_id}/chart.svg"}
HOST_RUN_CLAIMS = (
    r"image (?:was|has been|is|got) (?:built|run|started|deployed|verified|checked)",
    r"(?:has|have|had) been (?:deployed|verified on|built on|run on|tested on)",
    r"(?:passed|ran|run|verified|tested|deployed|built) (?:on|to|at) the (?:host|server)",
    r"was (?:deployed|installed|registered)",
    r"\b(?:we|i) (?:deployed|installed|registered|ran|built)",
)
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


def _outside_fences(text: str) -> str:
    return FENCE.sub("", text)


def inline_problems(text: str) -> list[str]:
    """Problems with ``gli ...`` and ``--flag`` spans in prose: a verb or a flag that does not exist."""
    _parser, verb_parsers = cli._build_parser({})
    flags: dict[str, set[str]] = {}
    for verb, (module_name, prefix) in cli.VERBS.items():
        add = getattr(importlib.import_module(module_name), f"{prefix}_arguments", None)
        if add is not None:
            add(verb_parsers[verb])
        flags[verb] = {opt for action in verb_parsers[verb]._actions for opt in action.option_strings}
    every_flag = set().union(*flags.values()) | {"--version"}
    problems = []
    for span in INLINE_CODE.findall(_outside_fences(text)):
        words = span.split()
        if words and words[0] == "gli" and len(words) > 1 and not words[1].startswith(("-", "<")):
            if words[1] not in cli.VERBS:
                problems.append(f"{span}: no such verb")
                continue
            problems.extend(
                f"{span}: {w} is not an option of gli {words[1]}"
                for w in words[2:]
                if w.startswith("--") and w not in flags[words[1]]
            )
        elif INLINE_FLAG.match(span) and span not in every_flag:
            problems.append(f"{span}: not an option of any gli verb")
    return problems


def reference_problems(text: str, root: Path) -> list[str]:
    """REST paths, tool names and repository paths the text names that do not exist."""
    problems = []
    valid_paths = {op.path for op in OPERATIONS} | OTHER_ROUTES
    for path in REST_PATH.findall(text):
        if path.rstrip(".") not in valid_paths:
            problems.append(f"{path}: no such route")
    valid_tools = {tool_name(op) for op in OPERATIONS}
    for tool in TOOL_NAME.findall(text):
        if tool not in valid_tools:
            problems.append(f"{tool}: no such tool")
    for path in REPO_PATH.findall(text):
        if not (root / path).exists():
            problems.append(f"{path}: no such file")
    return problems


def host_lines_outside_g4(text: str) -> list[str]:
    """Lines naming docker, tailscale, openclaw or the build script that are not under a G4 heading.

    A heading counts when it or any heading above it contains ``G4 (not run yet)``; a ``#`` line inside a
    fenced block is never a heading.
    """
    outside = []
    stack: list[tuple[int, bool]] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        heading = None if in_fence else re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, G4_HEADING in heading.group(2)))
        under_g4 = any(flag for _, flag in stack)
        if any(word in line.lower() for word in HOST_WORDS) and not under_g4:
            outside.append(line.strip())
    return outside


def g4_heading_problems(text: str) -> list[str]:
    """Every heading that mentions G4 must say ``G4 (not run yet)``."""
    return [
        line.strip()
        for line in _outside_fences(text).splitlines()
        if re.match(r"^#{1,6}\s", line) and "G4" in line and G4_HEADING not in line
    ]


def host_run_claims(text: str) -> list[str]:
    """Phrases that say the image or a host step was built, run, deployed or verified."""
    claims = []
    for pattern in HOST_RUN_CLAIMS:
        for match in re.finditer(pattern, text, re.I):
            sentence = re.split(r"[.!?]\s|\n", text[: match.start()])[-1]
            if not re.search(r"\b(?:no|not|never|none|nothing|nor)\b", sentence, re.I):  # "No image has been built"
                claims.append(match.group(0))
    return claims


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


@pytest.mark.parametrize("name", DOCS)
def test_documented_variables_exist_in_the_code(docs_dir, repo_root, name):
    documented = set(GLI_VARIABLE.findall(_text(docs_dir, name)))
    in_code = _code_variables(Path(repo_root))
    assert not documented - in_code, sorted(documented - in_code)


def test_every_variable_config_reads_is_in_the_readme(docs_dir, repo_root):
    documented = set(GLI_VARIABLE.findall(_text(docs_dir, README)))
    in_config = set(GLI_VARIABLE.findall((Path(repo_root) / "src" / "gli" / "config.py").read_text(encoding="utf-8")))
    assert in_config
    assert not in_config - documented, sorted(in_config - documented)


@pytest.mark.parametrize("name", DOCS)
def test_drafts_quote_the_standing_line_in_force(docs_dir, name):
    assert disclaimer.IN_FORCE == "standing"
    assert disclaimer.STANDING_LINE in _text(docs_dir, name)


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


# -- tests: the runbook and the skill file (task 2) ---------------------------------------------------------


@pytest.mark.parametrize("name", DOCS)
def test_inline_gli_spans_and_flags_exist(docs_dir, name):
    assert inline_problems(_text(docs_dir, name)) == []


@pytest.mark.parametrize("name", DOCS)
def test_named_routes_tools_and_files_exist(docs_dir, repo_root, name):
    assert reference_problems(_text(docs_dir, name), Path(repo_root)) == []


@pytest.mark.parametrize("name", DOCS)
def test_host_steps_sit_under_a_g4_not_run_yet_heading(docs_dir, name):
    text = _text(docs_dir, name)
    assert host_lines_outside_g4(text) == []
    assert g4_heading_problems(text) == []
    assert G4_HEADING in text


@pytest.mark.parametrize("name", DOCS)
def test_no_draft_claims_a_host_run(docs_dir, name):
    assert host_run_claims(_text(docs_dir, name)) == []


def test_runbook_has_its_sections_and_commands(docs_dir):
    text = _text(docs_dir, RUNBOOK)
    for heading in (
        "## Running the service",
        "## Runs from host cron",
        "## Webhook receiver",
        "## Dead-man watcher",
        "## Exit codes",
        "## Restore and verify",
        "## Troubleshooting",
        "## G4 (not run yet): deployment steps",
    ):
        assert heading in text, heading
    commands = documented_commands(text)
    assert ["gli", "serve", "--no-scheduler"] in commands
    assert any(argv[:2] == ["gli", "run"] and "--json" in argv for argv in commands)
    assert ["gli", "verify", "--replay", "--json"] in commands
    assert ["gli", "status", "--json"] in commands
    for needed in ("X-GLI-Signature", "X-GLI-Timestamp", "X-GLI-Event", "event_id", "deadman.overdue", "/v1/freshness"):
        assert needed in text, needed
    for needed in ("421", "401", "exit 4", "CRON_TZ=America/New_York"):
        assert needed in text, needed
    for event in ("monday_update", "failure", "heartbeat"):
        assert event in text, event


def test_skill_file_is_small_and_names_what_an_agent_needs(docs_dir):
    text = _text(docs_dir, SKILL)
    assert len(text) < SKILL_MAX_CHARS
    assert text.startswith("---\nname: gli\n")
    for needed in ("gli latest --json", "gli_latest", "gli_status", "gli_run", "Ask the owner", "bearer token"):
        assert needed in text, needed
    assert ["gli", "latest", "--json"] in documented_commands(text)
    assert f"## Installed at {G4_HEADING}" in text
    read_tools = {tool_name(op) for op in OPERATIONS if not op.privileged}
    assert read_tools <= set(TOOL_NAME.findall(text))


# -- tests: the new checks can fail -------------------------------------------------------------------------


def test_a_planted_inline_verb_or_flag_is_reported():
    assert inline_problems("use `gli frobnicate` here")
    assert inline_problems("use `gli history --bogus` here")
    assert inline_problems("the `--nonexistent` flag")
    assert inline_problems("`gli history --limit 3` and `--no-scheduler` and `gli backfill`") == []


def test_a_planted_route_tool_or_file_is_reported(repo_root):
    root = Path(repo_root)
    assert reference_problems("GET /v1/nothing", root)
    assert reference_problems("the tool gli_frobnicate", root)
    assert reference_problems("run scripts/not-there.sh", root)
    assert reference_problems("see src/gli/not_a_module.py", root)
    good = "GET /v1/latest, /mcp, /healthz, /v1/prints/{print_id}/chart.svg, gli_latest, scripts/mcp_smoke.py, compose.yaml"
    assert reference_problems(good, root) == []
    assert reference_problems("http://127.0.0.1:8080/mcp and scripts/build-and-check.sh.", root) == []


def test_planted_host_lines_and_headings_are_reported():
    assert host_lines_outside_g4("# T\n\nrun docker compose up\n")
    assert host_lines_outside_g4("# T\n\n## G4 (not run yet): host\n\nrun docker compose up\n") == []
    nested = "## G4 (not run yet): host\n\n### Sub\n\ntailscale serve\n\n## Next\n\nopenclaw mcp add\n"
    assert host_lines_outside_g4(nested) == ["openclaw mcp add"]
    assert g4_heading_problems("## G4 deployment\n") == ["## G4 deployment"]
    assert g4_heading_problems("## G4 (not run yet): deployment\n") == []


def test_planted_host_run_claims_are_reported():
    for claim in (
        "The image was built on the host.",
        "the image has been deployed",
        "This passed on the host.",
        "We deployed it last week.",
    ):
        assert host_run_claims(claim), claim
    assert host_run_claims("None of these steps has been run. No image has been built or run on a host.") == []
    later = host_run_claims("No image has been built. Later the image has been deployed.")
    assert later and all("deployed" in claim for claim in later)
