#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check that the documentation's links resolve (decision 394; out of pytest since the test
clean-up, decision 6, so a broken link fails in seconds, in a job of its own).

Every relative link in a tracked markdown file must name a tracked file or folder, and every
backticked ``docs/...`` path in one must too. Only what git tracks counts, so the check reads the
same on a laptop as in CI. Records of their time may name a path since deleted or not yet made:
the history (``docs/history/``), the changelog, ``DECISIONS.md``, ``ASSUMPTIONS.md``, the backlog
(``CHANGES_NEEDED.md``) and the findings (``docs/findings/``); their relative links must still
resolve.

Usage::

    python3 scripts/check_doc_links.py [root]

Exits 0 if every link and path resolves, else 1 (printing the offenders). Run via
``make check-links``; also wired into CI.
"""

from __future__ import annotations

import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

#: Markdown whose backticked paths are a record of their time, not a promise.
RECORDS = (
    "CHANGELOG.md",
    "docs/history/",
    "docs/DECISIONS.md",
    "docs/ASSUMPTIONS.md",
    "docs/CHANGES_NEEDED.md",
    "docs/findings/",
)

FENCE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)
CODE_SPAN = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"!?\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
DOCS_PATH = re.compile(r"`(docs/[^`\s]*)`")


def tracked(root: Path) -> tuple[list[str], set[str]]:
    """The tracked markdown files, and every tracked path and folder."""
    out = subprocess.run(
        ["git", "ls-files", "--cached"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    present = {f for f in out if (root / f).exists()}
    folders = {posixpath.dirname(f) for f in present}
    for folder in list(folders):
        while folder:
            folder = posixpath.dirname(folder)
            folders.add(folder)
    markdown = sorted(f for f in present if f.endswith(".md"))
    return markdown, present | folders


def _exists(path: str, known: set[str]) -> bool:
    return posixpath.normpath(path).rstrip("/") in known


def _relative_target(target: str) -> str | None:
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith(("#", "/", "<")):
        return None
    path = unquote(target.split("#", 1)[0].split("?", 1)[0])
    return path or None


def broken_links(root: Path, markdown: list[str], known: set[str]) -> list[str]:
    broken = []
    for name in markdown:
        text = FENCE.sub("", (root / name).read_text(encoding="utf-8"))
        text = CODE_SPAN.sub("", text)
        for target in LINK.findall(text):
            path = _relative_target(target)
            if path is None:
                continue
            if not _exists(posixpath.join(posixpath.dirname(name), path), known):
                broken.append(f"{name}: ({target})")
    return broken


def missing_paths(root: Path, markdown: list[str], known: set[str]) -> list[str]:
    broken = []
    for name in markdown:
        if name.startswith(RECORDS):
            continue
        text = (root / name).read_text(encoding="utf-8")
        for path in DOCS_PATH.findall(text):
            if any(c in path for c in "<>*{}$"):
                continue
            path = re.split(r"[#:]", path, maxsplit=1)[0].rstrip(".,;")
            if not _exists(path, known):
                broken.append(f"{name}: `{path}`")
    return broken


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1]
    markdown, known = tracked(root)
    links, paths = broken_links(root, markdown, known), missing_paths(root, markdown, known)
    for line in links:
        print(f"broken link: {line}")
    for line in paths:
        print(f"names nothing: {line}")
    if links or paths:
        return 1
    print(f"links: {len(markdown)} markdown files, every link and docs/ path resolves")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
