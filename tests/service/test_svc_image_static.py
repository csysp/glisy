"""Static checks of the image packaging (plan 05-06, D-01, D-02, RO-4).

Nothing here builds or runs an image: no Docker daemon exists in this environment and the real
build is a step at gate G4 (``scripts/build-and-check.sh``). These tests read ``Dockerfile``,
``.dockerignore``, ``compose.yaml`` and ``.gitignore`` as text and prove every property that text
can prove: the base image is pinned by one index digest, the image is non-root, the SQLite floor
assertion equals ``MIN_SQLITE``, no secret-like ENV or ARG exists, the port is published on the
loopback only, and the dockerignore keeps the repository's private folders out of the build.
"""

from __future__ import annotations

import json
import re
import shlex
from fnmatch import fnmatch
from pathlib import Path

import pytest

from gli.store.db import MIN_SQLITE

ROOT = Path(__file__).resolve().parents[2]

IMAGE_REF = re.compile(r"python:3\.14-alpine3\.24@sha256:[0-9a-f]{64}")
SECRET_NAME = re.compile(r"token|secret|key|password", re.IGNORECASE)
REQUIRED_IGNORES = (
    ".git", ".planning", ".claude", "research", "tests", "docs", ".venv", "**/__pycache__",
    "*.db", "*.db-wal", "*.db-shm", "*.db.lock", ".env*", "*.pem", "secrets", "scripts",
    "BUILD_BRIEF.md",
)
MUST_STAY_IN_CONTEXT = ("pyproject.toml", "uv.lock", "src", "methodology")


# -- Dockerfile parsing -----------------------------------------------------------


def parse_dockerfile(text: str) -> list[tuple[str, str]]:
    """Return (INSTRUCTION, arguments) pairs: comments dropped, continuation lines joined."""
    pairs: list[tuple[str, str]] = []
    pending = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not pending and (not line or line.startswith("#")):
            continue
        if pending and line.startswith("#"):
            continue
        if line.endswith("\\"):
            pending += line[:-1].rstrip() + " "
            continue
        full = (pending + line).strip()
        pending = ""
        if full:
            word, _, rest = full.partition(" ")
            pairs.append((word.upper(), rest.strip()))
    if pending.strip():
        word, _, rest = pending.strip().partition(" ")
        pairs.append((word.upper(), rest.strip()))
    return pairs


