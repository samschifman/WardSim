# SPDX-License-Identifier: Apache-2.0
"""Content (ARCHITECTURE §7): schemas, loading and validation for the shared vocabularies, the
hospital, population and behaviour packages, and the run manifest.

It knows the *form* content takes and no particular hospital.
"""

from wardsim_content.loader import (
    ContentError,
    ContentLibrary,
    Package,
    Problem,
    calling_rules_of,
    check_package,
    check_run,
    check_together,
    content_hash,
    layout_of,
    load_package,
)
from wardsim_content.resolve import resolve_parameters
from wardsim_content.schema import PackageKind, RunManifest

__all__ = [
    "ContentError",
    "ContentLibrary",
    "Package",
    "PackageKind",
    "Problem",
    "RunManifest",
    "check_package",
    "check_run",
    "check_together",
    "content_hash",
    "calling_rules_of",
    "layout_of",
    "load_package",
    "resolve_parameters",
]
