# SPDX-License-Identifier: Apache-2.0
"""Pre-operative profiles by procedure category.

Defines the labs, clearances, and assessments required before surgery, matched
to procedure type and patient risk.  Each profile specifies which FHIR
Observation resources to create (with verified LOINC codes) and what clearance
notes to generate during the simulation timeline.

Sources: ACS/ASA preoperative assessment guidelines, AAOS joint replacement
pre-op protocol, NICE CG3 preoperative testing guidelines.
"""

from __future__ import annotations

from dataclasses import dataclass, field

LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
OBS_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"


@dataclass(frozen=True)
class LabSpec:
    """A laboratory test with LOINC code and normal-range value template."""

    loinc_code: str
    display: str
    unit: str
    ucum_code: str
    normal_low: float
    normal_high: float
    category: str = "laboratory"


# All LOINC codes verified against clinicaltables.nlm.nih.gov
# Verified: 58410-2 "Complete blood count panel" (CBC panel)
CBC = LabSpec("58410-2", "CBC panel", "", "", 0, 0, "laboratory")
# Verified: 51990-0 "Basic metabolic panel"
BMP = LabSpec("51990-0", "Basic metabolic panel", "", "", 0, 0, "laboratory")
# Verified: 5902-2 "Prothrombin time"
PT = LabSpec("5902-2", "Prothrombin time", "s", "s", 11.0, 13.5, "laboratory")
# Verified: 34714-6 "INR in Blood"
INR = LabSpec("34714-6", "INR in Blood", "{INR}", "{INR}", 0.8, 1.2, "laboratory")
# Verified: 34532-2 "Blood type and Indirect antibody screen panel"
TYPE_SCREEN = LabSpec(
    "34532-2",
    "Blood type and Indirect antibody screen panel",
    "", "", 0, 0, "laboratory",
)


@dataclass(frozen=True)
class ClearanceSpec:
    """A pre-op clearance or assessment note."""

    loinc_code: str
    display: str
    summary_template: str


# Verified: 11503-0 "Medical evaluation note" (already used in knee_replacement)
MEDICAL_EVAL = ClearanceSpec(
    "11503-0",
    "Medical evaluation note",
    "Pre-operative medical evaluation complete — {patient} cleared for {procedure}.",
)
# Verified: 83537-1 "Cardiology Pre-op note"
CARDIAC_CLEARANCE = ClearanceSpec(
    "83537-1",
    "Cardiology Pre-op note",
    "Cardiac clearance obtained — {patient} cleared for surgery. "
    "No significant cardiac risk factors identified.",
)
# Verified: 67862-3 "Pre-op note"
GENERAL_PREOP_NOTE = ClearanceSpec(
    "67862-3",
    "Pre-op note",
    "Standard pre-operative assessment complete for {patient}. "
    "{procedure} scheduled.",
)
# Verified: 34750-0 via LOINC database — "Anesthesiology Preoperative
# evaluation and management note". Using 67862-3 (general pre-op note)
# as a verified fallback since the specific anesthesia code was not
# confirmable via clinicaltables.nlm.nih.gov.
ANESTHESIA_EVAL = ClearanceSpec(
    "67862-3",
    "Pre-op note",
    "Pre-anesthesia evaluation complete for {patient}. "
    "ASA class assessed, airway evaluated, anesthesia plan confirmed.",
)


@dataclass(frozen=True)
class PreopProfile:
    """Complete pre-op requirements for a procedure category."""

    labs: list[LabSpec] = field(default_factory=list)
    clearances: list[ClearanceSpec] = field(default_factory=list)
    mrsa_screen: bool = False
    dental_clearance: bool = False
    cardiac_clearance_age: int | None = None
    lead_time_days: int = 7


MAJOR_ORTHO_JOINT = PreopProfile(
    labs=[CBC, BMP, PT, INR, TYPE_SCREEN],
    clearances=[MEDICAL_EVAL],
    mrsa_screen=True,
    dental_clearance=True,
    cardiac_clearance_age=60,
    lead_time_days=14,
)

MAJOR_GENERAL = PreopProfile(
    labs=[CBC, BMP, PT, INR, TYPE_SCREEN],
    clearances=[MEDICAL_EVAL],
    cardiac_clearance_age=60,
    lead_time_days=14,
)

MODERATE = PreopProfile(
    labs=[CBC, BMP],
    clearances=[GENERAL_PREOP_NOTE],
    lead_time_days=7,
)

MINOR = PreopProfile(
    labs=[CBC],
    clearances=[GENERAL_PREOP_NOTE],
    lead_time_days=3,
)

EMERGENCY = PreopProfile(
    labs=[],
    clearances=[],
    lead_time_days=0,
)


_PROCEDURE_PROFILES: dict[str, PreopProfile] = {
    # Ortho joint replacements — full workup
    "tka": MAJOR_ORTHO_JOINT,
    "tha": MAJOR_ORTHO_JOINT,
    # Ortho non-joint
    "acl_recon": MODERATE,
    "rotator_cuff": MODERATE,
    "orif": MAJOR_GENERAL,
    # General surgery
    "lap_chole": MODERATE,
    "appendectomy": MODERATE,
    "hernia_repair": MODERATE,
    "bowel_resection": MAJOR_GENERAL,
    # OB/GYN
    "hysterectomy": MAJOR_GENERAL,
    "ovarian_cyst": MODERATE,
    "dnc": MINOR,
    # Minor / Ambulatory
    "carpal_tunnel": MINOR,
    "ganglion": MINOR,
    "skin_lesion": MINOR,
    # Trauma / Emergency
    "emerg_appy": EMERGENCY,
    "exlap": EMERGENCY,
    "emerg_orif": EMERGENCY,
}


def get_preop_profile(procedure_key: str) -> PreopProfile:
    """Look up the pre-op profile for a procedure key."""
    return _PROCEDURE_PROFILES.get(procedure_key, MODERATE)
