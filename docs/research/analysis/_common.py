# SPDX-License-Identifier: Apache-2.0
"""Shared helpers for the research analysis scripts.

Every script reads its raw input from a path given on the command line and writes only beneath
``working/``, which is gitignored. Nothing here writes into the repository's committed tables.
"""

from __future__ import annotations

import argparse
from pathlib import Path

#: Default output root, relative to the directory the script is run from (the repository root).
DEFAULT_OUT = Path("working") / "research" / "tables"


def parser(description: str, input_help: str) -> argparse.ArgumentParser:
    """Build the common command line: one raw input path and an output directory."""
    p = argparse.ArgumentParser(description=description)
    p.add_argument("input", type=Path, help=input_help)
    p.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"output directory; must lie under a 'working' directory (default: {DEFAULT_OUT})",
    )
    return p


def output_dir(out: Path) -> Path:
    """Return ``out`` created, refusing any path that is not under a ``working`` directory."""
    resolved = out.resolve()
    if "working" not in resolved.parts:
        raise SystemExit(f"refusing to write outside a 'working' directory: {out}")
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved
