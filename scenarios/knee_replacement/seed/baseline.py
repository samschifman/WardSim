# SPDX-License-Identifier: Apache-2.0
"""Knee-replacement scenario baseline FHIR bundle.

Builds a transaction bundle containing all resources for the Riverside Medical
Center 4-week OR schedule, centered on a total knee arthroplasty (TKA) for
Margaret Thompson. Every coded element has been verified against its respective
terminology server (tx.fhir.org/r4 for SNOMED, clinicaltables.nlm.nih.gov for
LOINC). See FHIR.md §6 for the resource-coding map and DOMAIN.md §8-§10 for
clinical realism notes.
"""

from __future__ import annotations

from fhir.resources.R4B.appointment import Appointment, AppointmentParticipant
from fhir.resources.R4B.careteam import CareTeam, CareTeamParticipant
from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.condition import Condition
from fhir.resources.R4B.contactpoint import ContactPoint
from fhir.resources.R4B.device import Device
from fhir.resources.R4B.devicedefinition import DeviceDefinition
from fhir.resources.R4B.encounter import Encounter
from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.identifier import Identifier
from fhir.resources.R4B.observation import Observation
from fhir.resources.R4B.patient import Patient
from fhir.resources.R4B.quantity import Quantity
from fhir.resources.R4B.reference import Reference
from fhir.resources.R4B.servicerequest import ServiceRequest
from fhir.resources.R4B.slot import Slot
from wardsim_fhir.bundle_builder import TransactionBundleBuilder
from wardsim_fhir.extensions import (
    PHASE_PRE_OP,
    SHIFT_PRIMARY,
    shift_type_extension,
    surgical_phase_extension,
)
from wardsim_fhir.tz import local_offset_str

from .clinical import build_clinical_data, build_margaret_clinical
from .hospital import build_hospital
from .schedule import build_schedule
from .staff import build_staff

SNOMED = "http://snomed.info/sct"
LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
OBS_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"
PARTICIPANT_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ParticipationType"
SERVICE_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/service-type"

_pprf_type = {
    "coding": [
        {
            "system": PARTICIPANT_TYPE_SYSTEM,
            "code": "PPRF",
            "display": "primary performer",
        }
    ]
}
_sprf_type = {
    "coding": [
        {
            "system": PARTICIPANT_TYPE_SYSTEM,
            "code": "SPRF",
            "display": "secondary performer",
        }
    ]
}


def _snomed(code: str, display: str) -> Coding:
    return Coding(system=SNOMED, code=code, display=display)


def _loinc(code: str, display: str) -> Coding:
    return Coding(system=LOINC, code=code, display=display)


def _cc(coding: Coding, text: str | None = None) -> CodeableConcept:
    return CodeableConcept(coding=[coding], text=text or coding.display)


def _ref(urn: str, display: str | None = None) -> Reference:
    return Reference(reference=urn, display=display)


def _vital_obs(
    code: str,
    display: str,
    value: float,
    unit: str,
    ucum_code: str,
    patient_urn: str,
) -> Observation:
    return Observation(
        status="final",
        category=[CodeableConcept(coding=[Coding(system=OBS_CATEGORY_SYSTEM, code="vital-signs")])],
        code=CodeableConcept(coding=[_loinc(code, display)]),
        subject=_ref(patient_urn),
        valueQuantity=Quantity(value=value, unit=unit, system=UCUM, code=ucum_code),
    )


