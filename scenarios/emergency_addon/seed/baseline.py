# SPDX-License-Identifier: Apache-2.0
"""Emergency add-on scenario baseline FHIR bundle.

Builds a transaction bundle containing all resources for the pre-operative
baseline of an emergency hip fracture case that must bump an elective
laparoscopic cholecystectomy. Every coded element has been verified against
tx.fhir.org/r4 (SNOMED) or clinicaltables.nlm.nih.gov (LOINC).
See FHIR.md §6 for the resource-coding map and DOMAIN.md §6/§11 for
clinical realism notes on emergency add-on disruptions.
"""

from __future__ import annotations

from fhir.resources.R4B.appointment import Appointment, AppointmentParticipant
from fhir.resources.R4B.careteam import CareTeam, CareTeamParticipant
from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.condition import Condition
from fhir.resources.R4B.contactpoint import ContactPoint
from fhir.resources.R4B.device import Device
from fhir.resources.R4B.encounter import Encounter
from fhir.resources.R4B.healthcareservice import HealthcareService
from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.identifier import Identifier
from fhir.resources.R4B.location import Location
from fhir.resources.R4B.observation import Observation
from fhir.resources.R4B.organization import Organization
from fhir.resources.R4B.patient import Patient
from fhir.resources.R4B.practitioner import Practitioner
from fhir.resources.R4B.practitionerrole import PractitionerRole
from fhir.resources.R4B.quantity import Quantity
from fhir.resources.R4B.reference import Reference
from fhir.resources.R4B.schedule import Schedule
from fhir.resources.R4B.servicerequest import ServiceRequest
from fhir.resources.R4B.slot import Slot
from wardsim_fhir.bundle_builder import TransactionBundleBuilder
from wardsim_fhir.extensions import (
    OR_AVAILABLE,
    PHASE_PRE_OP,
    SHIFT_PRIMARY,
    or_status_coding,
    or_status_since_extension,
    shift_type_extension,
    surgical_phase_extension,
)
from wardsim_fhir.tz import local_offset_str

SNOMED = "http://snomed.info/sct"
LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
OBS_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"
PARTICIPANT_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ParticipationType"
ROLE_CODE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-RoleCode"
PRACTITIONER_ROLE_SYSTEM = "http://terminology.hl7.org/CodeSystem/practitioner-role"
SERVICE_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/service-type"
CONDITION_CLINICAL_SYSTEM = "http://terminology.hl7.org/CodeSystem/condition-clinical"
CONDITION_VER_SYSTEM = "http://terminology.hl7.org/CodeSystem/condition-ver-status"