def stages(pairs: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """Split the instruction list at each FROM; each stage starts with its FROM."""
    out: list[list[tuple[str, str]]] = []
    for word, rest in pairs:
        if word == "FROM":
            out.append([])
        if out:
            out[-1].append((word, rest))
    return out


def env_pairs(pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Every (name, value) set by an ENV instruction (KEY=VALUE form or the legacy KEY VALUE)."""
    found: list[tuple[str, str]] = []
    for word, rest in pairs:
        if word != "ENV":
            continue
        tokens = shlex.split(rest)
        if tokens and "=" in tokens[0]:
            for token in tokens:
                name, _, value = token.partition("=")
                found.append((name, value))
        elif tokens:
            found.append((tokens[0], " ".join(tokens[1:])))
    return found


def exec_form(arguments: str) -> list[str]:
    value = json.loads(arguments)
    assert isinstance(value, list) and all(isinstance(item, str) for item in value), arguments
    return value


@pytest.fixture(scope="module")
def dockerfile_text() -> str:
    return (ROOT / "Dockerfile").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def pairs(dockerfile_text: str) -> list[tuple[str, str]]:
    return parse_dockerfile(dockerfile_text)


@pytest.fixture(scope="module")
def final_stage(pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    return stages(pairs)[-1]


# -- Dockerfile: base image, stages, user -----------------------------------------


def test_every_from_is_the_same_digest_pinned_alpine_image(pairs):
    froms = [rest for word, rest in pairs if word == "FROM"]
    assert len(froms) == 2, "multi-stage: one builder and one final stage"
    digests = set()
    for rest in froms:
        image = rest.split()[0]
        assert IMAGE_REF.fullmatch(image), f"FROM must be python:3.14-alpine3.24 by 64-hex digest: {rest}"
        digests.add(image.partition("@")[2])
    assert len(digests) == 1, "both stages must carry the same index digest"


def test_exactly_two_stages_builder_then_final(pairs):
    parts = stages(pairs)
    assert len(parts) == 2
    assert parts[0][0][1].lower().endswith(" as builder")


def test_final_stage_runs_as_a_non_root_user(final_stage):
    users = [rest.strip() for word, rest in final_stage if word == "USER"]
    assert users, "the final stage must set USER"
    last = users[-1].split(":")[0].lower()
    assert last not in {"root", "0", ""}, f"final USER is root: {users[-1]}"


def test_healthcheck_probes_healthz_on_loopback(final_stage):
    checks = [rest for word, rest in final_stage if word == "HEALTHCHECK"]
    assert len(checks) == 1
    assert "http://127.0.0.1:8080/healthz" in checks[0]


# -- Dockerfile: locked install, no extras, exact uv ------------------------------


def test_uv_sync_lines_use_the_frozen_runtime_lock_only(pairs):
    syncs = [rest for word, rest in pairs if word == "RUN" and "uv sync" in rest]
    assert len(syncs) == 2
    for line in syncs:
        assert "--frozen" in line.split() and "--no-dev" in line.split(), line
    assert {"--no-install-project", "--no-build"} <= set(syncs[0].split()), syncs[0]
    assert "--no-editable" in syncs[1].split(), syncs[1]


def test_no_research_group_or_extra_is_installed(dockerfile_text):
    body = "\n".join(
        line for line in dockerfile_text.splitlines() if not line.strip().startswith("#")
    )
    for flag in ("--group", "--all-groups", "--extra", "--all-extras", "--only-group", "--with"):
        assert flag not in body.split(), f"{flag} would pull non-runtime packages into the image"


def test_uv_is_pinned_to_one_exact_version(pairs):
    installs = [rest for word, rest in pairs if word == "RUN" and "pip install" in rest]
    assert len(installs) == 1
    assert re.search(r"\buv==\d+\.\d+\.\d+\b", installs[0]), installs[0]


def test_no_system_packages_are_installed(pairs):
    for word, rest in pairs:
        if word == "RUN":
            assert "apk " not in rest and "apt-get" not in rest, rest


# -- Dockerfile: SQLite floor ------------------------------------------------------


def test_sqlite_assertion_tuple_equals_the_store_floor(final_stage):
    runs = [rest for word, rest in final_stage if word == "RUN" and "sqlite_version_info" in rest]
    assert len(runs) == 1, "the final stage asserts the SQLite floor exactly once"
    match = re.search(r"sqlite_version_info\s*>=\s*\((\d+),\s*(\d+),\s*(\d+)\)", runs[0])
    assert match, runs[0]
    assert tuple(int(part) for part in match.groups()) == tuple(MIN_SQLITE)
    assert "python -I" in runs[0]


# -- Dockerfile: no secrets --------------------------------------------------------


def test_no_secret_like_env_or_arg_and_no_old_sqlite_override(pairs, dockerfile_text):
    assert not [rest for word, rest in pairs if word == "ARG"], "no build arguments"
    for name, _ in env_pairs(pairs):
        assert not SECRET_NAME.search(name), f"secret-like ENV name: {name}"
    code = "\n".join(
        line for line in dockerfile_text.splitlines() if not line.strip().startswith("#")
    )
    assert "GLI_ALLOW_OLD_SQLITE" not in code
    for word, rest in pairs:
        if word == "COPY":
            assert ".env" not in rest and "secrets" not in rest, rest


def test_entrypoint_and_cmd_bind_all_interfaces_inside_the_container(pairs):
    entry = [rest for word, rest in pairs if word == "ENTRYPOINT"]
    cmd = [rest for word, rest in pairs if word == "CMD"]
    assert len(entry) == 1 and exec_form(entry[0]) == ["gli"]
    assert len(cmd) == 1
    args = exec_form(cmd[0])
    assert args[0] == "serve"
    assert args[args.index("--host") + 1] == "0.0.0.0"
    assert args[args.index("--port") + 1] == "8080"
    assert any(word == "EXPOSE" and rest.strip() == "8080" for word, rest in pairs)


def test_data_directory_is_the_volume(pairs):
    volumes = [rest for word, rest in pairs if word == "VOLUME"]
    assert volumes and exec_form(volumes[0]) == ["/data"]
    env = dict(env_pairs(pairs))
    assert env["GLI_DB"] == "/data/gli.db"


# -- .dockerignore -----------------------------------------------------------------


def _ignore_patterns() -> list[str]:
    lines = (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def test_dockerignore_lists_the_private_and_generated_paths():
    patterns = set(_ignore_patterns())
    missing = [entry for entry in REQUIRED_IGNORES if entry not in patterns]
    assert not missing, f".dockerignore lacks {missing}"


def test_dockerignore_keeps_the_build_inputs_in_the_context():
    for pattern in _ignore_patterns():
        if pattern.startswith("!"):
            continue
        bare = pattern.lstrip("/").rstrip("/")
        for needed in MUST_STAY_IN_CONTEXT:
            assert not fnmatch(needed, bare), f".dockerignore pattern {pattern!r} excludes {needed}"


# -- compose.yaml (read as text: there is no YAML parser in the environment) -------


def _compose_lines() -> list[str]:
    text = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    return [line.rstrip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def compose_blocks(lines: list[str], key: str) -> list[list[str]]:
    """Every block of lines nested under a ``key:`` line, with the key's own line excluded."""
    blocks: list[list[str]] = []
    for position, line in enumerate(lines):
        if line.strip() != f"{key}:":
            continue
        base = _indent(line)
        block: list[str] = []
        for follower in lines[position + 1:]:
            if _indent(follower) <= base:
                break
            block.append(follower)
        blocks.append(block)
    return blocks


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def test_every_published_port_is_bound_to_the_loopback():
    port_lines = [line for block in compose_blocks(_compose_lines(), "ports") for line in block]
    assert port_lines, "compose must publish the service port"
    for line in port_lines:
        item = _unquote(line.strip().removeprefix("-").strip())
        assert item.startswith("127.0.0.1:"), f"port published beyond the loopback: {item}"
    assert "127.0.0.1:8080:8080" in {
        _unquote(line.strip().removeprefix("-").strip()) for line in port_lines
    }
    assert not any(line.strip().startswith("network_mode") for line in _compose_lines())


def test_compose_environment_holds_no_secret_value():
    env_lines = [line for block in compose_blocks(_compose_lines(), "environment") for line in block]
    assert env_lines
    names = set()
    for line in env_lines:
        entry = line.strip().removeprefix("-").strip()
        name, sep, value = entry.partition(":") if ":" in entry.split("=")[0] else entry.partition("=")
        assert sep, f"environment entry without a value: {line}"
        name, value = name.strip(), _unquote(value)
        names.add(name)
        if SECRET_NAME.search(name):
            assert name.endswith("_FILE"), f"{name} must be a *_FILE variable"
            assert value.startswith("/run/secrets/"), f"{name} must point under /run/secrets/"
    assert {"GLI_RUN_TOKEN_FILE", "GLI_FRED_API_KEY_FILE"} <= names
    assert "GLI_ALLOW_OLD_SQLITE" not in "\n".join(_compose_lines())


def test_compose_hardening_and_secret_files():
    text = "\n".join(_compose_lines())
    assert "read_only: true" in text
    assert "no-new-privileges:true" in text
    assert re.search(r"cap_drop:\s*\n\s*-\s*ALL", text)
    assert "stop_grace_period: 60s" in text
    secrets = [line.strip() for block in compose_blocks(_compose_lines(), "secrets") for line in block]
    files = [line for line in secrets if line.startswith("file:")]
    assert sorted(files) == [
        "file: ./secrets/gli_fred_api_key",
        "file: ./secrets/gli_run_token",
    ]


def test_gitignore_excludes_the_host_secrets_directory():
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "secrets/" in [line.strip() for line in lines]


# -- the parsers have teeth ---------------------------------------------------------


def test_parsers_see_planted_defects():
    planted = (
        "FROM python:3.14-alpine3.24@sha256:" + "a" * 64 + " AS builder\n"
        "ENV GLI_TOKEN=abc \\\n    OTHER=1\n"
        "ARG SECRET_THING\n"
        "FROM python:3.14-alpine3.24\n"
        "USER root\n"
    )
    pairs = parse_dockerfile(planted)
    assert [word for word, _ in pairs] == ["FROM", "ENV", "ARG", "FROM", "USER"]
    assert ("GLI_TOKEN", "abc") in env_pairs(pairs) and ("OTHER", "1") in env_pairs(pairs)
    assert len(stages(pairs)) == 2
    assert not IMAGE_REF.fullmatch(stages(pairs)[1][0][1].split()[0])
    lines = ["services:", "  x:", "    ports:", '      - "0.0.0.0:80:80"', "    other: 1"]
    assert compose_blocks(lines, "ports") == [['      - "0.0.0.0:80:80"']]


# =====================================================================================
# Task 2: the G4 script and the uv.lock wheel matrix for both architectures
# =====================================================================================

ARCHES = ("x86_64", "aarch64")
LOCK_PYTHON = "3.14"
REQUIRED_IN_CLOSURE = {
    "fastapi", "uvicorn", "mcp", "pandas", "numpy", "pydantic", "httpx2", "tzdata",
}
FORBIDDEN_IN_CLOSURE = {
    "scipy", "statsmodels", "matplotlib", "pytest", "ipykernel", "httpx", "nbclient", "pywin32",
}
SCRIPT = ROOT / "scripts" / "build-and-check.sh"


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _marker_applies(marker: str | None) -> bool:
    """True when a lock edge applies on Linux with the image's Python, on either architecture."""
    if not marker:
        return True
    from packaging.markers import Marker

    for machine in ARCHES:
        environment = {
            "implementation_name": "cpython",
            "implementation_version": f"{LOCK_PYTHON}.10",
            "os_name": "posix",
            "platform_machine": machine,
            "platform_python_implementation": "CPython",
            "platform_release": "",
            "platform_system": "Linux",
            "platform_version": "",
            "python_full_version": f"{LOCK_PYTHON}.10",
            "python_version": LOCK_PYTHON,
            "sys_platform": "linux",
            "extra": "",
        }
        if Marker(marker).evaluate(environment):
            return True
    return False


def _packages(lock: dict) -> dict[str, dict]:
    return {_norm(pkg["name"]): pkg for pkg in lock.get("package", [])}


def runtime_closure(lock: dict, root: str = "gli") -> set[str]:
    """Names reachable from the root package's runtime dependencies through the lock edges.

    Dependency groups (the research group) are not walked. An edge whose marker does not apply on
    Linux with Python 3.14 (for example ``sys_platform == 'win32'``) is skipped. An edge that names
    extras also pulls that package's optional dependencies for those extras.
    """
    packages = _packages(lock)
    seen: set[str] = set()
    stack = [_norm(root)]
    while stack:
        name = stack.pop()
        if name in seen or name not in packages:
            continue
        seen.add(name)
        pkg = packages[name]
        edges = list(pkg.get("dependencies", []))
        for edge in list(edges):
            for extra in edge.get("extra", []):
                target = packages.get(_norm(edge["name"]), {})
                edges.extend(target.get("optional-dependencies", {}).get(extra, []))
        for edge in edges:
            if _marker_applies(edge.get("marker")):
                stack.append(_norm(edge["name"]))
    return seen


def _wheel_ok(filename: str, arch: str) -> bool:
    from packaging.utils import parse_wheel_filename

    _, _, _, tags = parse_wheel_filename(filename)
    for tag in tags:
        if tag.platform == "any" and tag.abi == "none" and re.fullmatch(r"py3\d*", tag.interpreter):
            return True
        if tag.platform.startswith("musllinux_") and tag.platform.endswith(f"_{arch}"):
            if tag.interpreter == "cp314" and tag.abi == "cp314":
                return True
            match = re.fullmatch(r"cp3(\d+)", tag.interpreter)
            if tag.abi == "abi3" and match and int(match.group(1)) <= 14:
                return True
    return False


def wheel_problems(lock: dict, names) -> list[str]:
    """Problems that would force a source build (and so a compiler) for the image on any arch."""
    packages = _packages(lock)
    problems: list[str] = []
    for name in sorted(_norm(item) for item in names):
        pkg = packages.get(name)
        if pkg is None:
            problems.append(f"{name}: not in the lock")
            continue
        source = pkg.get("source", {})
        if "editable" in source or "virtual" in source:
            continue
        files = [wheel["url"].rsplit("/", 1)[-1] for wheel in pkg.get("wheels", [])]
        if not files:
            problems.append(f"{name}: sdist only, no wheel for the image")
            continue
        for arch in ARCHES:
            if not any(_wheel_ok(file, arch) for file in files):
                problems.append(f"{name}: no pure or musllinux cp314/abi3 wheel for {arch}")
    return problems


@pytest.fixture(scope="module")
def lock() -> dict:
    import tomllib

    return tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))