def build_baseline_bundle() -> tuple:  # type: ignore[type-arg]
    """Build the knee-replacement scenario baseline transaction bundle.

    Returns ``(bundle, labels)`` where *labels* maps label names to
    ``urn:uuid:...`` strings for cross-referencing by the effect engine.
    """
    bb = TransactionBundleBuilder()
    tz = local_offset_str()

    # =========================================================================
    # 1. Hospital infrastructure (5 ORs, organizations, support locations)
    # =========================================================================
    infra = build_hospital(bb)

    # =========================================================================
    # 2. Staff roster (~26 practitioners, roles, base schedules)
    # =========================================================================
    roster = build_staff(bb, infra)

    # =========================================================================
    # 3. TKA-specific resources (the scenario's focal case)
    # =========================================================================

    # -- Patient ---------------------------------------------------------------
    patient = Patient(
        name=[HumanName(family="Thompson", given=["Margaret"])],
        gender="female",
        birthDate="1958-03-15",
        identifier=[
            Identifier(
                system="http://hospital.example.org/mrn",
                value="MRN-2026-00142",
            )
        ],
        telecom=[ContactPoint(system="phone", value="555-0142")],
    )
    patient_urn = bb.add(patient, label="patient")

    # -- Condition (knee osteoarthritis) ---------------------------------------
    # Verified: SNOMED 239873007 "Osteoarthritis of knee" (active)
    condition = Condition(
        clinicalStatus=CodeableConcept(
            coding=[
                Coding(
                    system="http://terminology.hl7.org/CodeSystem/condition-clinical",
                    code="active",
                )
            ]
        ),
        verificationStatus=CodeableConcept(
            coding=[
                Coding(
                    system="http://terminology.hl7.org/CodeSystem/condition-ver-status",
                    code="confirmed",
                )
            ]
        ),
        code=_cc(_snomed("239873007", "Osteoarthritis of knee")),
        subject=_ref(patient_urn, "Margaret Thompson"),
    )
    condition_urn = bb.add(condition, label="condition")

    # -- DeviceDefinition (knee prosthesis catalog) ----------------------------
    # Verified: SNOMED 109228008 "Knee joint prosthesis" (active)
    device_def = DeviceDefinition(
        type=_cc(_snomed("109228008", "Knee joint prosthesis")),
        manufacturerString="OrthoTech Implants Inc.",
        modelNumber="KneeFlex-Pro 3000",
        deviceName=[
            {
                "name": "KneeFlex-Pro 3000 Total Knee System",
                "type": "manufacturer-name",
            }
        ],
    )
    device_def_urn = bb.add(device_def, label="device_def")

    # -- Device (knee prosthesis instance) -------------------------------------
    device = Device(
        status="active",
        type=_cc(_snomed("109228008", "Knee joint prosthesis")),
        definition=_ref(device_def_urn),
        location=_ref(infra.or_urns["or_2"]),
        owner=_ref(infra.vendor_org_urn),
        note=[{"text": "Loaner set with sizes 3-7; requires 6.5h sterilization lead time"}],
    )
    bb.add(device, label="device")

    # -- OR Schedule + Slot for TKA --------------------------------------------
    from fhir.resources.R4B.schedule import Schedule

    surgeon_info = roster.get("vasquez")
    or2_urn = infra.or_urns["or_2"]

    schedule = Schedule(
        active=True,
        actor=[
            _ref(or2_urn, "OR Suite 2"),
            _ref(surgeon_info.role_urn, "Dr. Elena Vasquez"),
        ],
        planningHorizon={
            "start": f"2026-06-15T07:00:00{tz}",
            "end": f"2026-06-15T17:00:00{tz}",
        },
    )
    schedule_urn = bb.add(schedule, label="schedule")

    slot = Slot(
        schedule=_ref(schedule_urn),
        status="busy",
        start=f"2026-06-15T07:30:00{tz}",
        end=f"2026-06-15T10:30:00{tz}",
        extension=[shift_type_extension(SHIFT_PRIMARY)],
    )
    slot_urn = bb.add(slot, label="slot")

    # -- ServiceRequest (ordered TKA) ------------------------------------------
    # Verified: SNOMED 609588000 "Total knee arthroplasty" (active)
    service_request = ServiceRequest(
        status="active",
        intent="order",
        code=_cc(_snomed("609588000", "Total knee arthroplasty")),
        subject=_ref(patient_urn, "Margaret Thompson"),
        requester=_ref(surgeon_info.role_urn, "Dr. Elena Vasquez"),
        reasonReference=[_ref(condition_urn)],
    )
    service_request_urn = bb.add(service_request, label="service_request")

    # -- Appointment -----------------------------------------------------------
    anesth_info = roster.get("park")
    charge_info = roster.get("okafor")
    scrub_info = roster.get("chen")
    vendor_info = roster.get("mitchell")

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
                text="Total Knee Arthroplasty",
            )
        ],
        reasonReference=[_ref(condition_urn)],
        start=f"2026-06-15T07:30:00{tz}",
        end=f"2026-06-15T10:30:00{tz}",
        slot=[_ref(slot_urn)],
        basedOn=[_ref(service_request_urn)],
        participant=[
            AppointmentParticipant(
                actor=_ref(patient_urn, "Margaret Thompson"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(or2_urn, "OR Suite 2"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(surgeon_info.role_urn, "Dr. Elena Vasquez"),
                required="required",
                status="accepted",
                type=[
                    CodeableConcept(
                        coding=[
                            Coding(
                                system=PARTICIPANT_TYPE_SYSTEM,
                                code="PPRF",
                                display="primary performer",
                            )
                        ]
                    )
                ],
            ),
            AppointmentParticipant(
                actor=_ref(anesth_info.role_urn, "Dr. Soo-Jin Park"),
                required="required",
                status="accepted",
                type=[
                    CodeableConcept(
                        coding=[
                            Coding(
                                system=PARTICIPANT_TYPE_SYSTEM,
                                code="SPRF",
                                display="secondary performer",
                            )
                        ]
                    )
                ],
            ),
            AppointmentParticipant(
                actor=_ref(charge_info.role_urn, "James Okafor"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(scrub_info.role_urn, "Wei Chen"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(vendor_info.role_urn, "David Mitchell"),
                required="information-only",
                status="accepted",
            ),
        ],
    )
    bb.add(appointment, label="appointment")

    # -- Encounter (surgical case) ---------------------------------------------
    encounter = Encounter(
        status="planned",
        class_fhir=Coding(
            system="http://terminology.hl7.org/CodeSystem/v3-ActCode",
            code="IMP",
            display="inpatient encounter",
        ),
        type=[
            CodeableConcept(
                coding=[_snomed("609588000", "Total knee arthroplasty")],
                text="Total Knee Arthroplasty",
            )
        ],
        subject=_ref(patient_urn, "Margaret Thompson"),
        participant=[
            {
                "individual": _ref(surgeon_info.role_urn, "Dr. Elena Vasquez").dict(),
                "type": [_pprf_type],
            },
            {
                "individual": _ref(anesth_info.role_urn, "Dr. Soo-Jin Park").dict(),
                "type": [_sprf_type],
            },
        ],
        location=[{"location": _ref(or2_urn, "OR Suite 2").dict(), "status": "planned"}],
        extension=[surgical_phase_extension(PHASE_PRE_OP)],
    )
    bb.add(encounter, label="encounter")

    # -- CareTeam (surgical coordination) --------------------------------------
    _coord_role = CodeableConcept(coding=[Coding(
        system=SNOMED, code="768820003", display="Care coordinator",
    )])
    care_team = CareTeam(
        status="active",
        name="Surgical Team — Total Knee Arthroplasty (Margaret Thompson)",
        subject=_ref(patient_urn, "Margaret Thompson"),
        participant=[
            CareTeamParticipant(
                role=[_coord_role],
                member=_ref(charge_info.role_urn, "James Okafor"),
            ),
            CareTeamParticipant(
                role=[CodeableConcept(coding=[Coding(
                    system=PARTICIPANT_TYPE_SYSTEM,
                    code="PPRF", display="primary performer",
                )])],
                member=_ref(surgeon_info.role_urn, "Dr. Elena Vasquez"),
            ),
            CareTeamParticipant(
                member=_ref(anesth_info.role_urn, "Dr. Soo-Jin Park"),
            ),
            CareTeamParticipant(
                member=_ref(scrub_info.role_urn, "Wei Chen"),
            ),
        ],
    )
    bb.add(care_team, label="careteam")

    # -- Pre-op Vitals (Observations) ------------------------------------------
    # All LOINC codes verified against clinicaltables.nlm.nih.gov

    # Heart rate: 8867-4
    bb.add(
        _vital_obs("8867-4", "Heart rate", 72.0, "/min", "/min", patient_urn),
        label="obs_hr",
    )

    # Blood pressure panel: 85354-9
    bp_panel = Observation(
        status="final",
        category=[CodeableConcept(coding=[Coding(system=OBS_CATEGORY_SYSTEM, code="vital-signs")])],
        code=CodeableConcept(coding=[_loinc("85354-9", "Blood pressure panel")]),
        subject=_ref(patient_urn),
        component=[
            {
                "code": {"coding": [{"system": LOINC, "code": "8480-6", "display": "Systolic BP"}]},
                "valueQuantity": {"value": 138, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"},
            },
            {
                "code": {
                    "coding": [{"system": LOINC, "code": "8462-4", "display": "Diastolic BP"}]
                },
                "valueQuantity": {"value": 82, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"},
            },
        ],
    )
    bb.add(bp_panel, label="obs_bp")

    # O2 saturation: 59408-5
    bb.add(
        _vital_obs("59408-5", "Oxygen saturation", 97.0, "%", "%", patient_urn),
        label="obs_spo2",
    )

    # Body temperature: 8310-5
    bb.add(
        _vital_obs("8310-5", "Body temperature", 36.8, "Cel", "Cel", patient_urn),
        label="obs_temp",
    )

    # =========================================================================
    # 4. Margaret Thompson clinical data (allergies, meds, immunizations, labs)
    # =========================================================================
    build_margaret_clinical(bb, patient_urn)

    # =========================================================================
    # 5. Full OR schedule (all other cases + staff shifts)
    # =========================================================================
    patient_cases = build_schedule(bb, infra, roster)

    # =========================================================================
    # 6. Clinical data for all scheduled patients
    # =========================================================================
    build_clinical_data(bb, patient_cases)

    return bb.build(), bb.labels
