# SPDX-License-Identifier: Apache-2.0
"""The simulator's build identity (part 3, H61): its version and a digest of its source.

Two runs are the same experiment only if the same simulator made them. A release number alone
does not say so during development, and a commit says nothing of uncommitted changes, so the
build is the version and a digest of every Python source file of the packages that make a run.
"""

from __future__ import annotations

import hashlib
import importlib
from functools import cache
from pathlib import Path

from wardsim_contracts import __version__

#: The packages whose code decides what happens in a run.
SIMULATOR_PACKAGES = (
    "wardsim_kernel",
    "wardsim_world",
    "wardsim_plugins",
    "wardsim_content",
    "wardsim_record",
    "wardsim_engine",
)


@cache
def build_identity() -> str:
    """``<version>+<first 16 hex of the source digest>``."""
    h = hashlib.sha256()
    for name in SIMULATOR_PACKAGES:
        module = importlib.import_module(name)
        root = Path(str(module.__file__)).parent
        for path in sorted(root.rglob("*.py")):
            if "tests" in path.relative_to(root).parts:
                continue
            h.update(f"{name}/{path.relative_to(root).as_posix()}".encode())
            h.update(b"\0")
            h.update(path.read_bytes())
            h.update(b"\0")
    return f"{__version__}+{h.hexdigest()[:16]}"