def test_runtime_closure_holds_the_service_and_not_the_research_group(lock):
    closure = runtime_closure(lock)
    assert REQUIRED_IN_CLOSURE <= closure, REQUIRED_IN_CLOSURE - closure
    assert not (FORBIDDEN_IN_CLOSURE & closure), FORBIDDEN_IN_CLOSURE & closure
    assert "gli" in closure
    assert len(closure) >= 30


def test_every_runtime_package_has_a_pure_or_musl_wheel_for_both_architectures(lock):
    closure = runtime_closure(lock)
    assert wheel_problems(lock, closure) == []


def _planted_lock() -> dict:
    base = "https://files.example/p/"

    def wheel(file: str) -> dict:
        return {"url": base + file}

    return {
        "package": [
            {
                "name": "gli",
                "source": {"editable": "."},
                "dependencies": [
                    {"name": "pure"},
                    {"name": "native"},
                    {"name": "sdist-only"},
                    {"name": "glibc-only"},
                    {"name": "one-arch"},
                    {"name": "winonly", "marker": "sys_platform == 'win32'"},
                    {"name": "withextra", "extra": ["fast"]},
                ],
                "dev-dependencies": {"research": [{"name": "scipy"}]},
            },
            {"name": "pure", "wheels": [wheel("pure-1-py3-none-any.whl")]},
            {
                "name": "native",
                "wheels": [
                    wheel("native-1-cp314-cp314-musllinux_1_2_x86_64.whl"),
                    wheel("native-1-cp314-cp314-musllinux_1_2_aarch64.whl"),
                    wheel("native-1-cp314-cp314-manylinux_2_28_x86_64.whl"),
                ],
            },
            {"name": "sdist-only", "sdist": {"url": base + "s.tar.gz"}},
            {
                "name": "glibc-only",
                "wheels": [
                    wheel("g-1-cp314-cp314-manylinux_2_28_x86_64.manylinux_2_28_aarch64.whl")
                ],
            },
            {
                "name": "one-arch",
                "wheels": [
                    wheel("o-1-cp311-abi3-musllinux_1_2_x86_64.whl"),
                    wheel("o-1-cp313-cp313-musllinux_1_2_aarch64.whl"),
                ],
            },
            {"name": "winonly", "wheels": [wheel("w-1-py3-none-win_amd64.whl")]},
            {
                "name": "withextra",
                "wheels": [wheel("x-1-py3-none-any.whl")],
                "optional-dependencies": {"fast": [{"name": "fast-dep"}]},
            },
            {"name": "fast-dep", "wheels": [wheel("f-1-py3-none-any.whl")]},
            {"name": "scipy", "sdist": {"url": base + "scipy.tar.gz"}},
        ]
    }


