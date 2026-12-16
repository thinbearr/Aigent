"""Load a local `.env` file into the process environment (no dependency, never overrides a variable that is already set).

Secrets (API keys) live in `.env`, which is git-ignored. Nothing here prints or returns a value.
"""
from __future__ import annotations

import os
from pathlib import Path

_DONE = False


def load(extra_dirs: tuple[Path, ...] = ()) -> list[str]:
    """Read `.env` from the working directory and the repository root. Returns the NAMES of the variables it set (never values)."""
    global _DONE
    set_names: list[str] = []
    here = Path(__file__).resolve()
    for d in (Path.cwd(), here.parents[2], *extra_dirs):
        p = d / ".env"
        if not p.is_file():
            continue
        for line in p.read_text(encoding="utf8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip().removeprefix("export ").strip(), v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v
                set_names.append(k)
    _DONE = True
    return set_names