_pprf_type = {
    "coding": [
        {
            "system": PARTICIPANT_TYPE_SYSTEM,
            "code": "PPRF",
            "display": "primary performer",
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
        category=[
            CodeableConcept(
                coding=[Coding(system=OBS_CATEGORY_SYSTEM, code="vital-signs")]
            )
        ],
        code=CodeableConcept(coding=[_loinc(code, display)]),
        subject=_ref(patient_urn),
        valueQuantity=Quantity(value=value, unit=unit, system=UCUM, code=ucum_code),
    )


def build_baseline_bundle() -> tuple:  # type: ignore[type-arg]
    """Build the emergency add-on scenario baseline transaction bundle.

    Returns ``(bundle, labels)`` where *labels* maps label names to
    ``urn:uuid:...`` strings for cross-referencing by the effect engine.
    """
    bb = TransactionBundleBuilder()
    tz = local_offset_str()

    # -- Emergency Patient (hip fracture) --------------------------------------
    emergency_patient = Patient(
        name=[HumanName(family="Mendez", given=["Carlos"])],
        gender="male",
        birthDate="1952-01-22",
        identifier=[
            Identifier(
                system="http://hospital.example.org/mrn",
                value="MRN-2026-00287",
            )
        ],
        telecom=[ContactPoint(system="phone", value="555-0287")],
    )
    emergency_patient_urn = bb.add(emergency_patient, label="emergency_patient")

    # -- Elective Patient (cholecystectomy) ------------------------------------
    elective_patient = Patient(
        name=[HumanName(family="Chen", given=["Amy"])],
        gender="female",
        birthDate="1974-08-10",
        identifier=[
            Identifier(
                system="http://hospital.example.org/mrn",
                value="MRN-2026-00193",
            )
        ],
        telecom=[ContactPoint(system="phone", value="555-0193")],
    )
    elective_patient_urn = bb.add(elective_patient, label="elective_patient")

    # -- Hospital Organization -------------------------------------------------
    hospital_org = Organization(
        name="Metro General Hospital",
        type=[
            CodeableConcept(
                coding=[
                    Coding(
                        system="http://terminology.hl7.org/CodeSystem/organization-type",
                        code="prov",
                        display="Healthcare Provider",
                    )
                ],
            )
        ],
    )
    hospital_org_urn = bb.add(hospital_org, label="hospital_org")

    # -- Location (operating room) ---------------------------------------------
    # Verified: HL7 v3-RoleCode "OR" for Location.type
    or_location = Location(
        name="OR Suite 5",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[
                    Coding(system=ROLE_CODE_SYSTEM, code="OR", display="Operating Room"),
                ]
            )
        ],
        physicalType=CodeableConcept(
            coding=[
                Coding(
                    system="http://terminology.hl7.org/CodeSystem/location-physical-type",
                    code="ro",
                    display="Room",
                )
            ]
        ),
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Metro General Hospital"),
        operationalStatus=Coding(**or_status_coding(OR_AVAILABLE)),
        extension=[or_status_since_extension(f"2026-06-16T06:00:00{tz}")],
    )
    or_location_urn = bb.add(or_location, label="or_location")

    # -- Facility Locations (non-OR) -------------------------------------------
    _phys_room = CodeableConcept(
        coding=[
            Coding(
                system="http://terminology.hl7.org/CodeSystem/location-physical-type",
                code="ro",
                display="Room",
            )
        ]
    )
    _phys_ward = CodeableConcept(
        coding=[
            Coding(
                system="http://terminology.hl7.org/CodeSystem/location-physical-type",
                code="wa",
                display="Ward",
            )
        ]
    )

    preop_location = Location(
        name="Pre-Op Holding",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=ROLE_CODE_SYSTEM,
                        code="PEDU",
                        display="Pediatric unit",
                    )
                ],
                text="Pre-Operative Holding Area",
            )
        ],
        physicalType=_phys_room,
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Metro General Hospital"),
    )
    bb.add(preop_location, label="preop_location")

    pacu_location = Location(
        name="PACU",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=ROLE_CODE_SYSTEM,
                        code="ICU",
                        display="Intensive care unit",
                    )
                ],
                text="Post-Anesthesia Care Unit",
            )
        ],
        physicalType=_phys_room,
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Metro General Hospital"),
    )
    bb.add(pacu_location, label="pacu_location")

    recovery_location = Location(
        name="Recovery Ward",
        mode="instance",
        type=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=ROLE_CODE_SYSTEM,
                        code="HU",
                        display="Hospital unit",
                    )
                ],
                text="Post-Surgical Recovery Ward",
            )
        ],
        physicalType=_phys_ward,
        status="active",
        managingOrganization=_ref(hospital_org_urn, "Metro General Hospital"),
    )
    bb.add(recovery_location, label="recovery_location")

    # -- HealthcareService (surgical services) ---------------------------------
    surgery_service = HealthcareService(
        name="Surgical Services",
        type=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=SERVICE_TYPE_SYSTEM,
                        code="221",
                        display="Surgery - General",
                    )
                ],
                text="Surgical services (general and orthopedic)",
            )
        ],
        active=True,
        location=[_ref(or_location_urn, "OR Suite 5")],
    )
    surgery_service_urn = bb.add(surgery_service, label="surgery_service")

    # -- Practitioners ---------------------------------------------------------

    # Trauma Surgeon — Dr. Sarah Kim
    # Verified: SNOMED 22731001 "Orthopedic surgeon" (active)
    # Verified: SNOMED 394801008 "Trauma and orthopaedics" (active)
    trauma_surgeon = Practitioner(
        name=[HumanName(family="Kim", given=["Sarah"], prefix=["Dr."])],
        active=True,
    )
    trauma_surgeon_urn = bb.add(trauma_surgeon, label="trauma_surgeon")

    trauma_surgeon_role = PractitionerRole(
        practitioner=_ref(trauma_surgeon_urn, "Dr. Sarah Kim"),
        code=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=PRACTITIONER_ROLE_SYSTEM,
                        code="doctor",
                        display="Doctor",
                    )
                ]
            )
        ],
        specialty=[_cc(_snomed("394801008", "Trauma and orthopaedics"))],
        location=[_ref(or_location_urn, "OR Suite 5")],
        healthcareService=[_ref(surgery_service_urn)],
        active=True,
    )
    trauma_surgeon_role_urn = bb.add(trauma_surgeon_role, label="trauma_surgeon_role")

    # General Surgeon — Dr. Michael Torres
    # Verified: SNOMED 394609007 "General surgery" (active)
    general_surgeon = Practitioner(
        name=[HumanName(family="Torres", given=["Michael"], prefix=["Dr."])],
        active=True,
    )
    general_surgeon_urn = bb.add(general_surgeon, label="general_surgeon")

    general_surgeon_role = PractitionerRole(
        practitioner=_ref(general_surgeon_urn, "Dr. Michael Torres"),
        code=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=PRACTITIONER_ROLE_SYSTEM,
                        code="doctor",
                        display="Doctor",
                    )
                ]
            )
        ],
        specialty=[_cc(_snomed("394609007", "General surgery"))],
        location=[_ref(or_location_urn, "OR Suite 5")],
        healthcareService=[_ref(surgery_service_urn)],
        active=True,
    )
    general_surgeon_role_urn = bb.add(general_surgeon_role, label="general_surgeon_role")

    # Charge Nurse / OR Coordinator — Lisa Patel
    # Verified: SNOMED 224535009 "Registered nurse" (active)
    charge_nurse = Practitioner(
        name=[HumanName(family="Patel", given=["Lisa"])],
        active=True,
    )
    charge_nurse_urn = bb.add(charge_nurse, label="charge_nurse")

    charge_nurse_role = PractitionerRole(
        practitioner=_ref(charge_nurse_urn, "Lisa Patel"),
        code=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=PRACTITIONER_ROLE_SYSTEM,
                        code="nurse",
                        display="Nurse",
                    )
                ],
                text="Charge Nurse / OR Coordinator",
            )
        ],
        location=[_ref(or_location_urn, "OR Suite 5")],
        active=True,
    )
    charge_nurse_role_urn = bb.add(charge_nurse_role, label="charge_nurse_role")

    # Anesthesiologist — Dr. Raj Gupta
    # Verified: SNOMED 88189002 "Anesthesiologist" (active)
    # Verified: SNOMED 394577000 "Anaesthetics" (active)
    anesthesiologist = Practitioner(
        name=[HumanName(family="Gupta", given=["Raj"], prefix=["Dr."])],
        active=True,
    )
    anesthesiologist_urn = bb.add(anesthesiologist, label="anesthesiologist")

    anesthesiologist_role = PractitionerRole(
        practitioner=_ref(anesthesiologist_urn, "Dr. Raj Gupta"),
        code=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=PRACTITIONER_ROLE_SYSTEM,
                        code="doctor",
                        display="Doctor",
                    )
                ]
            )
        ],
        specialty=[_cc(_snomed("394577000", "Anaesthetics"))],
        location=[_ref(or_location_urn, "OR Suite 5")],
        active=True,
    )
    anesthesiologist_role_urn = bb.add(anesthesiologist_role, label="anesthesiologist_role")

    # Scrub Tech — Alex Novak
    scrub_tech = Practitioner(
        name=[HumanName(family="Novak", given=["Alex"])],
        active=True,
    )
    scrub_tech_urn = bb.add(scrub_tech, label="scrub_tech")

    scrub_tech_role = PractitionerRole(
        practitioner=_ref(scrub_tech_urn, "Alex Novak"),
        code=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=PRACTITIONER_ROLE_SYSTEM,
                        code="nurse",
                        display="Nurse",
                    )
                ],
                text="Scrub Technician",
            )
        ],
        location=[_ref(or_location_urn, "OR Suite 5")],
        active=True,
    )
    scrub_tech_role_urn = bb.add(scrub_tech_role, label="scrub_tech_role")

    # -- Conditions ------------------------------------------------------------

    # Hip fracture (emergency patient)
    # Verified: SNOMED 5913000 "Fracture of neck of femur" (active)
    hip_fracture = Condition(
        clinicalStatus=CodeableConcept(
            coding=[Coding(system=CONDITION_CLINICAL_SYSTEM, code="active")]
        ),
        verificationStatus=CodeableConcept(
            coding=[Coding(system=CONDITION_VER_SYSTEM, code="confirmed")]
        ),
        code=_cc(_snomed("5913000", "Fracture of neck of femur")),
        subject=_ref(emergency_patient_urn, "Carlos Mendez"),
    )
    hip_fracture_urn = bb.add(hip_fracture, label="hip_fracture")

    # Gallstones (elective patient)
    # Verified: SNOMED 235919008 "Cholecystolithiasis" (active)
    gallstones = Condition(
        clinicalStatus=CodeableConcept(
            coding=[Coding(system=CONDITION_CLINICAL_SYSTEM, code="active")]
        ),
        verificationStatus=CodeableConcept(
            coding=[Coding(system=CONDITION_VER_SYSTEM, code="confirmed")]
        ),
        code=_cc(_snomed("235919008", "Cholecystolithiasis")),
        subject=_ref(elective_patient_urn, "Amy Chen"),
    )
    gallstones_urn = bb.add(gallstones, label="gallstones")

    # -- Device (hip fixation hardware) ----------------------------------------
    # Verified: SNOMED 271003 "Bone plate" (active)
    device = Device(
        status="active",
        type=_cc(_snomed("271003", "Bone plate"), "Hip fixation plate and screw set"),
        location=_ref(or_location_urn),
        owner=_ref(hospital_org_urn),
        note=[{"text": "Hospital-owned DHS/cannulated screw set; sterile and available on-site"}],
    )
    bb.add(device, label="device")

    # -- Schedule + Slot -------------------------------------------------------
    schedule = Schedule(
        active=True,
        actor=[
            _ref(or_location_urn, "OR Suite 5"),
        ],
        planningHorizon={
            "start": f"2026-06-16T07:00:00{tz}",
            "end": f"2026-06-16T17:00:00{tz}",
        },
    )
    schedule_urn = bb.add(schedule, label="schedule")

    slot = Slot(
        schedule=_ref(schedule_urn),
        status="busy",
        start=f"2026-06-16T11:00:00{tz}",
        end=f"2026-06-16T14:00:00{tz}",
        extension=[shift_type_extension(SHIFT_PRIMARY)],
    )
    slot_urn = bb.add(slot, label="slot")

    # -- Staff Shift Schedules + Slots ------------------------------------------
    # Trauma surgeon shift: 06:00 - 18:00
    ts_schedule = Schedule(
        active=True,
        actor=[_ref(trauma_surgeon_role_urn, "Dr. Sarah Kim")],
        planningHorizon={"start": f"2026-06-16T06:00:00{tz}", "end": f"2026-06-16T18:00:00{tz}"},
    )
    ts_sched_urn = bb.add(ts_schedule, label="trauma_surgeon_schedule")
    bb.add(
        Slot(
            schedule=_ref(ts_sched_urn),
            status="busy",
            start=f"2026-06-16T06:00:00{tz}",
            end=f"2026-06-16T18:00:00{tz}",
            extension=[shift_type_extension(SHIFT_PRIMARY)],
        ),
        label="trauma_surgeon_slot",
    )

    # General surgeon shift: 07:00 - 15:00
    gs_schedule = Schedule(
        active=True,
        actor=[_ref(general_surgeon_role_urn, "Dr. Michael Torres")],
        planningHorizon={"start": f"2026-06-16T07:00:00{tz}", "end": f"2026-06-16T15:00:00{tz}"},
    )
    gs_sched_urn = bb.add(gs_schedule, label="general_surgeon_schedule")
    bb.add(
        Slot(
            schedule=_ref(gs_sched_urn),
            status="busy",
            start=f"2026-06-16T07:00:00{tz}",
            end=f"2026-06-16T15:00:00{tz}",
            extension=[shift_type_extension(SHIFT_PRIMARY)],
        ),
        label="general_surgeon_slot",
    )

    # Charge nurse shift: 06:00 - 18:00
    cn_schedule = Schedule(
        active=True,
        actor=[_ref(charge_nurse_role_urn, "Lisa Patel")],
        planningHorizon={"start": f"2026-06-16T06:00:00{tz}", "end": f"2026-06-16T18:00:00{tz}"},
    )
    cn_sched_urn = bb.add(cn_schedule, label="charge_nurse_schedule")
    bb.add(
        Slot(
            schedule=_ref(cn_sched_urn),
            status="busy",
            start=f"2026-06-16T06:00:00{tz}",
            end=f"2026-06-16T18:00:00{tz}",
            extension=[shift_type_extension(SHIFT_PRIMARY)],
        ),
        label="charge_nurse_slot",
    )

    # -- ServiceRequests -------------------------------------------------------

    # Emergency: ORIF hip
    # Verified: SNOMED 57470004 "Open reduction of fracture of femur
    #           with internal fixation" (active)
    emergency_service_request = ServiceRequest(
        status="active",
        intent="order",
        priority="urgent",
        code=_cc(
            _snomed("57470004", "Open reduction of fracture of femur with internal fixation"),
            "ORIF right hip — femoral neck fracture",
        ),
        subject=_ref(emergency_patient_urn, "Carlos Mendez"),
        requester=_ref(trauma_surgeon_role_urn, "Dr. Sarah Kim"),
        reasonReference=[_ref(hip_fracture_urn)],
    )
    emergency_sr_urn = bb.add(emergency_service_request, label="emergency_service_request")

    # Elective: Laparoscopic cholecystectomy
    # Verified: SNOMED 45595009 "Laparoscopic cholecystectomy" (active)
    elective_service_request = ServiceRequest(
        status="active",
        intent="order",
        priority="routine",
        code=_cc(_snomed("45595009", "Laparoscopic cholecystectomy")),
        subject=_ref(elective_patient_urn, "Amy Chen"),
        requester=_ref(general_surgeon_role_urn, "Dr. Michael Torres"),
        reasonReference=[_ref(gallstones_urn)],
    )
    elective_sr_urn = bb.add(elective_service_request, label="elective_service_request")

    # -- Appointments ----------------------------------------------------------

    # Elective appointment (booked — the case that will be bumped)
    elective_appointment = Appointment(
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
                text="Laparoscopic Cholecystectomy",
            )
        ],
        reasonReference=[_ref(gallstones_urn)],
        start=f"2026-06-16T11:00:00{tz}",
        end=f"2026-06-16T14:00:00{tz}",
        slot=[_ref(slot_urn)],
        basedOn=[_ref(elective_sr_urn)],
        participant=[
            AppointmentParticipant(
                actor=_ref(elective_patient_urn, "Amy Chen"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(or_location_urn, "OR Suite 5"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(general_surgeon_role_urn, "Dr. Michael Torres"),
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
                actor=_ref(anesthesiologist_role_urn, "Dr. Raj Gupta"),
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
                actor=_ref(charge_nurse_role_urn, "Lisa Patel"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(scrub_tech_role_urn, "Alex Novak"),
                required="required",
                status="accepted",
            ),
        ],
    )
    bb.add(elective_appointment, label="elective_appointment")

    # Emergency appointment (waitlist — needs a slot, but with proposed times
    # matching the elective slot so it appears on the OR timeline once booked)
    emergency_appointment = Appointment(
        status="waitlist",
        serviceType=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=SERVICE_TYPE_SYSTEM,
                        code="221",
                        display="Surgery - General",
                    )
                ],
                text="ORIF Right Hip — Femoral Neck Fracture",
            )
        ],
        start=f"2026-06-16T11:00:00{tz}",
        end=f"2026-06-16T14:00:00{tz}",
        reasonReference=[_ref(hip_fracture_urn)],
        basedOn=[_ref(emergency_sr_urn)],
        participant=[
            AppointmentParticipant(
                actor=_ref(emergency_patient_urn, "Carlos Mendez"),
                required="required",
                status="needs-action",
            ),
            AppointmentParticipant(
                actor=_ref(or_location_urn, "OR Suite 5"),
                required="required",
                status="needs-action",
            ),
            AppointmentParticipant(
                actor=_ref(trauma_surgeon_role_urn, "Dr. Sarah Kim"),
                required="required",
                status="needs-action",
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
        ],
    )
    bb.add(emergency_appointment, label="emergency_appointment")

    # -- Encounters (surgical cases) -------------------------------------------
    # Elective encounter (cholecystectomy)
    elective_encounter = Encounter(
        status="planned",
        class_fhir=Coding(
            system="http://terminology.hl7.org/CodeSystem/v3-ActCode",
            code="IMP",
            display="inpatient encounter",
        ),
        type=[
            CodeableConcept(
                coding=[_snomed("45595009", "Laparoscopic cholecystectomy")],
                text="Laparoscopic Cholecystectomy",
            )
        ],
        subject=_ref(elective_patient_urn, "Amy Chen"),
        participant=[
            {
                "individual": _ref(general_surgeon_role_urn, "Dr. Michael Torres").dict(),
                "type": [_pprf_type],
            },
        ],
        location=[{"location": _ref(or_location_urn, "OR Suite 5").dict(), "status": "planned"}],
        extension=[surgical_phase_extension(PHASE_PRE_OP)],
    )
    bb.add(elective_encounter, label="elective_encounter")

    # Emergency encounter (hip ORIF)
    _orif_code = _snomed(
        "57470004",
        "Open reduction of fracture of femur with internal fixation",
    )
    emergency_encounter = Encounter(
        status="planned",
        class_fhir=Coding(
            system="http://terminology.hl7.org/CodeSystem/v3-ActCode",
            code="EMER",
            display="emergency",
        ),
        type=[
            CodeableConcept(
                coding=[_orif_code],
                text="ORIF Right Hip",
            )
        ],
        priority=CodeableConcept(
            coding=[Coding(
                system="http://terminology.hl7.org/CodeSystem/v3-ActPriority",
                code="EM",
                display="emergency",
            )]
        ),
        subject=_ref(emergency_patient_urn, "Carlos Mendez"),
        participant=[
            {
                "individual": _ref(trauma_surgeon_role_urn, "Dr. Sarah Kim").dict(),
                "type": [_pprf_type],
            },
        ],
        location=[{"location": _ref(or_location_urn, "OR Suite 5").dict(), "status": "planned"}],
        extension=[surgical_phase_extension(PHASE_PRE_OP)],
    )
    bb.add(emergency_encounter, label="emergency_encounter")

    # -- CareTeams (surgical coordination) ------------------------------------
    _coord_role = CodeableConcept(coding=[Coding(
        system=SNOMED, code="768820003", display="Care coordinator",
    )])
    _pprf_role = CodeableConcept(coding=[Coding(
        system=PARTICIPANT_TYPE_SYSTEM, code="PPRF", display="primary performer",
    )])

    elective_care_team = CareTeam(
        status="active",
        name="Surgical Team — Laparoscopic Cholecystectomy (Amy Chen)",
        subject=_ref(elective_patient_urn, "Amy Chen"),
        participant=[
            CareTeamParticipant(
                role=[_coord_role],
                member=_ref(charge_nurse_role_urn, "Lisa Patel"),
            ),
            CareTeamParticipant(
                role=[_pprf_role],
                member=_ref(general_surgeon_role_urn, "Dr. Michael Torres"),
            ),
            CareTeamParticipant(
                member=_ref(anesthesiologist_role_urn, "Dr. Raj Gupta"),
            ),
            CareTeamParticipant(
                member=_ref(scrub_tech_role_urn, "Alex Novak"),
            ),
        ],
    )
    bb.add(elective_care_team, label="elective_careteam")

    emergency_care_team = CareTeam(
        status="active",
        name="Surgical Team — ORIF Right Hip (Carlos Mendez)",
        subject=_ref(emergency_patient_urn, "Carlos Mendez"),
        participant=[
            CareTeamParticipant(
                role=[_coord_role],
                member=_ref(charge_nurse_role_urn, "Lisa Patel"),
            ),
            CareTeamParticipant(
                role=[_pprf_role],
                member=_ref(trauma_surgeon_role_urn, "Dr. Sarah Kim"),
            ),
        ],
    )
    bb.add(emergency_care_team, label="emergency_careteam")

    # -- Pre-op Vitals for emergency patient -----------------------------------
    # All LOINC codes verified against clinicaltables.nlm.nih.gov

    # Heart rate: 8867-4
    bb.add(
        _vital_obs("8867-4", "Heart rate", 88.0, "/min", "/min", emergency_patient_urn),
        label="obs_hr",
    )

    # Blood pressure panel: 85354-9
    bp_panel = Observation(
        status="final",
        category=[
            CodeableConcept(
                coding=[Coding(system=OBS_CATEGORY_SYSTEM, code="vital-signs")]
            )
        ],
        code=CodeableConcept(coding=[_loinc("85354-9", "Blood pressure panel")]),
        subject=_ref(emergency_patient_urn),
        component=[
            {
                "code": {
                    "coding": [
                        {"system": LOINC, "code": "8480-6", "display": "Systolic BP"}
                    ]
                },
                "valueQuantity": {
                    "value": 155,
                    "unit": "mmHg",
                    "system": UCUM,
                    "code": "mm[Hg]",
                },
            },
            {
                "code": {
                    "coding": [
                        {"system": LOINC, "code": "8462-4", "display": "Diastolic BP"}
                    ]
                },
                "valueQuantity": {
                    "value": 90,
                    "unit": "mmHg",
                    "system": UCUM,
                    "code": "mm[Hg]",
                },
            },
        ],
    )
    bb.add(bp_panel, label="obs_bp")

    # O2 saturation: 59408-5
    bb.add(
        _vital_obs(
            "59408-5", "Oxygen saturation", 95.0, "%", "%", emergency_patient_urn
        ),
        label="obs_spo2",
    )

    # Body temperature: 8310-5
    bb.add(
        _vital_obs(
            "8310-5", "Body temperature", 37.1, "Cel", "Cel", emergency_patient_urn
        ),
        label="obs_temp",
    )

    return bb.build(), bb.labels
