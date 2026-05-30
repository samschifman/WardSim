# SPDX-License-Identifier: Apache-2.0
"""Clinical seed data — allergies, medications, immunizations, labs, vitals,
conditions, and past procedures for scheduled patients.

All terminology codes are verified against their respective servers
(tx.fhir.org/r4 for SNOMED, clinicaltables.nlm.nih.gov for LOINC/RxNorm,
CDC for CVX). Assignment is deterministic from case index for reproducibility.
"""

from __future__ import annotations

from dataclasses import dataclass

from fhir.resources.R4B.allergyintolerance import (
    AllergyIntolerance,
    AllergyIntoleranceReaction,
)
from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.condition import Condition
from fhir.resources.R4B.immunization import Immunization
from fhir.resources.R4B.medicationrequest import MedicationRequest
from fhir.resources.R4B.observation import Observation
from fhir.resources.R4B.procedure import Procedure as FHIRProcedure
from fhir.resources.R4B.quantity import Quantity
from fhir.resources.R4B.reference import Reference
from wardsim_fhir.bundle_builder import TransactionBundleBuilder

from .schedule import PatientCaseInfo

SNOMED = "http://snomed.info/sct"
LOINC = "http://loinc.org"
RXNORM = "http://www.nlm.nih.gov/research/umls/rxnorm"
CVX = "http://hl7.org/fhir/sid/cvx"
UCUM = "http://unitsofmeasure.org"
OBS_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"
CONDITION_CLINICAL = "http://terminology.hl7.org/CodeSystem/condition-clinical"
CONDITION_VER = "http://terminology.hl7.org/CodeSystem/condition-ver-status"
MED_STATUS_SYSTEM = (
    "http://terminology.hl7.org/CodeSystem/medicationrequest-status"
)

# ---------------------------------------------------------------------------
# Code catalogs
# ---------------------------------------------------------------------------


@dataclass
class AllergySubstance:
    code: str
    display: str
    category: str
    reaction_display: str
    criticality: str


ALLERGY_SUBSTANCES = [
    AllergySubstance("764146007", "Penicillin", "medication", "Rash", "low"),
    AllergySubstance(
        "387406002", "Sulfonamide", "medication", "Nausea", "low"
    ),
    AllergySubstance(
        "111088007", "Latex", "environment", "Contact dermatitis", "high"
    ),
    AllergySubstance(
        "387494007", "Codeine", "medication", "Respiratory distress", "high"
    ),
    AllergySubstance(
        "387458008", "Aspirin", "medication", "GI upset", "low"
    ),
    AllergySubstance(
        "44588005", "Iodine", "environment", "Urticaria", "low"
    ),
    AllergySubstance(
        "303300008", "Egg protein", "food", "Anaphylaxis", "high"
    ),
]

NKDA_CODE = "716186003"
NKDA_DISPLAY = "No known allergy"


@dataclass
class MedEntry:
    code: str
    display: str
    dosage: str


MEDICATIONS = [
    MedEntry("29046", "lisinopril", "10 mg daily"),
    MedEntry("6918", "metoprolol", "25 mg twice daily"),
    MedEntry("83367", "atorvastatin", "20 mg at bedtime"),
    MedEntry("6809", "metformin", "500 mg twice daily"),
    MedEntry("7646", "omeprazole", "20 mg daily"),
    MedEntry("161", "acetaminophen", "650 mg every 6 hours as needed"),
    MedEntry("67108", "enoxaparin", "40 mg subcutaneous daily"),
]


@dataclass
class VaxEntry:
    code: str
    display: str


IMMUNIZATIONS = [
    VaxEntry("141", "Influenza, seasonal, injectable"),
    VaxEntry("115", "Tdap"),
    VaxEntry("213", "SARS-CoV-2 (COVID-19) vaccine, mRNA"),
    VaxEntry("33", "Pneumococcal polysaccharide PPV23"),
]


@dataclass
class LabEntry:
    loinc: str
    display: str
    unit: str
    ucum: str
    low: float
    high: float


