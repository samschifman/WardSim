# SPDX-License-Identifier: Apache-2.0
"""Hospital infrastructure — ORs, organizations, support locations, services.

Builds the Riverside Medical Center facility model: 5 ORs, vendor org,
support locations (pre-op, PACU, recovery, SPD), and healthcare services.
"""

from __future__ import annotations

from dataclasses import dataclass

from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.contactpoint import ContactPoint
from fhir.resources.R4B.healthcareservice import HealthcareService
from fhir.resources.R4B.location import Location
from fhir.resources.R4B.organization import Organization
from fhir.resources.R4B.reference import Reference
from wardsim_fhir.bundle_builder import TransactionBundleBuilder
from wardsim_fhir.extensions import OR_AVAILABLE, or_status_coding, or_status_since_extension
from wardsim_fhir.tz import local_offset_str

SNOMED = "http://snomed.info/sct"
ROLE_CODE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-RoleCode"
SERVICE_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/service-type"
ORG_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/organization-type"
PHYS_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/location-physical-type"


def _ref(urn: str, display: str | None = None) -> Reference:
    return Reference(reference=urn, display=display)


def _snomed(code: str, display: str) -> Coding:
    return Coding(system=SNOMED, code=code, display=display)


def _cc(coding: Coding, text: str | None = None) -> CodeableConcept:
    return CodeableConcept(coding=[coding], text=text or coding.display)


_PHYS_ROOM = CodeableConcept(coding=[Coding(system=PHYS_TYPE_SYSTEM, code="ro", display="Room")])
_PHYS_WARD = CodeableConcept(coding=[Coding(system=PHYS_TYPE_SYSTEM, code="wa", display="Ward")])


@dataclass
class HospitalInfra:
    """URNs for all hospital infrastructure resources."""

    hospital_org_urn: str
    vendor_org_urn: str
    or_urns: dict[str, str]
    preop_location_urn: str
    pacu_location_urn: str
    recovery_location_urn: str
    spd_location_urn: str
    ortho_service_urn: str
    general_service_urn: str
    obgyn_service_urn: str
    trauma_service_urn: str


