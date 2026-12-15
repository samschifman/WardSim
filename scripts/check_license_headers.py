#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify that source files carry an SPDX Apache-2.0 license header.

Enforced for code and config sources (see ``CHECKED_SUFFIXES``). Markdown/prose, JSON, lockfiles,
generated artifacts, vendored dependencies, and empty marker files (e.g. ``py.typed``) are exempt.

Usage::

    python3 scripts/check_license_headers.py [root]

Exits 0 if every checked file has the header, else 1 (printing the offenders). Run via
``make check-licenses``; also wired into CI.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

SPDX_TOKEN = "SPDX-License-Identifier: Apache-2.0"

#: File suffixes whose contents must begin (within the first few lines) with the SPDX token.
CHECKED_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".yml", ".yaml"}

#: Directories never descended into.
EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    ".idea",
    ".uv",
    "dev_prompts",
    # Run bundles, run sets and scratch files: ignored by git (part 3).
    "working",
}

#: Specific filenames exempted even when their suffix is checked.
EXEMPT_FILENAMES = {"py.typed", "pnpm-lock.yaml", "pnpm-workspace.yaml"}

#: How many leading lines to scan for the token (allows for shebangs/encoding lines).
HEADER_SCAN_LINES = 5


def _iter_source_files(root: Path) -> Iterator[Path]:
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in path.relative_to(root).parts):
            continue
        if path.name in EXEMPT_FILENAMES:
            continue
        if path.suffix.lower() not in CHECKED_SUFFIXES:
            continue
        yield path


def _has_header(path: Path) -> bool:
    try:
        with path.open(encoding="utf-8") as fh:
            head = "".join(next(fh, "") for _ in range(HEADER_SCAN_LINES))
    except (OSError, UnicodeDecodeError):
        return False
    if not head.strip():
        return True  # empty file: nothing to license
    return SPDX_TOKEN in head


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path(args[0]) if args else Path(__file__).resolve().parent.parent

    missing = [p for p in _iter_source_files(root) if not _has_header(p)]
    checked = sum(1 for _ in _iter_source_files(root))

    if missing:
        print(f"Missing '{SPDX_TOKEN}' header in {len(missing)} file(s):")
        for path in missing:
            print(f"  {path.relative_to(root)}")
        return 1

    print(f"License headers OK ({checked} source file(s) checked).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
