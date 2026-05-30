# SPDX-License-Identifier: Apache-2.0
"""Knee-replacement scenario baseline FHIR bundle.

Builds a transaction bundle containing all resources for the pre-operative
baseline of a total knee arthroplasty (TKA). Every coded element has been
verified against its respective terminology server (tx.fhir.org/r4 for SNOMED,
clinicaltables.nlm.nih.gov for LOINC). See FHIR.md §6 for the resource-coding
map and DOMAIN.md §8-§10 for clinical realism notes.
"""

from __future__ import annotations

from fhir.resources.R4B.appointment import Appointment, AppointmentParticipant
from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.condition import Condition
from fhir.resources.R4B.contactpoint import ContactPoint
from fhir.resources.R4B.device import Device
from fhir.resources.R4B.devicedefinition import DeviceDefinition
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

SNOMED = "http://snomed.info/sct"
LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
OBS_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"
PARTICIPANT_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ParticipationType"
ROLE_CODE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-RoleCode"
PRACTITIONER_ROLE_SYSTEM = "http://terminology.hl7.org/CodeSystem/practitioner-role"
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
    """Build the knee-replacement scenario baseline transaction bundle.

    Returns ``(bundle, labels)`` where *labels* maps label names to
    ``urn:uuid:...`` strings for cross-referencing by the effect engine.
    """
    bb = TransactionBundleBuilder()

    # -- Patient ---------------------------------------------------------------
    # Verified: no codes needed (demographics only)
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

    # -- Hospital Organization ---------------------------------------------------
    hospital_org = Organization(
        name="Riverside Medical Center",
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
        telecom=[ContactPoint(system="phone", value="555-0100")],
    )
    hospital_org_urn = bb.add(hospital_org, label="hospital_org")

    # -- Organization (vendor / prosthetics company) ---------------------------
    vendor_org = Organization(
        name="OrthoTech Implants Inc.",
        type=[
            CodeableConcept(
                coding=[
                    Coding(
                        system="http://terminology.hl7.org/CodeSystem/organization-type",
                        code="other",
                        display="Other",
                    )
                ],
                text="Medical device manufacturer",
            )
        ],
        telecom=[ContactPoint(system="phone", value="800-555-KNEE")],
    )
    vendor_org_urn = bb.add(vendor_org, label="vendor_org")

    # -- Location (operating room) ---------------------------------------------
    # Verified: SNOMED 225738002 "Operating theatre" (active)
    # Also using HL7 v3-RoleCode "OR" for Location.type
    or_location = Location(
        name="OR Suite 3",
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
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
        operationalStatus=Coding(**or_status_coding(OR_AVAILABLE)),
        extension=[or_status_since_extension("2026-06-15T06:00:00Z")],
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
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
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
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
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
        managingOrganization=_ref(hospital_org_urn, "Riverside Medical Center"),
    )
    bb.add(recovery_location, label="recovery_location")

    # -- HealthcareService (orthopedic surgery) --------------------------------
    ortho_service = HealthcareService(
        name="Orthopedic Surgery Service",
        type=[
            CodeableConcept(
                coding=[
                    Coding(
                        system=SERVICE_TYPE_SYSTEM,
                        code="221",
                        display="Surgery - General",
                    )
                ],
                text="Orthopedic surgery",
            )
        ],
        active=True,
        location=[_ref(or_location_urn, "OR Suite 3")],
        specialty=[
            CodeableConcept(
                coding=[
                    # Verified: SNOMED 394801008 "Trauma and orthopaedics" (active)
                    _snomed("394801008", "Trauma and orthopaedics"),
                ]
            )
        ],
    )
    ortho_service_urn = bb.add(ortho_service, label="ortho_service")

    # -- Practitioners ---------------------------------------------------------

    # Surgeon
    # Verified: SNOMED 22731001 "Orthopedic surgeon" (active)
    surgeon = Practitioner(
        name=[HumanName(family="Vasquez", given=["Elena"], prefix=["Dr."])],
        active=True,
    )
    surgeon_urn = bb.add(surgeon, label="surgeon")

    surgeon_role = PractitionerRole(
        practitioner=_ref(surgeon_urn, "Dr. Elena Vasquez"),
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
        specialty=[
            _cc(_snomed("394801008", "Trauma and orthopaedics")),
        ],
        location=[_ref(or_location_urn, "OR Suite 3")],
        healthcareService=[_ref(ortho_service_urn)],
        active=True,
    )
    surgeon_role_urn = bb.add(surgeon_role, label="surgeon_role")

    # Charge Nurse / OR Coordinator
    # Verified: SNOMED 224535009 "Registered nurse" (active)
    charge_nurse = Practitioner(
        name=[HumanName(family="Okafor", given=["James"])],
        active=True,
    )
    charge_nurse_urn = bb.add(charge_nurse, label="charge_nurse")

    charge_nurse_role = PractitionerRole(
        practitioner=_ref(charge_nurse_urn, "James Okafor"),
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
        location=[_ref(or_location_urn, "OR Suite 3")],
        active=True,
    )
    charge_nurse_role_urn = bb.add(charge_nurse_role, label="charge_nurse_role")

    # Anesthesiologist
    # Verified: SNOMED 88189002 "Anesthesiologist" (active)
    # Verified: SNOMED 394577000 "Anaesthetics" (active)
    anesthesiologist = Practitioner(
        name=[HumanName(family="Park", given=["Soo-Jin"], prefix=["Dr."])],
        active=True,
    )
    anesthesiologist_urn = bb.add(anesthesiologist, label="anesthesiologist")

    anesthesiologist_role = PractitionerRole(
        practitioner=_ref(anesthesiologist_urn, "Dr. Soo-Jin Park"),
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
        location=[_ref(or_location_urn, "OR Suite 3")],
        active=True,
    )
    anesthesiologist_role_urn = bb.add(anesthesiologist_role, label="anesthesiologist_role")

    # Scrub Tech
    scrub_tech = Practitioner(
        name=[HumanName(family="Chen", given=["Wei"])],
        active=True,
    )
    scrub_tech_urn = bb.add(scrub_tech, label="scrub_tech")

    scrub_tech_role = PractitionerRole(
        practitioner=_ref(scrub_tech_urn, "Wei Chen"),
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
        location=[_ref(or_location_urn, "OR Suite 3")],
        active=True,
    )
    scrub_tech_role_urn = bb.add(scrub_tech_role, label="scrub_tech_role")

    # SPD Technician
    spd_tech = Practitioner(
        name=[HumanName(family="Rivera", given=["Maria"])],
        active=True,
    )
    spd_tech_urn = bb.add(spd_tech, label="spd_tech")

    spd_tech_role = PractitionerRole(
        practitioner=_ref(spd_tech_urn, "Maria Rivera"),
        code=[
            CodeableConcept(
                text="Sterile Processing Department Technician",
            )
        ],
        active=True,
    )
    bb.add(spd_tech_role, label="spd_tech_role")

    # Vendor Rep
    vendor_rep = Practitioner(
        name=[HumanName(family="Mitchell", given=["David"])],
        active=True,
    )
    vendor_rep_urn = bb.add(vendor_rep, label="vendor_rep")

    vendor_rep_role = PractitionerRole(
        practitioner=_ref(vendor_rep_urn, "David Mitchell"),
        organization=_ref(vendor_org_urn, "OrthoTech Implants Inc."),
        code=[
            CodeableConcept(
                text="Vendor Representative / Device Specialist",
            )
        ],
        active=True,
    )
    vendor_rep_role_urn = bb.add(vendor_rep_role, label="vendor_rep_role")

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
    # Verified: SNOMED 109228008 "Knee joint prosthesis" (active)
    device = Device(
        status="active",
        type=_cc(_snomed("109228008", "Knee joint prosthesis")),
        definition=_ref(device_def_urn),
        location=_ref(or_location_urn),
        owner=_ref(vendor_org_urn),
        note=[{"text": "Loaner set with sizes 3-7; requires 6.5h sterilization lead time"}],
    )
    bb.add(device, label="device")

    # -- Schedule + Slot -------------------------------------------------------
    schedule = Schedule(
        active=True,
        actor=[
            _ref(or_location_urn, "OR Suite 3"),
            _ref(surgeon_role_urn, "Dr. Elena Vasquez"),
        ],
        planningHorizon={
            "start": "2026-06-15T07:00:00Z",
            "end": "2026-06-15T17:00:00Z",
        },
    )
    schedule_urn = bb.add(schedule, label="schedule")

    slot = Slot(
        schedule=_ref(schedule_urn),
        status="busy",
        start="2026-06-15T07:30:00Z",
        end="2026-06-15T10:30:00Z",
        extension=[shift_type_extension(SHIFT_PRIMARY)],
    )
    slot_urn = bb.add(slot, label="slot")

    # -- Staff Shift Schedules + Slots ------------------------------------------
    # Surgeon shift: 07:00 - 15:00
    surgeon_schedule = Schedule(
        active=True,
        actor=[_ref(surgeon_role_urn, "Dr. Elena Vasquez")],
        planningHorizon={"start": "2026-06-15T07:00:00Z", "end": "2026-06-15T15:00:00Z"},
    )
    surgeon_sched_urn = bb.add(surgeon_schedule, label="surgeon_schedule")
    bb.add(
        Slot(
            schedule=_ref(surgeon_sched_urn),
            status="busy",
            start="2026-06-15T07:00:00Z",
            end="2026-06-15T15:00:00Z",
            extension=[shift_type_extension(SHIFT_PRIMARY)],
        ),
        label="surgeon_slot",
    )

    # Charge nurse shift: 06:00 - 18:00
    cn_schedule = Schedule(
        active=True,
        actor=[_ref(charge_nurse_role_urn, "James Okafor")],
        planningHorizon={"start": "2026-06-15T06:00:00Z", "end": "2026-06-15T18:00:00Z"},
    )
    cn_sched_urn = bb.add(cn_schedule, label="charge_nurse_schedule")
    bb.add(
        Slot(
            schedule=_ref(cn_sched_urn),
            status="busy",
            start="2026-06-15T06:00:00Z",
            end="2026-06-15T18:00:00Z",
            extension=[shift_type_extension(SHIFT_PRIMARY)],
        ),
        label="charge_nurse_slot",
    )

    # Anesthesiologist shift: 06:30 - 16:00
    anesth_schedule = Schedule(
        active=True,
        actor=[_ref(anesthesiologist_role_urn, "Dr. Soo-Jin Park")],
        planningHorizon={"start": "2026-06-15T06:30:00Z", "end": "2026-06-15T16:00:00Z"},
    )
    anesth_sched_urn = bb.add(anesth_schedule, label="anesthesiologist_schedule")
    bb.add(
        Slot(
            schedule=_ref(anesth_sched_urn),
            status="busy",
            start="2026-06-15T06:30:00Z",
            end="2026-06-15T16:00:00Z",
            extension=[shift_type_extension(SHIFT_PRIMARY)],
        ),
        label="anesthesiologist_slot",
    )

    # -- ServiceRequest (ordered TKA) ------------------------------------------
    # Verified: SNOMED 609588000 "Total knee arthroplasty" (active)
    service_request = ServiceRequest(
        status="active",
        intent="order",
        code=_cc(_snomed("609588000", "Total knee arthroplasty")),
        subject=_ref(patient_urn, "Margaret Thompson"),
        requester=_ref(surgeon_role_urn, "Dr. Elena Vasquez"),
        reasonReference=[_ref(condition_urn)],
    )
    service_request_urn = bb.add(service_request, label="service_request")

    # -- Appointment -----------------------------------------------------------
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
        start="2026-06-15T07:30:00Z",
        end="2026-06-15T10:30:00Z",
        slot=[_ref(slot_urn)],
        basedOn=[_ref(service_request_urn)],
        participant=[
            AppointmentParticipant(
                actor=_ref(patient_urn, "Margaret Thompson"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(or_location_urn, "OR Suite 3"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(surgeon_role_urn, "Dr. Elena Vasquez"),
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
                actor=_ref(anesthesiologist_role_urn, "Dr. Soo-Jin Park"),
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
                actor=_ref(charge_nurse_role_urn, "James Okafor"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(scrub_tech_role_urn, "Wei Chen"),
                required="required",
                status="accepted",
            ),
            AppointmentParticipant(
                actor=_ref(vendor_rep_role_urn, "David Mitchell"),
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
                "individual": _ref(surgeon_role_urn, "Dr. Elena Vasquez").dict(),
                "type": [_pprf_type],
            },
            {
                "individual": _ref(anesthesiologist_role_urn, "Dr. Soo-Jin Park").dict(),
                "type": [_sprf_type],
            },
        ],
        location=[{"location": _ref(or_location_urn, "OR Suite 3").dict(), "status": "planned"}],
        extension=[surgical_phase_extension(PHASE_PRE_OP)],
    )
    bb.add(encounter, label="encounter")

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
        category=[
            CodeableConcept(
                coding=[Coding(system=OBS_CATEGORY_SYSTEM, code="vital-signs")]
            )
        ],
        code=CodeableConcept(
            coding=[_loinc("85354-9", "Blood pressure panel")]
        ),
        subject=_ref(patient_urn),
        component=[
            {
                "code": {
                    "coding": [
                        {"system": LOINC, "code": "8480-6", "display": "Systolic BP"}
                    ]
                },
                "valueQuantity": {
                    "value": 138, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"
                },
            },
            {
                "code": {
                    "coding": [
                        {"system": LOINC, "code": "8462-4", "display": "Diastolic BP"}
                    ]
                },
                "valueQuantity": {
                    "value": 82, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"
                },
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

    return bb.build(), bb.labels