def build_hospital(bb: TransactionBundleBuilder) -> HospitalInfra:
    """Build all hospital infrastructure resources.

    Returns a ``HospitalInfra`` with URNs for cross-referencing.
    """
    # -- Organizations ---------------------------------------------------------
    hospital_org = Organization(
        name="Riverside Medical Center",
        type=[
            CodeableConcept(
                coding=[Coding(system=ORG_TYPE_SYSTEM, code="prov", display="Healthcare Provider")],
            )
        ],
        telecom=[ContactPoint(system="phone", value="555-0100")],
    )
    hospital_org_urn = bb.add(hospital_org, label="hospital_org")

    vendor_org = Organization(
        name="OrthoTech Implants Inc.",
        type=[
            CodeableConcept(
                coding=[Coding(system=ORG_TYPE_SYSTEM, code="other", display="Other")],
                text="Medical device manufacturer",
            )
        ],
        telecom=[ContactPoint(system="phone", value="800-555-KNEE")],
    )
    vendor_org_urn = bb.add(vendor_org, label="vendor_org")

    # -- Operating Rooms -------------------------------------------------------
    or_type = CodeableConcept(
        coding=[Coding(system=ROLE_CODE_SYSTEM, code="OR", display="Operating Room")]
    )

    or_names = {
        "or_1": "OR Suite 1",
        "or_2": "OR Suite 2",
        "or_3": "OR Suite 3",
        "or_4": "OR Suite 4",
        "or_5": "OR Suite 5",
    }
    or_urns: dict[str, str] = {}

    for key, name in or_names.items():
        or_loc = Location(
            name=name,
            mode="instance",
            type=[or_type],
            physicalType=_PHYS_ROOM,
            status="active",
            managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
            operationalStatus=Coding(**or_status_coding(OR_AVAILABLE)),
            extension=[or_status_since_extension(f"2026-06-01T06:00:00{local_offset_str()}")],
        )
        or_urns[key] = bb.add(or_loc, label=key)

    # -- Support Locations -----------------------------------------------------
    preop_location = Location(
        name="Pre-Op Holding",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[Coding(system=ROLE_CODE_SYSTEM, code="PEDU", display="Pediatric unit")],
                text="Pre-Operative Holding Area",
            )
        ],
        physicalType=_PHYS_ROOM,
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
    )
    preop_urn = bb.add(preop_location, label="preop_location")

    pacu_location = Location(
        name="PACU",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[Coding(system=ROLE_CODE_SYSTEM, code="ICU", display="Intensive care unit")],
                text="Post-Anesthesia Care Unit",
            )
        ],
        physicalType=_PHYS_ROOM,
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
    )
    pacu_urn = bb.add(pacu_location, label="pacu_location")

    recovery_location = Location(
        name="Recovery Ward",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[Coding(system=ROLE_CODE_SYSTEM, code="HU", display="Hospital unit")],
                text="Post-Surgical Recovery Ward",
            )
        ],
        physicalType=_PHYS_WARD,
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
    )
    recovery_urn = bb.add(recovery_location, label="recovery_location")

    spd_location = Location(
        name="Sterile Processing",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[Coding(system=ROLE_CODE_SYSTEM, code="HU", display="Hospital unit")],
                text="Sterile Processing Department",
            )
        ],
        physicalType=_PHYS_ROOM,
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
    )
    spd_urn = bb.add(spd_location, label="spd_location")

    # -- Healthcare Services ---------------------------------------------------
    # Verified: SNOMED 394801008 "Trauma and orthopaedics" (active)
    ortho_service = HealthcareService(
        name="Orthopedic Surgery Service",
        type=[
            CodeableConcept(
                coding=[
                    Coding(system=SERVICE_TYPE_SYSTEM, code="221", display="Surgery - General")
                ],
                text="Orthopedic surgery",
            )
        ],
        active=True,
        location=[_ref(or_urns["or_2"], "OR Suite 2")],
        specialty=[_cc(_snomed("394801008", "Trauma and orthopaedics"))],
    )
    ortho_service_urn = bb.add(ortho_service, label="ortho_service")

    # Verified: SNOMED 394609007 "General surgery" (active)
    general_service = HealthcareService(
        name="General Surgery Service",
        type=[
            CodeableConcept(
                coding=[
                    Coding(system=SERVICE_TYPE_SYSTEM, code="221", display="Surgery - General")
                ],
                text="General surgery",
            )
        ],
        active=True,
        location=[_ref(or_urns["or_1"], "OR Suite 1"), _ref(or_urns["or_3"], "OR Suite 3")],
        specialty=[_cc(_snomed("394609007", "General surgery"))],
    )
    general_service_urn = bb.add(general_service, label="general_service")

    # Verified: SNOMED 394586005 "Gynaecology" (active)
    obgyn_service = HealthcareService(
        name="OB/GYN Surgery Service",
        type=[
            CodeableConcept(
                coding=[
                    Coding(system=SERVICE_TYPE_SYSTEM, code="221", display="Surgery - General")
                ],
                text="OB/GYN surgery",
            )
        ],
        active=True,
        location=[_ref(or_urns["or_4"], "OR Suite 4")],
        specialty=[_cc(_snomed("394586005", "Gynaecology"))],
    )
    obgyn_service_urn = bb.add(obgyn_service, label="obgyn_service")

    trauma_service = HealthcareService(
        name="Trauma Surgery Service",
        type=[
            CodeableConcept(
                coding=[
                    Coding(system=SERVICE_TYPE_SYSTEM, code="221", display="Surgery - General")
                ],
                text="Trauma surgery",
            )
        ],
        active=True,
        location=[_ref(or_urns["or_5"], "OR Suite 5"), _ref(or_urns["or_3"], "OR Suite 3")],
        specialty=[_cc(_snomed("394609007", "General surgery"))],
    )
    trauma_service_urn = bb.add(trauma_service, label="trauma_service")

    return HospitalInfra(
        hospital_org_urn=hospital_org_urn,
        vendor_org_urn=vendor_org_urn,
        or_urns=or_urns,
        preop_location_urn=preop_urn,
        pacu_location_urn=pacu_urn,
        recovery_location_urn=recovery_urn,
        spd_location_urn=spd_urn,
        ortho_service_urn=ortho_service_urn,
        general_service_urn=general_service_urn,
        obgyn_service_urn=obgyn_service_urn,
        trauma_service_urn=trauma_service_urn,
    )
