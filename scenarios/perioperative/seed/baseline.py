# SPDX-License-Identifier: Apache-2.0
"""Perioperative scenario baseline FHIR bundle.

Builds a transaction bundle containing all resources for the Riverside Medical
Center 4-week OR schedule with ALL cases in pending state — every appointment
booked, every encounter planned, every procedure in preparation.  Reuses the
knee_replacement hospital infrastructure, staff roster, and clinical data but
replaces the schedule builder with one that produces live (un-completed)
resources suitable for full simulation.
"""

from __future__ import annotations

from knee_replacement.seed.clinical import build_clinical_data
from knee_replacement.seed.hospital import build_hospital
from knee_replacement.seed.schedule import _generate_case_schedule
from knee_replacement.seed.staff import build_staff
from wardsim_fhir.bundle_builder import TransactionBundleBuilder

from .schedule_live import build_live_schedule


def build_baseline_bundle() -> tuple:  # type: ignore[type-arg]
    """Build the perioperative scenario baseline transaction bundle.

    Returns ``(bundle, labels)`` where *labels* maps label names to
    ``urn:uuid:...`` strings for cross-referencing by the effect engine.
    """
    bb = TransactionBundleBuilder()

    infra = build_hospital(bb)
    roster = build_staff(bb, infra)

    cases = _generate_case_schedule()
    live_cases = build_live_schedule(bb, infra, roster, cases)

    build_clinical_data(bb, live_cases)

    return bb.build(), bb.labels
