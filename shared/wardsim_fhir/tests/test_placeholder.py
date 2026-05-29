# SPDX-License-Identifier: Apache-2.0
"""Phase 0: the package is importable. FHIR client + terminology helper land in Phases 1–2."""

from __future__ import annotations

import wardsim_fhir


def test_package_importable() -> None:
    assert wardsim_fhir.__version__ == "0.1.0"
