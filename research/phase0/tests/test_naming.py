"""Naming and layout guards (D8, D-08).

The two trademarked dollar-index names must never appear in our own files, names
or prose; the pillar is the "synthetic dollar index". The names are built from
halves at runtime so this file does not contain either one.
"""

from __future__ import annotations

import re

FORBIDDEN = ("DX" + "Y", "US" + "DX")
URL = re.compile(r"https?://[^\s)>\]\"']+")
TEXT_SUFFIXES = {".py", ".json", ".jsonl", ".md", ".txt", ".toml"}


def _strip_urls(text: str) -> str:
    return URL.sub("", text)


def _names_under(root):
    if root.is_dir():
        for path in root.rglob("*"):
            yield path


def test_no_forbidden_name_in_file_or_directory_names(repo_root):
    for base in (repo_root / "research", repo_root / "tests" / "fixtures"):
        for path in _names_under(base):
            lowered = path.name.lower()
            for word in FORBIDDEN:
                assert word.lower() not in lowered, f"{path.relative_to(repo_root)}"


def test_no_forbidden_name_in_our_text_files(repo_root):
    files = [
        p
        for p in _names_under(repo_root / "research" / "phase0")
        if p.is_file() and p.suffix in TEXT_SUFFIXES and "__pycache__" not in p.parts
    ]
    files += [
        p
        for p in (
            repo_root / "pyproject.toml",
            repo_root / "tests" / "fixtures" / "README.md",
            repo_root / "docs" / "SOURCES.md",
        )
        if p.is_file()
    ]
    for path in files:
        text = _strip_urls(path.read_text(encoding="utf-8")).lower()
        for word in FORBIDDEN:
            assert word.lower() not in text, f"{path.relative_to(repo_root)} contains a forbidden name"


def test_no_service_package_directory(repo_root):
    assert not (repo_root / "src" / "gli").exists(), "D-08: no src/gli in this phase"
