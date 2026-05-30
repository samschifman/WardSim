# SPDX-License-Identifier: Apache-2.0
"""Staff roster — practitioners, roles, and base schedules.

Builds ~26 named practitioners covering all OR roles at Riverside Medical
Center. Each gets a Practitioner, PractitionerRole, and one Schedule (4-week
planning horizon). Shift Slots are created by the schedule module.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.practitioner import Practitioner
from fhir.resources.R4B.practitionerrole import PractitionerRole
from fhir.resources.R4B.reference import Reference
from fhir.resources.R4B.schedule import Schedule
from wardsim_fhir.bundle_builder import TransactionBundleBuilder
from wardsim_fhir.tz import local_offset_str

from .hospital import HospitalInfra

SNOMED = "http://snomed.info/sct"
PRACTITIONER_ROLE_SYSTEM = "http://terminology.hl7.org/CodeSystem/practitioner-role"


def _planning_horizon() -> dict[str, str]:
    tz = local_offset_str()
    return {
        "start": f"2026-06-01T00:00:00{tz}",
        "end": f"2026-06-30T00:00:00{tz}",
    }


def _ref(urn: str, display: str | None = None) -> Reference:
    return Reference(reference=urn, display=display)


def _snomed(code: str, display: str) -> Coding:
    return Coding(system=SNOMED, code=code, display=display)


def _cc(coding: Coding, text: str | None = None) -> CodeableConcept:
    return CodeableConcept(coding=[coding], text=text or coding.display)


@dataclass
class StaffInfo:
    """References for a single staff member."""

    practitioner_urn: str
    role_urn: str
    schedule_urn: str
    display_name: str


@dataclass
class StaffRoster:
    """Complete staff roster with URNs for cross-referencing."""

    staff: dict[str, StaffInfo] = field(default_factory=dict)

    def get(self, key: str) -> StaffInfo:
        return self.staff[key]


def _build_practitioner(
    bb: TransactionBundleBuilder,
    key: str,
    family: str,
    given: list[str],
    prefix: list[str] | None,
    role_code: str,
    role_display: str,
    role_text: str | None,
    specialty_coding: Coding | None,
    location_urns: list[str],
    location_displays: list[str],
    service_urn: str | None,
    org_urn: str | None,
    infra: HospitalInfra,
) -> StaffInfo:
    """Build Practitioner + PractitionerRole + Schedule for one staff member."""
    display_name = " ".join((prefix or []) + given + [family])

    practitioner = Practitioner(
        name=[HumanName(family=family, given=given, prefix=prefix)],
        active=True,
    )
    pract_urn = bb.add(practitioner, label=key)

    role_codes = [
        CodeableConcept(
            coding=[
                Coding(
                    system=PRACTITIONER_ROLE_SYSTEM,
                    code=role_code,
                    display=role_display,
                )
            ],
            text=role_text,
        )
    ]

    role_kwargs: dict = {
        "practitioner": _ref(pract_urn, display_name),
        "code": role_codes,
        "active": True,
    }

    if specialty_coding:
        role_kwargs["specialty"] = [_cc(specialty_coding)]
    if location_urns:
        role_kwargs["location"] = [
            _ref(u, d) for u, d in zip(location_urns, location_displays, strict=True)
        ]
    if service_urn:
        role_kwargs["healthcareService"] = [_ref(service_urn)]
    if org_urn:
        role_kwargs["organization"] = _ref(org_urn)

    role = PractitionerRole(**role_kwargs)
    role_urn = bb.add(role, label=f"{key}_role")

    schedule = Schedule(
        active=True,
        actor=[_ref(role_urn, display_name)],
        planningHorizon=_planning_horizon(),
    )
    sched_urn = bb.add(schedule, label=f"{key}_schedule")

    return StaffInfo(
        practitioner_urn=pract_urn,
        role_urn=role_urn,
        schedule_urn=sched_urn,
        display_name=display_name,
    )


def build_staff(bb: TransactionBundleBuilder, infra: HospitalInfra) -> StaffRoster:
    """Build all staff members and return a StaffRoster."""
    roster = StaffRoster()

    or2 = [infra.or_urns["or_2"]]
    or2_d = ["OR Suite 2"]
    or1 = [infra.or_urns["or_1"]]
    or1_d = ["OR Suite 1"]
    or4 = [infra.or_urns["or_4"]]
    or4_d = ["OR Suite 4"]
    or5 = [infra.or_urns["or_5"]]
    or5_d = ["OR Suite 5"]
    or3 = [infra.or_urns["or_3"]]
    or3_d = ["OR Suite 3"]
    or13 = [infra.or_urns["or_1"], infra.or_urns["or_3"]]
    or13_d = ["OR Suite 1", "OR Suite 3"]
    or53 = [infra.or_urns["or_5"], infra.or_urns["or_3"]]
    or53_d = ["OR Suite 5", "OR Suite 3"]

    # -- Surgeons --------------------------------------------------------------

    # Verified: SNOMED 394801008 "Trauma and orthopaedics" (active)
    roster.staff["vasquez"] = _build_practitioner(
        bb,
        "vasquez",
        "Vasquez",
        ["Elena"],
        ["Dr."],
        "doctor",
        "Doctor",
        None,
        _snomed("394801008", "Trauma and orthopaedics"),
        or2,
        or2_d,
        infra.ortho_service_urn,
        None,
        infra,
    )

    # Verified: SNOMED 394609007 "General surgery" (active)
    roster.staff["patel"] = _build_practitioner(
        bb,
        "patel",
        "Patel",
        ["Ravi"],
        ["Dr."],
        "doctor",
        "Doctor",
        None,
        _snomed("394609007", "General surgery"),
        or1,
        or1_d,
        infra.general_service_urn,
        None,
        infra,
    )

    # Verified: SNOMED 394586005 "Gynaecology" (active)
    roster.staff["nakamura"] = _build_practitioner(
        bb,
        "nakamura",
        "Nakamura",
        ["Yuki"],
        ["Dr."],
        "doctor",
        "Doctor",
        None,
        _snomed("394586005", "Gynaecology"),
        or4,
        or4_d,
        infra.obgyn_service_urn,
        None,
        infra,
    )

    roster.staff["kowalski"] = _build_practitioner(
        bb,
        "kowalski",
        "Kowalski",
        ["Adam"],
        ["Dr."],
        "doctor",
        "Doctor",
        "Trauma / General Surgeon",
        _snomed("394609007", "General surgery"),
        or53,
        or53_d,
        infra.trauma_service_urn,
        None,
        infra,
    )

    # -- Anesthesiologists / CRNAs ---------------------------------------------

    # Verified: SNOMED 394577000 "Anaesthetics" (active)
    roster.staff["park"] = _build_practitioner(
        bb,
        "park",
        "Park",
        ["Soo-Jin"],
        ["Dr."],
        "doctor",
        "Doctor",
        None,
        _snomed("394577000", "Anaesthetics"),
        or1 + or2 + or3,
        or1_d + or2_d + or3_d,
        None,
        None,
        infra,
    )

    roster.staff["franklin"] = _build_practitioner(
        bb,
        "franklin",
        "Franklin",
        ["Marcus"],
        ["Dr."],
        "doctor",
        "Doctor",
        None,
        _snomed("394577000", "Anaesthetics"),
        or4 + or5,
        or4_d + or5_d,
        None,
        None,
        infra,
    )

    roster.staff["torres"] = _build_practitioner(
        bb,
        "torres",
        "Torres",
        ["Lisa"],
        None,
        "nurse",
        "Nurse",
        "Certified Registered Nurse Anesthetist",
        _snomed("394577000", "Anaesthetics"),
        [],
        [],
        None,
        None,
        infra,
    )

    # -- Charge Nurses ---------------------------------------------------------

    roster.staff["okafor"] = _build_practitioner(
        bb,
        "okafor",
        "Okafor",
        ["James"],
        None,
        "nurse",
        "Nurse",
        "Charge Nurse / OR Coordinator",
        None,
        list(infra.or_urns.values()),
        ["OR Suite 1", "OR Suite 2", "OR Suite 3", "OR Suite 4", "OR Suite 5"],
        None,
        None,
        infra,
    )

    roster.staff["santos"] = _build_practitioner(
        bb,
        "santos",
        "Santos",
        ["Patricia"],
        None,
        "nurse",
        "Nurse",
        "Charge Nurse / OR Coordinator",
        None,
        list(infra.or_urns.values()),
        ["OR Suite 1", "OR Suite 2", "OR Suite 3", "OR Suite 4", "OR Suite 5"],
        None,
        None,
        infra,
    )

    # -- Scrub Techs -----------------------------------------------------------

    roster.staff["chen"] = _build_practitioner(
        bb,
        "chen",
        "Chen",
        ["Wei"],
        None,
        "nurse",
        "Nurse",
        "Scrub Technician",
        None,
        or2,
        or2_d,
        None,
        None,
        infra,
    )

    roster.staff["williams"] = _build_practitioner(
        bb,
        "williams",
        "Williams",
        ["Keisha"],
        None,
        "nurse",
        "Nurse",
        "Scrub Technician",
        None,
        or1,
        or1_d,
        None,
        None,
        infra,
    )

    roster.staff["murphy"] = _build_practitioner(
        bb,
        "murphy",
        "Murphy",
        ["Sean"],
        None,
        "nurse",
        "Nurse",
        "Scrub Technician",
        None,
        or3 + or4,
        or3_d + or4_d,
        None,
        None,
        infra,
    )

    roster.staff["nguyen"] = _build_practitioner(
        bb,
        "nguyen",
        "Nguyen",
        ["Trang"],
        None,
        "nurse",
        "Nurse",
        "Scrub Technician",
        None,
        or5,
        or5_d,
        None,
        None,
        infra,
    )

    # -- Circulating Nurses (RN) -----------------------------------------------

    roster.staff["johnson"] = _build_practitioner(
        bb,
        "johnson",
        "Johnson",
        ["Danielle"],
        None,
        "nurse",
        "Nurse",
        "Circulating Nurse (RN)",
        None,
        or1,
        or1_d,
        None,
        None,
        infra,
    )

    roster.staff["brown"] = _build_practitioner(
        bb,
        "brown",
        "Brown",
        ["Marcus"],
        None,
        "nurse",
        "Nurse",
        "Circulating Nurse (RN)",
        None,
        or2,
        or2_d,
        None,
        None,
        infra,
    )

    roster.staff["garcia"] = _build_practitioner(
        bb,
        "garcia",
        "Garcia",
        ["Sofia"],
        None,
        "nurse",
        "Nurse",
        "Circulating Nurse (RN)",
        None,
        or3,
        or3_d,
        None,
        None,
        infra,
    )

    roster.staff["lee"] = _build_practitioner(
        bb,
        "lee",
        "Lee",
        ["Hannah"],
        None,
        "nurse",
        "Nurse",
        "Circulating Nurse (RN)",
        None,
        or4,
        or4_d,
        None,
        None,
        infra,
    )

    roster.staff["davis"] = _build_practitioner(
        bb,
        "davis",
        "Davis",
        ["Robert"],
        None,
        "nurse",
        "Nurse",
        "Circulating Nurse (RN)",
        None,
        or5,
        or5_d,
        None,
        None,
        infra,
    )

    roster.staff["kim"] = _build_practitioner(
        bb,
        "kim",
        "Kim",
        ["Jenny"],
        None,
        "nurse",
        "Nurse",
        "Circulating Nurse (RN) — Float",
        None,
        [],
        [],
        None,
        None,
        infra,
    )

    # -- SPD Technicians -------------------------------------------------------

    roster.staff["rivera"] = _build_practitioner(
        bb,
        "rivera",
        "Rivera",
        ["Maria"],
        None,
        "nurse",
        "Nurse",
        "Sterile Processing Department Technician",
        None,
        [],
        [],
        None,
        None,
        infra,
    )

    roster.staff["jackson"] = _build_practitioner(
        bb,
        "jackson",
        "Jackson",
        ["Tyrone"],
        None,
        "nurse",
        "Nurse",
        "Sterile Processing Department Technician",
        None,
        [],
        [],
        None,
        None,
        infra,
    )

    # -- Vendor Reps (external) ------------------------------------------------

    roster.staff["mitchell"] = _build_practitioner(
        bb,
        "mitchell",
        "Mitchell",
        ["David"],
        None,
        "nurse",
        "Nurse",
        "Vendor Representative / Device Specialist",
        None,
        [],
        [],
        None,
        infra.vendor_org_urn,
        infra,
    )

    roster.staff["cooper"] = _build_practitioner(
        bb,
        "cooper",
        "Cooper",
        ["Sarah"],
        None,
        "nurse",
        "Nurse",
        "Vendor Representative / Device Specialist (Alternate)",
        None,
        [],
        [],
        None,
        infra.vendor_org_urn,
        infra,
    )

    # -- Surgical PA -----------------------------------------------------------

    roster.staff["morales"] = _build_practitioner(
        bb,
        "morales",
        "Morales",
        ["Carmen"],
        ["Dr."],
        "doctor",
        "Doctor",
        "Surgical Physician Assistant",
        _snomed("394609007", "General surgery"),
        or13,
        or13_d,
        infra.general_service_urn,
        None,
        infra,
    )

    # -- Pre-Op / PACU Nurses --------------------------------------------------

    roster.staff["thompson_rn"] = _build_practitioner(
        bb,
        "thompson_rn",
        "Thompson",
        ["Beth"],
        None,
        "nurse",
        "Nurse",
        "Pre-Op Holding RN",
        None,
        [infra.preop_location_urn],
        ["Pre-Op Holding"],
        None,
        None,
        infra,
    )

    roster.staff["wright"] = _build_practitioner(
        bb,
        "wright",
        "Wright",
        ["Angela"],
        None,
        "nurse",
        "Nurse",
        "PACU RN",
        None,
        [infra.pacu_location_urn],
        ["PACU"],
        None,
        None,
        infra,
    )

    return roster
