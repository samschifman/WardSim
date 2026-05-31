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

from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.device import Device
from fhir.resources.R4B.devicedefinition import DeviceDefinition
from fhir.resources.R4B.reference import Reference
from knee_replacement.seed.clinical import build_clinical_data
from knee_replacement.seed.hospital import build_hospital
from knee_replacement.seed.schedule import _generate_case_schedule
from knee_replacement.seed.staff import build_staff
from wardsim_fhir.bundle_builder import TransactionBundleBuilder

from .schedule_live import build_live_schedule

SNOMED = "http://snomed.info/sct"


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

    # -- TKA loaner device (for vendor-rep-delay cancellation storyline) -------
    _snomed = Coding(system=SNOMED, code="109228008", display="Knee joint prosthesis")
    device_def = DeviceDefinition(
        type=CodeableConcept(coding=[_snomed]),
        manufacturerString="OrthoTech Implants Inc.",
        modelNumber="KneeFlex-Pro 3000",
        deviceName=[{"name": "KneeFlex-Pro 3000 Total Knee System", "type": "manufacturer-name"}],
    )
    device_def_urn = bb.add(device_def, label="tka_device_def")
    device = Device(
        status="active",
        type=CodeableConcept(coding=[_snomed], text="Knee joint prosthesis"),
        definition=Reference(reference=device_def_urn),
        location=Reference(reference=infra.or_urns["or_2"]),
        owner=Reference(reference=infra.vendor_org_urn),
        note=[{"text": "Loaner set with sizes 3-7; requires 6.5h sterilization lead time"}],
    )
    bb.add(device, label="tka_device")

    return bb.build(), bb.labels