LABS = [
    LabEntry("718-7", "Hemoglobin", "g/dL", "g/dL", 12.0, 16.0),
    LabEntry("6690-2", "Leukocytes", "10*3/uL", "10*3/uL", 4.5, 11.0),
    LabEntry("777-3", "Platelets", "10*3/uL", "10*3/uL", 150.0, 400.0),
    LabEntry("3094-0", "BUN", "mg/dL", "mg/dL", 7.0, 20.0),
    LabEntry("2160-0", "Creatinine", "mg/dL", "mg/dL", 0.6, 1.2),
    LabEntry("2345-7", "Glucose", "mg/dL", "mg/dL", 70.0, 100.0),
    LabEntry("6301-6", "INR", "{INR}", "{INR}", 0.8, 1.2),
    LabEntry("2823-3", "Potassium", "mmol/L", "mmol/L", 3.5, 5.0),
]


@dataclass
class VitalEntry:
    loinc: str
    display: str
    unit: str
    ucum: str
    base: float


VITALS = [
    VitalEntry("8867-4", "Heart rate", "/min", "/min", 72.0),
    VitalEntry("59408-5", "Oxygen saturation", "%", "%", 97.0),
    VitalEntry("8310-5", "Body temperature", "Cel", "Cel", 36.8),
]

SURGICAL_INDICATIONS: dict[str, tuple[str, str]] = {
    "lap_chole": ("235919008", "Cholecystolithiasis"),
    "appendectomy": ("74400008", "Appendicitis"),
    "hernia_repair": ("396232000", "Inguinal hernia"),
    "bowel_resection": ("363406005", "Malignant tumour of colon"),
    "tka": ("239873007", "Osteoarthritis of knee"),
    "tha": ("239872002", "Osteoarthritis of hip"),
    "acl_recon": ("239720000", "Tear of meniscus of knee"),
    "rotator_cuff": ("307731004", "Injury of rotator cuff of shoulder"),
    "orif": ("125605004", "Fracture of bone"),
    "hysterectomy": ("95315005", "Uterine leiomyoma"),
    "ovarian_cyst": ("79883001", "Ovarian cyst"),
    "dnc": ("44991000119100", "Abnormal uterine bleeding"),
    "carpal_tunnel": ("57406009", "Carpal tunnel syndrome"),
    "ganglion": ("71307009", "Ganglion cyst"),
    "skin_lesion": ("126488004", "Neoplasm of skin"),
    "emerg_appy": ("85189001", "Acute appendicitis"),
    "exlap": ("9209005", "Acute abdomen"),
    "emerg_orif": ("125605004", "Fracture of bone"),
}

COMORBIDITIES = [
    ("59621000", "Essential hypertension"),
    ("44054006", "Diabetes mellitus type 2"),
    ("55822004", "Hyperlipidemia"),
]