def test_closure_walk_skips_win32_edges_groups_and_follows_extras():
    closure = runtime_closure(_planted_lock())
    assert "winonly" not in closure and "scipy" not in closure
    assert "fast-dep" in closure and "withextra" in closure


def test_wheel_problems_flags_sdist_glibc_and_single_architecture_packages():
    lock = _planted_lock()
    problems = wheel_problems(lock, runtime_closure(lock))
    assert {line.split(":")[0] for line in problems} == {"sdist-only", "glibc-only", "one-arch"}
    assert any(line.startswith("sdist-only") and "sdist only" in line for line in problems)
    glibc = [line for line in problems if line.startswith("glibc-only")]
    assert len(glibc) == 2, "manylinux wheels do not satisfy either architecture"
    one_arch = [line for line in problems if line.startswith("one-arch")]
    assert len(one_arch) == 1 and "aarch64" in one_arch[0]


# -- the G4 build-and-check script --------------------------------------------------


def test_build_script_is_valid_bash_and_guarded():
    import subprocess

    assert SCRIPT.is_file()
    subprocess.run(["bash", "-n", str(SCRIPT)], check=True)
    text = SCRIPT.read_text(encoding="utf-8")
    assert "set -euo pipefail" in text
    assert text.count("GLI_G4_APPROVED") >= 2
    assert "docker push" not in text
    assert "mcp_smoke.py" in text


@pytest.mark.parametrize("value", [None, "0", ""])
def test_build_script_refuses_before_g4_with_exit_2(value, tmp_path):
    import os
    import subprocess

    env = {key: val for key, val in os.environ.items() if key != "GLI_G4_APPROVED"}
    if value is not None:
        env["GLI_G4_APPROVED"] = value
    done = subprocess.run(
        ["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=30, cwd=tmp_path
    )
    assert done.returncode == 2, (done.returncode, done.stdout, done.stderr)
    assert "G4" in done.stderr


def test_build_script_holds_no_secret_value():
    text = SCRIPT.read_text(encoding="utf-8")
    assert not re.search(r"(?<![A-Za-z0-9])[A-Za-z0-9]{32,}(?![A-Za-z0-9])", text)
    for name in ("GLI_RUN_TOKEN", "GLI_FRED_API_KEY", "GLI_WEBHOOK_URL", "GLI_WEBHOOK_SECRET"):
        assert not re.search(rf"\b{name}(_FILE)?=", text), name
    assert "GLI_ALLOW_OLD_SQLITE" not in text
