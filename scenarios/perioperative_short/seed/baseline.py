# SPDX-License-Identifier: Apache-2.0
"""Perioperative short scenario baseline FHIR bundle.

Builds a transaction bundle for a 2.5-week OR schedule (June 8-26) with
the same hospital infrastructure as the full perioperative scenario.
The disruption storyline is a nurse sick call — no device resources needed.
"""

from __future__ import annotations

from knee_replacement.seed.clinical import build_clinical_data
from knee_replacement.seed.hospital import build_hospital
from knee_replacement.seed.staff import build_staff
from perioperative.seed.schedule_live import build_live_schedule
from wardsim_fhir.bundle_builder import TransactionBundleBuilder

from .schedule_short import _generate_short_schedule


def build_baseline_bundle() -> tuple:  # type: ignore[type-arg]
    """Build the short perioperative scenario baseline transaction bundle.

    Returns ``(bundle, labels)`` where *labels* maps label names to
    ``urn:uuid:...`` strings for cross-referencing by the effect engine.
    """
    bb = TransactionBundleBuilder()

    infra = build_hospital(bb)
    roster = build_staff(bb, infra)

    cases = _generate_short_schedule()
    live_cases = build_live_schedule(bb, infra, roster, cases)

    build_clinical_data(bb, live_cases)

    return bb.build(), bb.labels
