"""Reading the frozen methodology file with its hash check (D-06, T-4-08).

The pure validation and digest live in ``gli.core.methodology``; this module adds the file
access and ``tomllib`` the pure core may not have. The methodology file's SHA-256, taken over
its bytes, is stored beside it in ``<path>.sha256`` (``<hex>  <name>``). ``load_methodology``
reads the bytes once, compares their digest with the stored one and refuses a file that
differs; ``params_from_body`` does the same check for methodology bytes held in the store.

The path always comes from the caller (settings), never from this module's location. A
methodology change is a new file, never an edit; this module never writes a methodology file.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from .core import methodology as _core

METHODOLOGY_VERSION = "1.0"

_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _stored_digest(hash_path: Path) -> str:
    try:
        text = hash_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValueError(f"methodology hash file missing: {hash_path}") from None
    tokens = text.split()
    if not tokens or not _HEX64.match(tokens[0]):
        raise ValueError(f"methodology hash file malformed: {hash_path}")
    return tokens[0]


def load_methodology(path, *, check_hash=True, require_modes=True) -> tuple[dict, str, bytes]:
    """Return ``(params, sha256_hex, body)`` for the methodology file at ``path``.

    The bytes are read once. With ``check_hash`` their SHA-256 must equal the first token of
    ``<path>.sha256`` or ``ValueError("methodology hash mismatch: <name>")`` is raised before
    anything is parsed; a missing or malformed hash file is refused. The same bytes are then
    parsed with ``tomllib`` and validated, and returned so the store can keep them.
    """
    resolved = Path(path)
    body = resolved.read_bytes()
    sha = _core.digest(body)
    if check_hash:
        stored = _stored_digest(resolved.with_name(resolved.name + ".sha256"))
        if stored != sha:
            raise ValueError(f"methodology hash mismatch: {resolved.name}")
    params = tomllib.loads(body.decode("utf-8"))
    _core.validate(params, require_modes=require_modes)
    return params, sha, body


def params_from_body(body: bytes, expected_sha256: str, *, require_modes=True) -> dict:
    """Parameters rebuilt from stored methodology ``body``; refuses bytes whose digest differs from ``expected_sha256``."""
    if _core.digest(body) != expected_sha256:
        raise ValueError(f"methodology hash mismatch: stored body is not {expected_sha256[:12]}")
    params = tomllib.loads(body.decode("utf-8"))
    _core.validate(params, require_modes=require_modes)
    return params
