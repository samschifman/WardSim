# SPDX-License-Identifier: Apache-2.0
"""The documentation's links resolve (decision 394).

Every relative link in a tracked markdown file must name a file or folder in the repository, and
every backticked ``docs/...`` path in one must too. The history (``docs/history/``), the
changelog, ``DECISIONS.md`` and ``ASSUMPTIONS.md`` record what was true when they were written, so
a backticked path there may name a file since deleted; their relative links must still resolve.
"""

from __future__ import annotations

import posixpath
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]

#: Markdown whose backticked paths are a record of their time, not a promise.
RECORDS = ("CHANGELOG.md", "docs/history/", "docs/DECISIONS.md", "docs/ASSUMPTIONS.md")

FENCE = re.compile(r"^(```|~~~).*?^\1", re.MULTILINE | re.DOTALL)
CODE_SPAN = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"!?\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
DOCS_PATH = re.compile(r"`(docs/[^`\s]*)`")


def _tracked() -> tuple[list[str], set[str]]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    present = {f for f in out if (ROOT / f).exists()}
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


def test_every_relative_link_in_the_documentation_resolves() -> None:
    markdown, known = _tracked()
    broken = []
    for name in markdown:
        text = FENCE.sub("", (ROOT / name).read_text(encoding="utf-8"))
        text = CODE_SPAN.sub("", text)
        for target in LINK.findall(text):
            path = _relative_target(target)
            if path is None:
                continue
            if not _exists(posixpath.join(posixpath.dirname(name), path), known):
                broken.append(f"{name}: ({target})")
    assert broken == [], "broken links:\n" + "\n".join(broken)


def test_every_docs_path_named_in_the_documentation_exists() -> None:
    markdown, known = _tracked()
    broken = []
    for name in markdown:
        if name.startswith(RECORDS):
            continue
        text = (ROOT / name).read_text(encoding="utf-8")
        for path in DOCS_PATH.findall(text):
            if any(c in path for c in "<>*{}$"):
                continue
            path = re.split(r"[#:]", path, maxsplit=1)[0].rstrip(".,;")
            if not _exists(path, known):
                broken.append(f"{name}: `{path}`")
    assert broken == [], "paths that name nothing:\n" + "\n".join(broken)