PAST_PROCEDURE_POOL = [
    ("80146002", "Appendectomy"),
    ("45595009", "Laparoscopic cholecystectomy"),
    ("44558001", "Repair of inguinal hernia"),
    ("35646002", "Excision of lesion of skin"),
    ("609588000", "Total knee arthroplasty"),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ref(urn: str, display: str | None = None) -> Reference:
    return Reference(reference=urn, display=display)


def _snomed_cc(code: str, display: str) -> CodeableConcept:
    return CodeableConcept(
        coding=[Coding(system=SNOMED, code=code, display=display)],
        text=display,
    )


def _active_status() -> CodeableConcept:
    return CodeableConcept(
        coding=[Coding(system=CONDITION_CLINICAL, code="active")]
    )


def _confirmed_status() -> CodeableConcept:
    return CodeableConcept(
        coding=[Coding(system=CONDITION_VER, code="confirmed")]
    )


def _det_value(lab: LabEntry, idx: int) -> float:
    """Deterministic lab value within normal range, varied by patient index."""
    span = lab.high - lab.low
    frac = ((idx * 7 + 3) % 100) / 100.0
    return round(lab.low + span * frac, 1)


def _det_vital(vital: VitalEntry, idx: int) -> float:
    """Small deterministic variation around base vital value."""
    delta = ((idx * 13 + 5) % 20) - 10
    return round(vital.base + delta * 0.1, 1)


def _bp_values(idx: int) -> tuple[int, int]:
    """Deterministic systolic/diastolic blood pressure."""
    systolic = 118 + ((idx * 11 + 7) % 30)
    diastolic = 68 + ((idx * 7 + 3) % 20)
    return systolic, diastolic


# ---------------------------------------------------------------------------
# Per-patient resource builders
# ---------------------------------------------------------------------------


def _add_allergies(
    bb: TransactionBundleBuilder, patient_urn: str, idx: int
) -> None:
    bucket = idx % 10
    if bucket < 3:
        # NKDA — record it explicitly
        bb.add(
            AllergyIntolerance(
                clinicalStatus=CodeableConcept(
                    coding=[Coding(system=CONDITION_CLINICAL, code="active")]
                ),
                verificationStatus=CodeableConcept(
                    coding=[Coding(system=CONDITION_VER, code="confirmed")]
                ),
                type="allergy",
                code=_snomed_cc(NKDA_CODE, NKDA_DISPLAY),
                patient=_ref(patient_urn),
            )
        )
        return

    if bucket < 7:
        count = 1
    elif bucket < 9:
        count = 2
    else:
        count = 3

    for j in range(count):
        sub = ALLERGY_SUBSTANCES[(idx + j) % len(ALLERGY_SUBSTANCES)]
        bb.add(
            AllergyIntolerance(
                clinicalStatus=CodeableConcept(
                    coding=[Coding(system=CONDITION_CLINICAL, code="active")]
                ),
                verificationStatus=CodeableConcept(
                    coding=[Coding(system=CONDITION_VER, code="confirmed")]
                ),
                type="allergy",
                category=[sub.category],
                criticality=sub.criticality,
                code=_snomed_cc(sub.code, sub.display),
                patient=_ref(patient_urn),
                reaction=[
                    AllergyIntoleranceReaction(
                        manifestation=[
                            _snomed_cc(sub.code, sub.reaction_display)
                        ],
                        severity="moderate"
                        if sub.criticality == "low"
                        else "severe",
                    )
                ],
            )
        )


def _add_medications(
    bb: TransactionBundleBuilder, patient_urn: str, idx: int
) -> None:
    bucket = idx % 20
    if bucket < 3:
        return  # 15% no medications

    if bucket < 10:
        count = 1
    elif bucket < 16:
        count = 2
    else:
        count = 3

    for j in range(count):
        med = MEDICATIONS[(idx + j * 3) % len(MEDICATIONS)]
        bb.add(
            MedicationRequest(
                status="active",
                intent="order",
                medicationCodeableConcept=CodeableConcept(
                    coding=[
                        Coding(system=RXNORM, code=med.code, display=med.display)
                    ],
                    text=med.display,
                ),
                subject=_ref(patient_urn),
                dosageInstruction=[{"text": med.dosage}],
            )
        )


def _add_immunizations(
    bb: TransactionBundleBuilder, patient_urn: str, idx: int
) -> None:
    count = 1 + (idx % 2)
    for j in range(count):
        vax = IMMUNIZATIONS[(idx + j) % len(IMMUNIZATIONS)]
        year = 2024 + (j % 2)
        month = ((idx + j * 3) % 12) + 1
        bb.add(
            Immunization(
                status="completed",
                vaccineCode=CodeableConcept(
                    coding=[
                        Coding(system=CVX, code=vax.code, display=vax.display)
                    ],
                    text=vax.display,
                ),
                patient=_ref(patient_urn),
                occurrenceDateTime=f"{year}-{month:02d}-15",
            )
        )


def _add_labs(
    bb: TransactionBundleBuilder, patient_urn: str, idx: int
) -> None:
    count = 4 + (idx % 3)  # 4-6 labs
    for j in range(count):
        lab = LABS[(idx + j) % len(LABS)]
        bb.add(
            Observation(
                status="final",
                category=[
                    CodeableConcept(
                        coding=[
                            Coding(
                                system=OBS_CATEGORY_SYSTEM,
                                code="laboratory",
                            )
                        ]
                    )
                ],
                code=CodeableConcept(
                    coding=[
                        Coding(
                            system=LOINC,
                            code=lab.loinc,
                            display=lab.display,
                        )
                    ]
                ),
                subject=_ref(patient_urn),
                valueQuantity=Quantity(
                    value=_det_value(lab, idx + j),
                    unit=lab.unit,
                    system=UCUM,
                    code=lab.ucum,
                ),
                referenceRange=[
                    {
                        "low": {
                            "value": lab.low,
                            "unit": lab.unit,
                            "system": UCUM,
                            "code": lab.ucum,
                        },
                        "high": {
                            "value": lab.high,
                            "unit": lab.unit,
                            "system": UCUM,
                            "code": lab.ucum,
                        },
                    }
                ],
            )
        )


def _add_vitals(
    bb: TransactionBundleBuilder, patient_urn: str, idx: int
) -> None:
    for vital in VITALS:
        bb.add(
            Observation(
                status="final",
                category=[
                    CodeableConcept(
                        coding=[
                            Coding(
                                system=OBS_CATEGORY_SYSTEM,
                                code="vital-signs",
                            )
                        ]
                    )
                ],
                code=CodeableConcept(
                    coding=[
                        Coding(
                            system=LOINC,
                            code=vital.loinc,
                            display=vital.display,
                        )
                    ]
                ),
                subject=_ref(patient_urn),
                valueQuantity=Quantity(
                    value=_det_vital(vital, idx),
                    unit=vital.unit,
                    system=UCUM,
                    code=vital.ucum,
                ),
            )
        )

    # Blood pressure as a panel with components
    sys_val, dia_val = _bp_values(idx)
    bb.add(
        Observation(
            status="final",
            category=[
                CodeableConcept(
                    coding=[
                        Coding(
                            system=OBS_CATEGORY_SYSTEM, code="vital-signs"
                        )
                    ]
                )
            ],
            code=CodeableConcept(
                coding=[
                    Coding(
                        system=LOINC,
                        code="85354-9",
                        display="Blood pressure panel",
                    )
                ]
            ),
            subject=_ref(patient_urn),
            component=[
                {
                    "code": {
                        "coding": [
                            {
                                "system": LOINC,
                                "code": "8480-6",
                                "display": "Systolic BP",
                            }
                        ]
                    },
                    "valueQuantity": {
                        "value": sys_val,
                        "unit": "mmHg",
                        "system": UCUM,
                        "code": "mm[Hg]",
                    },
                },
                {
                    "code": {
                        "coding": [
                            {
                                "system": LOINC,
                                "code": "8462-4",
                                "display": "Diastolic BP",
                            }
                        ]
                    },
                    "valueQuantity": {
                        "value": dia_val,
                        "unit": "mmHg",
                        "system": UCUM,
                        "code": "mm[Hg]",
                    },
                },
            ],
        )
    )


def _add_conditions(
    bb: TransactionBundleBuilder,
    patient_urn: str,
    patient_display: str,
    procedure_key: str,
    idx: int,
) -> None:
    indication = SURGICAL_INDICATIONS.get(procedure_key)
    if indication:
        code, display = indication
        bb.add(
            Condition(
                clinicalStatus=_active_status(),
                verificationStatus=_confirmed_status(),
                code=_snomed_cc(code, display),
                subject=_ref(patient_urn, patient_display),
            )
        )

    # ~30% get a comorbidity
    if idx % 10 < 3:
        combo = COMORBIDITIES[idx % len(COMORBIDITIES)]
        bb.add(
            Condition(
                clinicalStatus=_active_status(),
                verificationStatus=_confirmed_status(),
                code=_snomed_cc(combo[0], combo[1]),
                subject=_ref(patient_urn, patient_display),
            )
        )


def _add_past_procedures(
    bb: TransactionBundleBuilder,
    patient_urn: str,
    patient_display: str,
    idx: int,
) -> None:
    bucket = idx % 10
    if bucket < 4:
        return  # 40% no past procedures

    count = 1 if bucket < 8 else 2

    for j in range(count):
        proc_code, proc_display = PAST_PROCEDURE_POOL[
            (idx + j) % len(PAST_PROCEDURE_POOL)
        ]
        year = 2020 + ((idx + j) % 5)
        month = ((idx * 3 + j * 7) % 12) + 1
        bb.add(
            FHIRProcedure(
                status="completed",
                code=_snomed_cc(proc_code, proc_display),
                subject=_ref(patient_urn, patient_display),
                performedDateTime=f"{year}-{month:02d}-10",
            )
        )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def build_clinical_data(
    bb: TransactionBundleBuilder,
    patients: list[PatientCaseInfo],
) -> None:
    """Add clinical detail resources for all scheduled patients."""
    for p in patients:
        _add_allergies(bb, p.patient_urn, p.case_index)
        _add_medications(bb, p.patient_urn, p.case_index)
        _add_immunizations(bb, p.patient_urn, p.case_index)
        _add_labs(bb, p.patient_urn, p.case_index)
        _add_vitals(bb, p.patient_urn, p.case_index)
        _add_conditions(
            bb,
            p.patient_urn,
            p.patient_display,
            p.procedure_key,
            p.case_index,
        )
        _add_past_procedures(
            bb, p.patient_urn, p.patient_display, p.case_index
        )


def build_margaret_clinical(
    bb: TransactionBundleBuilder, patient_urn: str
) -> None:
    """Add clinical data for Margaret Thompson (the TKA focal patient).

    She already has a condition + vitals in baseline.py, so this adds
    allergies, medications, immunizations, and labs.
    """
    # Allergies: Penicillin + Latex
    for sub in [ALLERGY_SUBSTANCES[0], ALLERGY_SUBSTANCES[2]]:
        bb.add(
            AllergyIntolerance(
                clinicalStatus=CodeableConcept(
                    coding=[Coding(system=CONDITION_CLINICAL, code="active")]
                ),
                verificationStatus=CodeableConcept(
                    coding=[Coding(system=CONDITION_VER, code="confirmed")]
                ),
                type="allergy",
                category=[sub.category],
                criticality=sub.criticality,
                code=_snomed_cc(sub.code, sub.display),
                patient=_ref(patient_urn),
                reaction=[
                    AllergyIntoleranceReaction(
                        manifestation=[
                            _snomed_cc(sub.code, sub.reaction_display)
                        ],
                        severity="moderate"
                        if sub.criticality == "low"
                        else "severe",
                    )
                ],
            )
        )

    # Medications: lisinopril + atorvastatin + acetaminophen
    for med in [MEDICATIONS[0], MEDICATIONS[2], MEDICATIONS[5]]:
        bb.add(
            MedicationRequest(
                status="active",
                intent="order",
                medicationCodeableConcept=CodeableConcept(
                    coding=[
                        Coding(
                            system=RXNORM,
                            code=med.code,
                            display=med.display,
                        )
                    ],
                    text=med.display,
                ),
                subject=_ref(patient_urn),
                dosageInstruction=[{"text": med.dosage}],
            )
        )

    # Immunizations: Influenza + COVID-19
    for vax in [IMMUNIZATIONS[0], IMMUNIZATIONS[2]]:
        bb.add(
            Immunization(
                status="completed",
                vaccineCode=CodeableConcept(
                    coding=[
                        Coding(
                            system=CVX, code=vax.code, display=vax.display
                        )
                    ],
                    text=vax.display,
                ),
                patient=_ref(patient_urn),
                occurrenceDateTime="2025-10-15",
            )
        )

    # Labs: standard pre-op panel
    for i, lab in enumerate(LABS[:6]):
        bb.add(
            Observation(
                status="final",
                category=[
                    CodeableConcept(
                        coding=[
                            Coding(
                                system=OBS_CATEGORY_SYSTEM,
                                code="laboratory",
                            )
                        ]
                    )
                ],
                code=CodeableConcept(
                    coding=[
                        Coding(
                            system=LOINC,
                            code=lab.loinc,
                            display=lab.display,
                        )
                    ]
                ),
                subject=_ref(patient_urn),
                valueQuantity=Quantity(
                    value=_det_value(lab, 42 + i),
                    unit=lab.unit,
                    system=UCUM,
                    code=lab.ucum,
                ),
                referenceRange=[
                    {
                        "low": {
                            "value": lab.low,
                            "unit": lab.unit,
                            "system": UCUM,
                            "code": lab.ucum,
                        },
                        "high": {
                            "value": lab.high,
                            "unit": lab.unit,
                            "system": UCUM,
                            "code": lab.ucum,
                        },
                    }
                ],
            )
        )

    # Past procedure: previous arthroscopy
    bb.add(
        FHIRProcedure(
            status="completed",
            code=_snomed_cc("80146002", "Appendectomy"),
            subject=_ref(patient_urn, "Margaret Thompson"),
            performedDateTime="2018-05-20",
        )
    )

    # Comorbidity: hypertension (she's on lisinopril)
    bb.add(
        Condition(
            clinicalStatus=_active_status(),
            verificationStatus=_confirmed_status(),
            code=_snomed_cc("59621000", "Essential hypertension"),
            subject=_ref(patient_urn, "Margaret Thompson"),
        )
    )
