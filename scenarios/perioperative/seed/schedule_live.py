# SPDX-License-Identifier: Apache-2.0
"""Live schedule builder — all cases booked/planned with labeled resources.

Generates the same 4-week schedule as the knee_replacement scenario but with
all appointments ``booked``, all encounters ``planned``, and each case getting
a FHIR ``Procedure`` resource with ``status="preparation"``.  Every per-case
resource is labeled (``patient_case_{i}``, ``appointment_case_{i}``, etc.) so
the programmatic timeline can reference them via ``@label`` effects.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fhir.resources.R4B.appointment import Appointment, AppointmentParticipant
from fhir.resources.R4B.careteam import CareTeam, CareTeamParticipant
from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.encounter import Encounter
from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.identifier import Identifier
from fhir.resources.R4B.patient import Patient
from fhir.resources.R4B.procedure import Procedure as FHIRProcedure
from fhir.resources.R4B.reference import Reference
from fhir.resources.R4B.slot import Slot
from knee_replacement.seed.hospital import HospitalInfra
from knee_replacement.seed.schedule import (
    FIRST_NAMES_F,
    FIRST_NAMES_M,
    LAST_NAMES,
    PROCEDURES,
    CaseDef,
    PatientCaseInfo,
    _collect_active_staff_days,
    _shift_type_for_staff,
)
from knee_replacement.seed.staff import StaffRoster
from wardsim_fhir.bundle_builder import TransactionBundleBuilder
from wardsim_fhir.extensions import SHIFT_PRIMARY, shift_type_extension
from wardsim_fhir.tz import local_offset_str

SNOMED = "http://snomed.info/sct"
PARTICIPANT_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ParticipationType"
SERVICE_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/service-type"
CARE_COORDINATOR_CODE = "768820003"
CARE_COORDINATOR_DISPLAY = "Care coordinator"
SHIFT_TIMES = {
    "surgeon": ("07:00", "15:00"),
    "anesthesia": ("06:30", "16:00"),
    "nurse": ("06:00", "18:00"),
    "spd": ("06:00", "14:30"),
}
CHARGE_NURSE_ALTERNATION = ["okafor", "santos"]


@dataclass
class LiveCaseInfo(PatientCaseInfo):
    """Extended case info with label names for timeline generation."""

    patient_label: str = ""
    appointment_label: str = ""
    encounter_label: str = ""
    procedure_label: str = ""
    careteam_label: str = ""
    surgery_start: str = ""
    surgery_end: str = ""
    or_key: str = ""
    surgeon_key: str = ""


_pprf_type = CodeableConcept(
    coding=[Coding(system=PARTICIPANT_TYPE_SYSTEM, code="PPRF", display="primary performer")]
)
_sprf_type = CodeableConcept(
    coding=[Coding(system=PARTICIPANT_TYPE_SYSTEM, code="SPRF", display="secondary performer")]
)


def _ref(urn: str, display: str | None = None) -> Reference:
    return Reference(reference=urn, display=display)


def _snomed_cc(code: str, display: str) -> CodeableConcept:
    return CodeableConcept(
        coding=[Coding(system=SNOMED, code=code, display=display)],
        text=display,
    )


def build_live_schedule(
    bb: TransactionBundleBuilder,
    infra: HospitalInfra,
    roster: StaffRoster,
    cases: list[CaseDef],
    index_offset: int = 0,
) -> list[LiveCaseInfo]:
    """Generate all FHIR resources for the live schedule.

    Unlike ``build_schedule``, every appointment is ``booked``, every encounter
    is ``planned``, and each case gets a ``Procedure`` resource in
    ``preparation`` status.  All per-case resources are labeled for timeline
    reference.

    Returns ``LiveCaseInfo`` list for timeline generation and clinical data.
    """
    tz_suffix = local_offset_str()
    live_cases: list[LiveCaseInfo] = []

    name_idx_m = 0
    name_idx_f = 0
    last_name_idx = 0

    staff_days = _collect_active_staff_days(cases)

    all_weekdays: list[str] = []
    current = datetime(2026, 6, 1, tzinfo=UTC)
    end = datetime(2026, 9, 1, tzinfo=UTC)
    day_counter = 0
    while current < end:
        ds = current.strftime("%Y-%m-%d")
        if current.weekday() < 5:
            all_weekdays.append(ds)
            cn = CHARGE_NURSE_ALTERNATION[day_counter % 2]
            staff_days.setdefault(cn, set()).add(ds)
            day_counter += 1
            for support_key in ("rivera", "jackson", "thompson_rn", "wright"):
                staff_days.setdefault(support_key, set()).add(ds)
            for or_staff_key in (
                "johnson", "brown", "garcia", "lee", "davis", "kim",
                "williams", "chen", "murphy", "nguyen",
                "patel", "vasquez", "nakamura", "kowalski",
                "park", "franklin", "torres", "morales",
            ):
                staff_days.setdefault(or_staff_key, set()).add(ds)
        current += timedelta(days=1)

    for staff_key, days in sorted(staff_days.items()):
        if staff_key not in roster.staff:
            continue
        info = roster.get(staff_key)
        shift_cat = _shift_type_for_staff(staff_key)
        shift_start_time, shift_end_time = SHIFT_TIMES.get(shift_cat, ("06:00", "18:00"))

        for day in sorted(days):
            slot_start = f"{day}T{shift_start_time}:00{tz_suffix}"
            slot_end = f"{day}T{shift_end_time}:00{tz_suffix}"
            slot = Slot(
                schedule=_ref(info.schedule_urn),
                status="busy",
                start=slot_start,
                end=slot_end,
                extension=[shift_type_extension(SHIFT_PRIMARY)],
            )
            bb.add(slot)

    charge_nurse_by_date: dict[str, str] = {}
    current_cn = datetime(2026, 6, 1, tzinfo=UTC)
    cn_counter = 0
    while current_cn < datetime(2026, 9, 1, tzinfo=UTC):
        if current_cn.weekday() < 5:
            cn_key = CHARGE_NURSE_ALTERNATION[cn_counter % 2]
            charge_nurse_by_date[current_cn.strftime("%Y-%m-%d")] = cn_key
            cn_counter += 1
        current_cn += timedelta(days=1)

    for i, case in enumerate(cases):
        li = i + index_offset
        proc = PROCEDURES[case.procedure_key]

        if i % 2 == 0:
            first_name = FIRST_NAMES_F[name_idx_f % len(FIRST_NAMES_F)]
            gender = "female"
            name_idx_f += 1
        else:
            first_name = FIRST_NAMES_M[name_idx_m % len(FIRST_NAMES_M)]
            gender = "male"
            name_idx_m += 1

        last_name = LAST_NAMES[last_name_idx % len(LAST_NAMES)]
        last_name_idx += 1

        birth_year = 2026 - 30 - (i * 7 % 50)
        birth_month = (i % 12) + 1
        birth_day = (i % 28) + 1
        dob = f"{birth_year}-{birth_month:02d}-{birth_day:02d}"

        patient_display = f"{first_name} {last_name}"
        patient = Patient(
            name=[HumanName(family=last_name, given=[first_name])],
            gender=gender,
            birthDate=dob,
            identifier=[
                Identifier(
                    system="http://hospital.example.org/mrn",
                    value=f"MRN-2026-{10000 + i:05d}",
                )
            ],
        )
        patient_urn = bb.add(patient, label=f"patient_case_{li}")

        start_dt = f"{case.date}T{case.start_time}:00{tz_suffix}"
        end_minutes = int(proc.duration_h * 60)
        start_parsed = datetime.fromisoformat(start_dt)
        end_parsed = start_parsed + timedelta(minutes=end_minutes)
        end_dt = end_parsed.strftime(f"%Y-%m-%dT%H:%M:%S{tz_suffix}")

        or_urn = infra.or_urns[case.or_key]
        or_name = f"OR Suite {case.or_key[-1]}"

        surgeon_info = roster.get(case.surgeon_key)
        anesth_info = roster.get(case.anesthesia_key)
        circ_info = roster.get(case.circ_nurse_key)
        scrub_info = roster.get(case.scrub_tech_key)

        participants = [
            AppointmentParticipant(
                actor=_ref(patient_urn, patient_display),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(or_urn, or_name),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(surgeon_info.role_urn, surgeon_info.display_name),
                required="required",
                status="accepted",
                type=[_pprf_type],
            ),
            AppointmentParticipant(
                actor=_ref(anesth_info.role_urn, anesth_info.display_name),
                required="required",
                status="accepted",
                type=[_sprf_type],
            ),
            AppointmentParticipant(
                actor=_ref(circ_info.role_urn, circ_info.display_name),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(scrub_info.role_urn, scrub_info.display_name),
                required="required",
                status="accepted",
            ),
        ]

        appointment = Appointment(
            status="booked",
            serviceType=[
                CodeableConcept(
                    coding=[
                        Coding(
                            system=SERVICE_TYPE_SYSTEM,
                            code="221",
                            display="Surgery - General",
                        )
                    ],
                    text=proc.name,
                )
            ],
            start=start_dt,
            end=end_dt,
            participant=participants,
        )
        bb.add(appointment, label=f"appointment_case_{li}")

        encounter = Encounter(
            status="planned",
            class_fhir=Coding(
                system="http://terminology.hl7.org/CodeSystem/v3-ActCode",
                code="IMP",
                display="inpatient encounter",
            ),
            type=[_snomed_cc(proc.snomed_code, proc.snomed_display)],
            subject=_ref(patient_urn, patient_display),
            participant=[
                {
                    "individual": _ref(
                        surgeon_info.role_urn, surgeon_info.display_name
                    ).dict(),
                    "type": [
                        {
                            "coding": [
                                {
                                    "system": PARTICIPANT_TYPE_SYSTEM,
                                    "code": "PPRF",
                                    "display": "primary performer",
                                }
                            ]
                        }
                    ],
                },
            ],
            location=[{"location": _ref(or_urn, or_name).dict(), "status": "planned"}],
            period={"start": start_dt, "end": end_dt},
        )
        bb.add(encounter, label=f"encounter_case_{li}")

        procedure = FHIRProcedure(
            status="preparation",
            code=_snomed_cc(proc.snomed_code, proc.snomed_display),
            subject=_ref(patient_urn, patient_display),
            performedPeriod={"start": start_dt, "end": end_dt},
        )
        bb.add(procedure, label=f"procedure_case_{li}")

        cn_key = charge_nurse_by_date.get(case.date, CHARGE_NURSE_ALTERNATION[0])
        cn_info = roster.get(cn_key)
        care_team = CareTeam(
            status="active",
            name=f"Surgical Team — {proc.name} ({patient_display})",
            subject=_ref(patient_urn, patient_display),
            participant=[
                CareTeamParticipant(
                    role=[CodeableConcept(coding=[Coding(
                        system=SNOMED,
                        code=CARE_COORDINATOR_CODE,
                        display=CARE_COORDINATOR_DISPLAY,
                    )])],
                    member=_ref(cn_info.role_urn, cn_info.display_name),
                ),
                CareTeamParticipant(
                    role=[_pprf_type],
                    member=_ref(surgeon_info.role_urn, surgeon_info.display_name),
                ),
                CareTeamParticipant(
                    role=[_sprf_type],
                    member=_ref(anesth_info.role_urn, anesth_info.display_name),
                ),
                CareTeamParticipant(
                    member=_ref(circ_info.role_urn, circ_info.display_name),
                ),
                CareTeamParticipant(
                    member=_ref(scrub_info.role_urn, scrub_info.display_name),
                ),
            ],
        )
        bb.add(care_team, label=f"careteam_case_{li}")

        live_cases.append(
            LiveCaseInfo(
                patient_urn=patient_urn,
                patient_display=patient_display,
                case_index=i,
                procedure_key=case.procedure_key,
                gender=gender,
                birth_year=birth_year,
                patient_label=f"patient_case_{li}",
                appointment_label=f"appointment_case_{li}",
                encounter_label=f"encounter_case_{li}",
                procedure_label=f"procedure_case_{li}",
                careteam_label=f"careteam_case_{li}",
                surgery_start=start_dt,
                surgery_end=end_dt,
                or_key=case.or_key,
                surgeon_key=case.surgeon_key,
            )
        )

    return live_cases
