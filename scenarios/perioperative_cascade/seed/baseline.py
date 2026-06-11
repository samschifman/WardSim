# SPDX-License-Identifier: Apache-2.0
"""Cascade scenario baseline — disruption day plus padding.

June 8-19: normal OR operations bracket the disruption day (June 10).
June 10: 14 custom cases (13 elective + 1 emergency) with cascading
disruptions. Surrounding days use the standard schedule with no issues.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from fhir.resources.R4B.appointment import Appointment, AppointmentParticipant
from fhir.resources.R4B.careteam import CareTeam, CareTeamParticipant
from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.device import Device
from fhir.resources.R4B.devicedefinition import DeviceDefinition
from fhir.resources.R4B.encounter import Encounter
from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.identifier import Identifier
from fhir.resources.R4B.patient import Patient
from fhir.resources.R4B.procedure import Procedure as FHIRProcedure
from fhir.resources.R4B.reference import Reference
from knee_replacement.seed.hospital import build_hospital
from knee_replacement.seed.schedule import PROCEDURES, _generate_case_schedule
from knee_replacement.seed.staff import build_staff
from perioperative.seed.schedule_live import build_live_schedule
from wardsim_fhir.bundle_builder import TransactionBundleBuilder
from wardsim_fhir.tz import local_offset_str

SNOMED = "http://snomed.info/sct"
PARTICIPANT_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ParticipationType"
SERVICE_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/service-type"
CARE_COORDINATOR_CODE = "768820003"


def _ref(urn: str, display: str | None = None) -> Reference:
    return Reference(reference=urn, display=display)


def _snomed_cc(code: str, display: str) -> CodeableConcept:
    return CodeableConcept(
        coding=[Coding(system=SNOMED, code=code, display=display)],
        text=display,
    )


_pprf_type = CodeableConcept(
    coding=[Coding(system=PARTICIPANT_TYPE_SYSTEM, code="PPRF", display="primary performer")]
)
_sprf_type = CodeableConcept(
    coding=[Coding(system=PARTICIPANT_TYPE_SYSTEM, code="SPRF", display="secondary performer")]
)
_coord_role = CodeableConcept(
    coding=[Coding(system=SNOMED, code=CARE_COORDINATOR_CODE, display="Care coordinator")]
)


@dataclass
class CaseDef:
    """A single surgical case for the cascade scenario."""

    index: int
    or_key: str
    start_time: str
    procedure_key: str
    surgeon_key: str
    anesthesia_key: str
    circ_nurse_key: str
    scrub_tech_key: str
    patient_name: str
    patient_gender: str
    is_emergency: bool = False


CASES: list[CaseDef] = [
    CaseDef(0, "or_1", "07:30", "bowel_resection", "kowalski", "park", "johnson", "williams",
            "Robert Chen", "male"),
    CaseDef(1, "or_1", "11:30", "hernia_repair", "kowalski", "park", "johnson", "williams",
            "Patricia Adams", "female"),
    CaseDef(2, "or_2", "07:30", "tka", "vasquez", "park", "brown", "chen",
            "Leonard Young", "male"),
    CaseDef(3, "or_2", "11:30", "rotator_cuff", "vasquez", "park", "brown", "chen",
            "Maria Santos", "female"),
    CaseDef(4, "or_3", "07:30", "lap_chole", "patel", "park", "garcia", "murphy",
            "James Wilson", "male"),
    CaseDef(5, "or_3", "10:00", "appendectomy", "patel", "park", "garcia", "murphy",
            "Emily Taylor", "female"),
    CaseDef(6, "or_4", "07:30", "hysterectomy", "nakamura", "franklin", "lee", "murphy",
            "Diana Martinez", "female"),
    CaseDef(7, "or_4", "11:00", "ovarian_cyst", "nakamura", "franklin", "lee", "murphy",
            "Karen Lee", "female"),
    CaseDef(8, "or_4", "13:30", "dnc", "nakamura", "franklin", "lee", "murphy",
            "Sarah Johnson", "female"),
    CaseDef(9, "or_5", "07:30", "skin_lesion", "kowalski", "franklin", "davis", "nguyen",
            "Thomas Brown", "male"),
    CaseDef(10, "or_5", "09:00", "carpal_tunnel", "kowalski", "franklin", "davis", "nguyen",
             "Lisa Anderson", "female"),
    CaseDef(11, "or_5", "10:30", "ganglion", "kowalski", "franklin", "davis", "nguyen",
             "Michael Davis", "male"),
    CaseDef(12, "or_5", "12:00", "skin_lesion", "kowalski", "franklin", "davis", "nguyen",
             "Jennifer White", "female"),
    CaseDef(13, "or_4", "08:30", "emerg_appy", "patel", "franklin", "lee", "murphy",
             "Carlos Rivera", "male", is_emergency=True),
]

DATE = "2026-06-10"
CHARGE_NURSE_KEY = "okafor"
DISRUPTION_CASE_COUNT = len(CASES)
PADDING_START = "2026-06-08"
PADDING_END = "2026-06-19"


def build_baseline_bundle() -> tuple:  # type: ignore[type-arg]
    """Build the cascade scenario baseline transaction bundle."""
    bb = TransactionBundleBuilder()
    tz = local_offset_str()

    infra = build_hospital(bb)
    roster = build_staff(bb, infra)

    cn_info = roster.get(CHARGE_NURSE_KEY)

    for case in CASES:
        proc = PROCEDURES[case.procedure_key]
        first, last = case.patient_name.rsplit(" ", 1)

        patient = Patient(
            name=[HumanName(family=last, given=[first])],
            gender=case.patient_gender,
            birthDate=f"{1960 + case.index * 3}-{(case.index % 12) + 1:02d}-15",
            identifier=[Identifier(
                system="http://hospital.example.org/mrn",
                value=f"MRN-2026-{20000 + case.index:05d}",
            )],
        )
        patient_urn = bb.add(patient, label=f"patient_case_{case.index}")
        patient_display = case.patient_name

        or_urn = infra.or_urns[case.or_key]
        or_name = f"OR Suite {case.or_key[-1]}"

        surgeon_info = roster.get(case.surgeon_key)
        anesth_info = roster.get(case.anesthesia_key)
        circ_info = roster.get(case.circ_nurse_key)
        scrub_info = roster.get(case.scrub_tech_key)

        start_dt = f"{DATE}T{case.start_time}:00{tz}"
        duration_min = int(proc.duration_h * 60)
        from datetime import datetime

        start_parsed = datetime.fromisoformat(start_dt)
        end_parsed = start_parsed + timedelta(minutes=duration_min)
        end_dt = end_parsed.strftime(f"%Y-%m-%dT%H:%M:%S{tz}")

        appt_status = "waitlist" if case.is_emergency else "booked"
        appt_kwargs: dict = {
            "status": appt_status,
            "serviceType": [CodeableConcept(
                coding=[Coding(
                    system=SERVICE_TYPE_SYSTEM,
                    code="221", display="Surgery - General",
                )],
                text=proc.name,
            )],
            "participant": [
                AppointmentParticipant(
                    actor=_ref(patient_urn, patient_display),
                    required="required", status="accepted",
                ),
                AppointmentParticipant(
                    actor=_ref(or_urn, or_name),
                    required="required", status="accepted",
                ),
                AppointmentParticipant(
                    actor=_ref(surgeon_info.role_urn, surgeon_info.display_name),
                    required="required", status="accepted", type=[_pprf_type],
                ),
                AppointmentParticipant(
                    actor=_ref(anesth_info.role_urn, anesth_info.display_name),
                    required="required", status="accepted", type=[_sprf_type],
                ),
                AppointmentParticipant(
                    actor=_ref(circ_info.role_urn, circ_info.display_name),
                    required="required", status="accepted",
                ),
                AppointmentParticipant(
                    actor=_ref(scrub_info.role_urn, scrub_info.display_name),
                    required="required", status="accepted",
                ),
            ],
        }
        if True:
            appt_kwargs["start"] = start_dt
            appt_kwargs["end"] = end_dt

        bb.add(Appointment(**appt_kwargs), label=f"appointment_case_{case.index}")

        enc_status = "planned"
        encounter = Encounter(
            status=enc_status,
            class_fhir=Coding(
                system="http://terminology.hl7.org/CodeSystem/v3-ActCode",
                code="EMER" if case.is_emergency else "IMP",
                display="emergency" if case.is_emergency else "inpatient encounter",
            ),
            type=[_snomed_cc(proc.snomed_code, proc.snomed_display)],
            subject=_ref(patient_urn, patient_display),
            participant=[{
                "individual": _ref(surgeon_info.role_urn, surgeon_info.display_name).dict(),
                "type": [{"coding": [{"system": PARTICIPANT_TYPE_SYSTEM, "code": "PPRF",
                                      "display": "primary performer"}]}],
            }],
            location=[{"location": _ref(or_urn, or_name).dict(), "status": "planned"}],
            period={"start": start_dt, "end": end_dt},
        )
        bb.add(encounter, label=f"encounter_case_{case.index}")

        procedure = FHIRProcedure(
            status="preparation",
            code=_snomed_cc(proc.snomed_code, proc.snomed_display),
            subject=_ref(patient_urn, patient_display),
            performedPeriod={"start": start_dt, "end": end_dt},
        )
        bb.add(procedure, label=f"procedure_case_{case.index}")

        care_team = CareTeam(
            status="active",
            name=f"Surgical Team — {proc.name} ({patient_display})",
            subject=_ref(patient_urn, patient_display),
            participant=[
                CareTeamParticipant(role=[_coord_role],
                                    member=_ref(cn_info.role_urn, cn_info.display_name)),
                CareTeamParticipant(role=[_pprf_type],
                                    member=_ref(surgeon_info.role_urn, surgeon_info.display_name)),
                CareTeamParticipant(role=[_sprf_type],
                                    member=_ref(anesth_info.role_urn, anesth_info.display_name)),
                CareTeamParticipant(member=_ref(circ_info.role_urn, circ_info.display_name)),
                CareTeamParticipant(member=_ref(scrub_info.role_urn, scrub_info.display_name)),
            ],
        )
        bb.add(care_team, label=f"careteam_case_{case.index}")

    _snomed_morc = Coding(
        system=SNOMED, code="465166004", display="Tissue morcellation system",
    )
    device_def = DeviceDefinition(
        type=CodeableConcept(coding=[_snomed_morc]),
        manufacturerString="OrthoTech Implants Inc.",
        modelNumber="MorcSafe-360",
        deviceName=[{"name": "MorcSafe-360 Contained Morcellation System",
                      "type": "manufacturer-name"}],
    )
    device_def_urn = bb.add(device_def, label="hip_device_def")
    device = Device(
        status="active",
        type=CodeableConcept(coding=[_snomed_morc], text="Tissue morcellation system"),
        definition=_ref(device_def_urn),
        location=_ref(infra.or_urns["or_4"]),
        owner=_ref(infra.vendor_org_urn),
        note=[{"text": "Loaner morcellation system; requires 6.5h sterilization "
               "lead time for reusable components"}],
    )
    bb.add(device, label="hip_device")

    padding_cases = _generate_case_schedule()
    padding_filtered = [
        c for c in padding_cases
        if (PADDING_START <= c.date <= PADDING_END) and c.date != DATE
    ]
    build_live_schedule(bb, infra, roster, padding_filtered, index_offset=DISRUPTION_CASE_COUNT)

    return bb.build(), bb.labels
