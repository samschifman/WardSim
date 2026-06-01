# SPDX-License-Identifier: Apache-2.0
"""Perioperative short scenario baseline FHIR bundle.

Builds a transaction bundle for a 2.5-week OR schedule (June 8-26) with
the same hospital infrastructure as the full perioperative scenario.
Includes a TKA loaner device for the vendor-delay cancellation storyline.
"""

from __future__ import annotations

from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.device import Device
from fhir.resources.R4B.devicedefinition import DeviceDefinition
from fhir.resources.R4B.reference import Reference
from knee_replacement.seed.clinical import build_clinical_data
from knee_replacement.seed.hospital import build_hospital
from knee_replacement.seed.staff import build_staff
from perioperative.seed.schedule_live import build_live_schedule
from wardsim_fhir.bundle_builder import TransactionBundleBuilder

from .schedule_short import _generate_short_schedule

SNOMED = "http://snomed.info/sct"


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
