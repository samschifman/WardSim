# SPDX-License-Identifier: Apache-2.0
"""OR schedule generator — case definitions and FHIR resource factory.

Defines a 4-week surgical schedule for Riverside Medical Center (June 1–29,
2026) and generates FHIR resources (Patient, Appointment, Encounter, Slot)
for each case. The data-driven design supports future randomization.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fhir.resources.R4B.appointment import Appointment, AppointmentParticipant
from fhir.resources.R4B.codeableconcept import CodeableConcept
from fhir.resources.R4B.coding import Coding
from fhir.resources.R4B.encounter import Encounter
from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.identifier import Identifier
from fhir.resources.R4B.patient import Patient
from fhir.resources.R4B.reference import Reference
from fhir.resources.R4B.slot import Slot
from wardsim_fhir.bundle_builder import TransactionBundleBuilder
from wardsim_fhir.extensions import SHIFT_PRIMARY, shift_type_extension
from wardsim_fhir.tz import local_offset_str

from .hospital import HospitalInfra
from .staff import StaffRoster

SNOMED = "http://snomed.info/sct"
PARTICIPANT_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ParticipationType"
SERVICE_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/service-type"
TKA_DATE = "2026-06-15"


@dataclass
class PatientCaseInfo:
    """Info collected during schedule generation for clinical data attachment."""

    patient_urn: str
    patient_display: str
    case_index: int
    procedure_key: str
    gender: str
    birth_year: int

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


# ---------------------------------------------------------------------------
# Procedure catalog
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProcedureType:
    """A surgical procedure template."""

    name: str
    snomed_code: str
    snomed_display: str
    duration_h: float
    category: str


# All SNOMED codes verified against tx.fhir.org/r4
PROCEDURES = {
    # General Surgery
    # Verified: 45595009 "Laparoscopic cholecystectomy" (active, tx.fhir.org)
    "lap_chole": ProcedureType(
        "Laparoscopic cholecystectomy", "45595009", "Laparoscopic cholecystectomy", 1.5, "general"
    ),
    # Verified: 80146002 "Appendectomy" (active, tx.fhir.org)
    "appendectomy": ProcedureType("Appendectomy", "80146002", "Appendectomy", 1.5, "general"),
    # Verified: 44558001 "Repair of inguinal hernia" (active, tx.fhir.org)
    "hernia_repair": ProcedureType(
        "Inguinal hernia repair", "44558001", "Repair of inguinal hernia", 1.5, "general"
    ),
    # Verified: 23968004 "Excision of large intestine" (active, HEDIS value sets)
    "bowel_resection": ProcedureType(
        "Bowel resection", "23968004", "Excision of large intestine", 3.0, "general"
    ),
    # Orthopedics
    # Verified: 609588000 "Total knee arthroplasty" (active, tx.fhir.org)
    "tka": ProcedureType(
        "Total knee arthroplasty", "609588000", "Total knee arthroplasty", 3.0, "ortho"
    ),
    # Verified: 52734007 "Total replacement of hip" (active, tx.fhir.org)
    "tha": ProcedureType(
        "Total hip arthroplasty", "52734007", "Total replacement of hip", 2.5, "ortho"
    ),
    # Verified: 239828003 "Reconstruction of anterior cruciate ligament" (findacode.com)
    "acl_recon": ProcedureType(
        "ACL reconstruction",
        "239828003",
        "Reconstruction of anterior cruciate ligament",
        2.0,
        "ortho",
    ),
    # Verified: 90655004 "Repair of rotator cuff" (BioPortal)
    "rotator_cuff": ProcedureType(
        "Rotator cuff repair", "90655004", "Repair of rotator cuff", 2.0, "ortho"
    ),
    # Verified: 57470004 "ORIF fracture fixation" (findacode.com)
    "orif": ProcedureType(
        "ORIF fracture fixation",
        "57470004",
        "Open reduction of fracture with internal fixation",
        2.5,
        "ortho",
    ),
    # OB/GYN
    # Verified: 236886002 "Hysterectomy" (active, tx.fhir.org)
    "hysterectomy": ProcedureType("Hysterectomy", "236886002", "Hysterectomy", 2.5, "obgyn"),
    # 29827000 "Excision of cyst of ovary" (SNOMED browser)
    "ovarian_cyst": ProcedureType(
        "Ovarian cystectomy", "29827000", "Excision of cyst of ovary", 1.5, "obgyn"
    ),
    # Verified: 11401008 "Dilation and curettage of uterus" (findacode.com, BioPortal)
    "dnc": ProcedureType(
        "Dilation and curettage", "11401008", "Dilation and curettage of uterus", 0.75, "obgyn"
    ),
    # Minor / Ambulatory
    # Verified: 171841007 "Endoscopic carpal tunnel release" (findacode.com)
    "carpal_tunnel": ProcedureType(
        "Carpal tunnel release", "171841007", "Endoscopic carpal tunnel release", 0.5, "minor"
    ),
    # Verified: 70163005 "Excision of ganglion cyst" (BioPortal)
    "ganglion": ProcedureType(
        "Ganglion cyst excision", "70163005", "Excision of ganglion cyst", 0.5, "minor"
    ),
    # Verified: 35646002 "Excision of lesion of skin" (active, tx.fhir.org)
    "skin_lesion": ProcedureType(
        "Skin lesion excision", "35646002", "Excision of lesion of skin", 0.5, "minor"
    ),
    # Trauma / Emergency
    # Verified: 80146002 "Appendectomy" (active, tx.fhir.org)
    "emerg_appy": ProcedureType(
        "Emergency appendectomy", "80146002", "Appendectomy", 1.5, "trauma"
    ),
    # Verified: 74770008 "Exploratory laparotomy" (findacode.com)
    "exlap": ProcedureType(
        "Exploratory laparotomy", "74770008", "Exploratory laparotomy", 3.0, "trauma"
    ),
    # Verified: 57470004 "Open reduction of fracture with internal fixation" (findacode.com)
    "emerg_orif": ProcedureType(
        "Emergency ORIF",
        "57470004",
        "Open reduction of fracture with internal fixation",
        2.5,
        "trauma",
    ),
}

# ---------------------------------------------------------------------------
# Patient name pool
# ---------------------------------------------------------------------------

FIRST_NAMES_F = [
    "Alice",
    "Barbara",
    "Catherine",
    "Diana",
    "Emily",
    "Fatima",
    "Grace",
    "Helen",
    "Irene",
    "Julia",
    "Karen",
    "Linda",
    "Maria",
    "Nancy",
    "Olivia",
    "Priya",
    "Rachel",
    "Sandra",
    "Teresa",
    "Uma",
    "Victoria",
    "Wendy",
    "Xena",
    "Yasmin",
    "Zoe",
    "Amara",
    "Brenda",
    "Clara",
    "Donna",
    "Eva",
    "Fiona",
    "Gloria",
    "Holly",
    "Isabel",
    "Joyce",
    "Kelly",
    "Laura",
    "Megan",
    "Nina",
    "Paula",
    "Rosa",
    "Susan",
    "Tanya",
    "Vera",
]

FIRST_NAMES_M = [
    "Aaron",
    "Brian",
    "Carlos",
    "Daniel",
    "Edward",
    "Frank",
    "George",
    "Henry",
    "Ivan",
    "James",
    "Kevin",
    "Leonard",
    "Michael",
    "Nathan",
    "Oscar",
    "Patrick",
    "Robert",
    "Samuel",
    "Thomas",
    "Victor",
    "William",
    "Xavier",
    "Zachary",
    "Andre",
    "Benjamin",
    "Christopher",
    "Derek",
    "Eugene",
    "Frederick",
    "Gerald",
    "Howard",
    "Isaiah",
    "Jerome",
    "Kenneth",
    "Lawrence",
    "Marcus",
    "Nicholas",
    "Oliver",
    "Peter",
    "Quentin",
    "Raymond",
    "Stephen",
    "Timothy",
    "Vincent",
]

LAST_NAMES = [
    "Anderson",
    "Baker",
    "Clark",
    "Diaz",
    "Edwards",
    "Fisher",
    "Gonzalez",
    "Harris",
    "Ingram",
    "Jones",
    "King",
    "Lopez",
    "Miller",
    "Nelson",
    "Ortiz",
    "Perez",
    "Quinn",
    "Roberts",
    "Smith",
    "Taylor",
    "Underwood",
    "Valdez",
    "Walker",
    "Young",
    "Zhang",
    "Adams",
    "Bennett",
    "Campbell",
    "Douglas",
    "Evans",
    "Foster",
    "Green",
    "Hamilton",
    "Jackson",
    "Kelly",
    "Lewis",
    "Martinez",
    "Nguyen",
    "O'Brien",
    "Phillips",
    "Reed",
    "Simmons",
    "Turner",
    "Upton",
    "Vega",
    "Watson",
    "York",
]


# ---------------------------------------------------------------------------
# Case definition
# ---------------------------------------------------------------------------


@dataclass
class CaseDef:
    """A single surgical case in the schedule."""

    date: str
    or_key: str
    start_time: str
    procedure_key: str
    surgeon_key: str
    anesthesia_key: str
    circ_nurse_key: str
    scrub_tech_key: str


# ---------------------------------------------------------------------------
# Staff assignment helpers
# ---------------------------------------------------------------------------

OR_SURGEON_MAP: dict[str, dict[str, str]] = {
    "Mon": {
        "or_1": "patel",
        "or_2": "vasquez",
        "or_3": "kowalski",
        "or_4": "nakamura",
        "or_5": "kowalski",
    },
    "Tue": {
        "or_1": "patel",
        "or_2": "kowalski",
        "or_3": "patel",
        "or_4": "nakamura",
        "or_5": "kowalski",
    },
    "Wed": {
        "or_1": "kowalski",
        "or_2": "vasquez",
        "or_3": "patel",
        "or_4": "nakamura",
        "or_5": "kowalski",
    },
    "Thu": {
        "or_1": "patel",
        "or_2": "kowalski",
        "or_3": "kowalski",
        "or_4": "nakamura",
        "or_5": "kowalski",
    },
    "Fri": {
        "or_1": "kowalski",
        "or_2": "vasquez",
        "or_3": "patel",
        "or_4": "kowalski",
        "or_5": "kowalski",
    },
}

OR_ANESTHESIA_MAP: dict[str, str] = {
    "or_1": "park",
    "or_2": "park",
    "or_3": "park",
    "or_4": "franklin",
    "or_5": "franklin",
}

OR_CIRC_NURSE_MAP: dict[str, str] = {
    "or_1": "johnson",
    "or_2": "brown",
    "or_3": "garcia",
    "or_4": "lee",
    "or_5": "davis",
}

OR_SCRUB_TECH_MAP: dict[str, str] = {
    "or_1": "williams",
    "or_2": "chen",
    "or_3": "murphy",
    "or_4": "murphy",
    "or_5": "nguyen",
}


def _day_of_week(date_str: str) -> str:
    """Return 3-letter day name for a date string."""
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.strftime("%a")


def _is_weekday(date_str: str) -> bool:
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    return dt.weekday() < 5


# ---------------------------------------------------------------------------
# Procedure sequences for each OR on each block day type
# ---------------------------------------------------------------------------

OR_DAILY_CASES: dict[str, dict[str, list[tuple[str, str]]]] = {
    "Mon": {
        "or_1": [("07:30", "lap_chole"), ("10:00", "hernia_repair"), ("12:30", "appendectomy")],
        "or_2": [("07:30", "tha"), ("11:00", "rotator_cuff")],
        "or_3": [("07:30", "hernia_repair"), ("10:00", "skin_lesion"), ("11:30", "carpal_tunnel")],
        "or_4": [("07:30", "hysterectomy"), ("11:00", "dnc"), ("12:30", "ovarian_cyst")],
    },
    "Tue": {
        "or_1": [("07:30", "appendectomy"), ("10:00", "lap_chole"), ("12:30", "hernia_repair")],
        "or_2": [("07:30", "acl_recon"), ("10:30", "ganglion"), ("12:00", "carpal_tunnel")],
        "or_4": [("07:30", "ovarian_cyst"), ("10:00", "dnc"), ("11:30", "hysterectomy")],
    },
    "Wed": {
        "or_1": [("07:30", "bowel_resection"), ("11:30", "hernia_repair")],
        "or_2": [("07:30", "tka"), ("11:30", "rotator_cuff")],
        "or_3": [("07:30", "lap_chole"), ("10:00", "appendectomy")],
        "or_4": [("07:30", "hysterectomy"), ("11:00", "ovarian_cyst"), ("13:30", "dnc")],
    },
    "Thu": {
        "or_1": [("07:30", "lap_chole"), ("10:00", "hernia_repair"), ("12:30", "skin_lesion")],
        "or_2": [("07:30", "orif"), ("11:00", "carpal_tunnel"), ("12:30", "ganglion")],
        "or_3": [("07:30", "appendectomy"), ("10:00", "lap_chole")],
        "or_4": [("07:30", "dnc"), ("09:00", "ovarian_cyst"), ("11:30", "hysterectomy")],
    },
    "Fri": {
        "or_1": [("07:30", "hernia_repair"), ("10:00", "lap_chole")],
        "or_2": [("07:30", "tha"), ("11:00", "acl_recon")],
        "or_3": [("07:30", "appendectomy"), ("10:00", "skin_lesion"), ("11:30", "ganglion")],
        "or_4": [("08:00", "carpal_tunnel"), ("09:30", "skin_lesion")],
    },
}

# Occasional trauma/emergency cases for OR 5 (not every day)
OR5_EMERGENCY_DAYS: dict[str, list[tuple[str, str]]] = {
    "2026-06-03": [("14:30", "emerg_appy")],
    "2026-06-05": [("10:00", "emerg_orif")],
    "2026-06-07": [("16:00", "emerg_appy")],
    "2026-06-10": [("11:00", "emerg_orif")],
    "2026-06-12": [("09:00", "exlap")],
    "2026-06-15": [("14:00", "emerg_appy")],
    "2026-06-17": [("15:00", "emerg_orif")],
    "2026-06-19": [("13:00", "emerg_appy")],
    "2026-06-21": [("11:00", "emerg_orif")],
    "2026-06-24": [("10:00", "exlap")],
    "2026-06-26": [("14:00", "emerg_appy")],
    "2026-06-28": [("09:00", "emerg_orif")],
}

# Days when OR 5 runs an elective case (when no emergency scheduled early)
OR5_ELECTIVE_DAYS: dict[str, list[tuple[str, str]]] = {
    "2026-06-02": [("07:30", "hernia_repair")],
    "2026-06-04": [("07:30", "appendectomy")],
    "2026-06-06": [("07:30", "lap_chole")],
    "2026-06-09": [("07:30", "hernia_repair")],
    "2026-06-11": [("07:30", "skin_lesion"), ("09:00", "carpal_tunnel")],
    "2026-06-13": [("07:30", "lap_chole")],
    "2026-06-16": [("07:30", "appendectomy")],
    "2026-06-18": [("07:30", "hernia_repair")],
    "2026-06-20": [("07:30", "lap_chole")],
    "2026-06-23": [("07:30", "appendectomy")],
    "2026-06-25": [("07:30", "hernia_repair")],
    "2026-06-27": [("07:30", "skin_lesion")],
}


def _generate_case_schedule() -> list[CaseDef]:
    """Build the full 4-week case schedule from templates."""
    cases: list[CaseDef] = []

    start_date = datetime(2026, 6, 1, tzinfo=UTC)
    end_date = datetime(2026, 6, 30, tzinfo=UTC)

    current = start_date
    while current < end_date:
        date_str = current.strftime("%Y-%m-%d")
        dow = current.strftime("%a")

        if _is_weekday(date_str) and dow in OR_DAILY_CASES:
            day_cases = OR_DAILY_CASES[dow]
            for or_key, case_list in day_cases.items():
                surgeon = OR_SURGEON_MAP.get(dow, {}).get(or_key, "kowalski")
                anesthesia = OR_ANESTHESIA_MAP.get(or_key, "park")
                circ_nurse = OR_CIRC_NURSE_MAP.get(or_key, "garcia")
                scrub_tech = OR_SCRUB_TECH_MAP.get(or_key, "murphy")

                for start_time, proc_key in case_list:
                    # Skip TKA on June 15 OR 2 — it's built separately
                    if date_str == TKA_DATE and or_key == "or_2" and proc_key == "tka":
                        continue

                    cases.append(
                        CaseDef(
                            date=date_str,
                            or_key=or_key,
                            start_time=start_time,
                            procedure_key=proc_key,
                            surgeon_key=surgeon,
                            anesthesia_key=anesthesia,
                            circ_nurse_key=circ_nurse,
                            scrub_tech_key=scrub_tech,
                        )
                    )

        # OR 5 — elective cases
        if date_str in OR5_ELECTIVE_DAYS:
            for start_time, proc_key in OR5_ELECTIVE_DAYS[date_str]:
                cases.append(
                    CaseDef(
                        date=date_str,
                        or_key="or_5",
                        start_time=start_time,
                        procedure_key=proc_key,
                        surgeon_key="kowalski",
                        anesthesia_key="franklin",
                        circ_nurse_key="davis",
                        scrub_tech_key="nguyen",
                    )
                )

        # OR 5 — emergency cases
        if date_str in OR5_EMERGENCY_DAYS:
            for start_time, proc_key in OR5_EMERGENCY_DAYS[date_str]:
                cases.append(
                    CaseDef(
                        date=date_str,
                        or_key="or_5",
                        start_time=start_time,
                        procedure_key=proc_key,
                        surgeon_key="kowalski",
                        anesthesia_key="franklin",
                        circ_nurse_key="davis",
                        scrub_tech_key="nguyen",
                    )
                )

        current += timedelta(days=1)

    return cases


# ---------------------------------------------------------------------------
# Shift schedule helpers
# ---------------------------------------------------------------------------

SHIFT_TIMES: dict[str, tuple[str, str]] = {
    "surgeon": ("07:00", "15:00"),
    "anesthesia": ("06:30", "16:00"),
    "nurse": ("06:00", "18:00"),
    "spd": ("06:00", "14:30"),
}

CHARGE_NURSE_ALTERNATION = ["okafor", "santos"]


def _collect_active_staff_days(cases: list[CaseDef]) -> dict[str, set[str]]:
    """Determine which days each staff member is working."""
    staff_days: dict[str, set[str]] = {}
    for case in cases:
        for key in [
            case.surgeon_key,
            case.anesthesia_key,
            case.circ_nurse_key,
            case.scrub_tech_key,
        ]:
            staff_days.setdefault(key, set()).add(case.date)
    return staff_days


def _shift_type_for_staff(key: str) -> str:
    """Return the shift time category for a staff key."""
    if key in ("vasquez", "patel", "nakamura", "kowalski", "morales"):
        return "surgeon"
    if key in ("park", "franklin", "torres"):
        return "anesthesia"
    return "nurse"


# ---------------------------------------------------------------------------
# FHIR resource builder
# ---------------------------------------------------------------------------


def build_schedule(
    bb: TransactionBundleBuilder,
    infra: HospitalInfra,
    roster: StaffRoster,
    tka_date: str = TKA_DATE,
) -> list[PatientCaseInfo]:
    """Generate all scheduled cases and staff shifts for the 4-week period.

    Returns a list of ``PatientCaseInfo`` for clinical data attachment.
    """
    tz_suffix = local_offset_str()
    cases = _generate_case_schedule()
    patient_cases: list[PatientCaseInfo] = []

    # Track patient name assignment
    name_idx_m = 0
    name_idx_f = 0
    last_name_idx = 0

    # Track which staff are already scheduled for which days (for shift slots)
    staff_days = _collect_active_staff_days(cases)

    # Also schedule the TKA day for the TKA team
    tka_staff_keys = ["vasquez", "park", "okafor", "chen", "brown", "mitchell"]
    for key in tka_staff_keys:
        staff_days.setdefault(key, set()).add(tka_date)

    # Add charge nurses, SPD, pre-op/PACU nurses to all weekdays
    all_weekdays: list[str] = []
    current = datetime(2026, 6, 1, tzinfo=UTC)
    end = datetime(2026, 6, 30, tzinfo=UTC)
    day_counter = 0
    while current < end:
        ds = current.strftime("%Y-%m-%d")
        if _is_weekday(ds):
            all_weekdays.append(ds)
            # Charge nurse alternation
            cn = CHARGE_NURSE_ALTERNATION[day_counter % 2]
            staff_days.setdefault(cn, set()).add(ds)
            day_counter += 1
            # SPD, pre-op, PACU nurses work all weekdays
            for support_key in ("rivera", "jackson", "thompson_rn", "wright"):
                staff_days.setdefault(support_key, set()).add(ds)
        current += timedelta(days=1)

    # -- Generate shift slots for each staff member ----------------------------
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

    # -- Generate FHIR resources for each case ---------------------------------
    for i, case in enumerate(cases):
        proc = PROCEDURES[case.procedure_key]

        # Patient name — alternate genders, cycle through name pools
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

        # Generate DOB (age 30–80)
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
        patient_urn = bb.add(patient)
        patient_cases.append(
            PatientCaseInfo(
                patient_urn=patient_urn,
                patient_display=patient_display,
                case_index=i,
                procedure_key=case.procedure_key,
                gender=gender,
                birth_year=birth_year,
            )
        )

        # Compute start/end datetimes
        start_dt = f"{case.date}T{case.start_time}:00{tz_suffix}"
        end_minutes = int(proc.duration_h * 60)
        start_parsed = datetime.fromisoformat(start_dt)
        end_parsed = start_parsed + timedelta(minutes=end_minutes)
        end_dt = end_parsed.strftime(f"%Y-%m-%dT%H:%M:%S{tz_suffix}")

        # Appointment status based on date relative to TKA day
        if case.date < tka_date:
            appt_status = "fulfilled"
        else:
            appt_status = "booked"

        or_urn = infra.or_urns[case.or_key]
        or_name = f"OR Suite {case.or_key[-1]}"

        # Build appointment participants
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
            status=appt_status,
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
        bb.add(appointment)

        # Encounter
        enc_status = "finished" if case.date < tka_date else "planned"
        encounter = Encounter(
            status=enc_status,
            class_fhir=Coding(
                system="http://terminology.hl7.org/CodeSystem/v3-ActCode",
                code="IMP",
                display="inpatient encounter",
            ),
            type=[_snomed_cc(proc.snomed_code, proc.snomed_display)],
            subject=_ref(patient_urn, patient_display),
            participant=[
                {
                    "individual": _ref(surgeon_info.role_urn, surgeon_info.display_name).dict(),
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
        bb.add(encounter)

    return patient_cases
