# L6 — The record

Track L6 of phase H87 (`docs/history/plans/DEVELOPMENT_PLAN_PART5.md`), under the protocol in
`L0-protocol.md`. Desk research, 17 December 2026. No numbers are proposed, so there is no
`L6-register-rows.csv`.

## The answer in a paragraph

Every reading a ward takes for an early-warning score has a standard home in FHIR R4. Vital signs
go in `Observation`s that follow the R4 vital-signs profile: category `vital-signs`, one LOINC
code each, UCUM units, grouped under the panel 85353-1. Oxygen given goes on the
oxygen-saturation reading as US Core does it, as components for inhaled oxygen flow rate
(3151-8, L/min) and inhaled oxygen concentration (3150-0, %). The score itself has **no
NEWS2-specific LOINC code**. LOINC has a general 115635-5 "Early warning score EWS". SNOMED CT
names the NEWS2 scale itself (1104061000000103) and has an observable "Adult early warning
scoring system score" (445416009). The score is an `Observation` with category `survey` and
`derivedFrom` its readings. LOINC has **no ACVPU or AVPU question or answer list**. SNOMED CT has
the ACVPU scale score (1104441000000107) and a finding for each level.

The ward's call to the response team should stay a `Task`, as WardSim already uses for agent
requests. The team's attendance is an `Encounter` that is `partOf` the ward stay. The nurse's
note is a `DocumentReference` typed LOINC 34746-8 "Nurse Note" with US Core category
`clinical-note`. Long-term conditions are `Condition`s with category `problem-list-item`,
clinicalStatus `active` and verificationStatus `confirmed`, coded in SNOMED CT. US Core 9.0.0 and
IPS 2.0.1 both write them this way.

Every code below was verified on `tx.fhir.org/r4` with `wardsim_engine.codes.lookup_on_server`
on 17 December 2026. The display recorded is the one the server returned. The SNOMED CT
edition served was the International edition, version 20260701.

## 1. Which profiles and resources carry each thing

| What | Resource and profile | How |
|---|---|---|
| Each vital sign | `Observation`, R4 vital-signs profile (`observation-vitalsigns`); US Core 9.0.0 has the same codes | The R4 profile requires status, category `vital-signs`, one LOINC code, the patient, a time, and a value with a UCUM unit, or a `dataAbsentReason` |
| A set of observations taken at once | `Observation` 85353-1 (the vital-signs panel), with no value and `hasMember` pointing to each reading | The profile states the panel "uses related links with type has-member" |
| Blood pressure | `Observation` 85354-9, with `component`s 8480-6 (systolic) and 8462-4 (diastolic), mm[Hg] | Both components are required, but either may carry a `dataAbsentReason` |
| Oxygen saturation and the oxygen being given | `Observation` coded with **both** 59408-5 and 2708-6 (US Core Pulse Oximetry fixes both). Optional components: 3151-8 inhaled oxygen flow rate (L/min) and 3150-0 inhaled oxygen concentration (%) | The R4 base profile names 2708-6 and says 59408-5 "may still be included". US Core 9.0.0 requires both codings and fixes the units of the two components |
| Level of consciousness (ACVPU) | `Observation`, category `exam`, valueCodeableConcept | See §2. There is no vital-signs profile for it |
| The early-warning score | `Observation`, category `survey`, `valueInteger` (UCUM `{score}`), and `derivedFrom` the readings it was added up from | R4 lists clinical assessment tools such as APGAR and the Glasgow Coma Score as Observations, and `derivedFrom` is for "a measurement from which this observation value is derived". US Core's screening-assessment profile requires the `survey` category |
| Bedside glucose | `Observation`, category `laboratory`, LOINC 41653-7 (mg/dL) or 14743-9 (mmol/L) | Choose by the hospital's unit (content). 2339-0 is glucose in blood with no method, so do not use it for a glucometer reading |
| A nurse's note | `DocumentReference`, type 34746-8, category `clinical-note`, a `text/plain` attachment, `context.encounter` the ward stay, `author` the nurse | See §5(b) |
| A call for help | `Task` | See §5(a) |
| The team's attendance | `Encounter` with `partOf` the ward Encounter and participant `ATND` | R4 Encounter: "each single visit of a practitioner during a hospitalization may lead to a new instance of Encounter", and they are grouped "using the partOf element" |
| Transfer to intensive care | `ServiceRequest` coded 305351004 "Admission to intensive care unit", then a new location on the Encounter | This follows the existing admission order, `ServiceRequest` 32485007 |
| Long-term conditions | `Condition`, category `problem-list-item` | See §3 |

**What WardSim writes today** (`content/hospitals/community-200-conditions`):

- **Observations.** The ward's observation is an `Observation` coded
  `wardsim.dev/fhir/CodeSystem/condition-level#level`: an abstract number with no category and
  no LOINC code. Part 5 replaces it, or adds the real readings alongside it.
- **Calls.** A ward's own call (`calls:` in `medical-ward.yaml`) writes nothing to the record.
  Only an agent's `Task` for the `rapid-response` service is recorded (`triggers.py`).
- **Attendance.** The response team writes an `Encounter` `response-{case}` with class `IMP`.
  It has no `partOf` and no link to the call.
- **Conditions.** The emergency department writes the presenting condition as a `Condition` with
  category `encounter-diagnosis`, which is right for that use.

## 2. The codes, verified

### Vital signs and their units (LOINC; UCUM)

| Reading | System | Code | Display returned | UCUM unit |
|---|---|---|---|---|
| Vital-signs panel | http://loinc.org | 85353-1 | Vital signs, weight, height, head circumference, oxygen saturation and BMI panel | none |
| Respiratory rate | http://loinc.org | 9279-1 | Respiratory rate | `/min` |
| Heart rate | http://loinc.org | 8867-4 | Heart rate | `/min` |
| Blood pressure panel | http://loinc.org | 85354-9 | Blood pressure panel with all children optional | none |
| Systolic BP (component) | http://loinc.org | 8480-6 | Systolic blood pressure | `mm[Hg]` |
| Diastolic BP (component) | http://loinc.org | 8462-4 | Diastolic blood pressure | `mm[Hg]` |
| Body temperature | http://loinc.org | 8310-5 | Body temperature | `Cel` |
| SpO2 (pulse oximetry) | http://loinc.org | 59408-5 | Oxygen saturation in Arterial blood by Pulse oximetry | `%` |
| SpO2 (the base profile's code) | http://loinc.org | 2708-6 | Oxygen saturation in Arterial blood | `%` |
| Inhaled O2 flow rate (component) | http://loinc.org | 3151-8 | Inhaled oxygen flow rate | `L/min` |
| Inhaled O2 concentration (component) | http://loinc.org | 3150-0 | Inhaled oxygen concentration | `%` |
| Capillary glucose, mass | http://loinc.org | 41653-7 | Glucose [Mass/volume] in Capillary blood by Glucometer | `mg/dL` |
| Capillary glucose, moles | http://loinc.org | 14743-9 | Glucose [Moles/volume] in Capillary blood by Glucometer | `mmol/L` |
| (not to use) glucose in blood | http://loinc.org | 2339-0 | Glucose [Mass/volume] in Blood | — |

UCUM units `/min`, `%`, `mm[Hg]`, `Cel`, `L/min`, `mg/dL`, `mmol/L` and `{score}` all resolved on
the server. As a check, the invalid unit `beats/foo` and the non-UCUM `mmHg` both returned
`None`. `{breaths}/min` and `{beats}/min` also resolve, but the R4 profile uses plain `/min`.

### Supplemental oxygen: "air or oxygen"

NEWS2 needs to know whether oxygen is being given. Write it as US Core does: a 3151-8 flow
component (and 3150-0 if a concentration is set) on the saturation reading. A reading on room air
has no oxygen component. Other codes were checked and are not recommended for this:

| System | Code | Display returned | Why not used |
|---|---|---|---|
| http://loinc.org | 88658-0 | Use of supplemental oxygen | Its answer list LL4908-1 is about chronic dependence: LA28684-1 "Continuously depending on high oxygen flow", LA28685-8, LA28686-6. It has no yes or no for the ward |
| http://loinc.org | LA19825-1 | Receiving supplemental oxygen | An answer code. It cannot be an `Observation.code` |
| http://loinc.org | LA20142-8 | No supplemental oxygen | Same |
| http://snomed.info/sct | 57485005 | Oxygen therapy | Usable as the code of an oxygen *order* (`ServiceRequest`) or `Procedure`, not of a reading |
| http://snomed.info/sct | 931000119107 | Dependence on supplemental oxygen | A long-term condition (home oxygen), for the problem list |

### Level of consciousness (ACVPU)

No LOINC code carries AVPU or ACVPU. Searches on tx.fhir.org and NLM Clinical Tables found none.
The nearest LOINC terms have the wrong answer lists:

| System | Code | Display returned | Answer list (from the server) |
|---|---|---|---|
| http://loinc.org | 80288-4 | Level of consciousness | LL3828-2: Alert (LA9340-6), Confused (LA6560-2), Lethargic, Obtunded, Stuporous, Unresponsive (LA9343-0). It has no "voice" or "pain" |
| http://loinc.org | 115652-0 | Consciousness | LL7613-4: Fully awake (LA37219-5), Arousable on calling (LA37218-7), Not responding (LA37217-9) |

SNOMED CT has the scale and a finding for each level:

| System | Code | Display returned | Use |
|---|---|---|---|
| http://snomed.info/sct | 1104441000000107 | Alert Confusion Voice Pain Unresponsive scale score | **`Observation.code`** (parents: 248217000 State of consciousness and awareness; 782487009 Assessment score) |
| http://snomed.info/sct | 1104421000000100 | Alert Confusion Voice Pain Unresponsiveness scale | The scale itself (assessment-scales hierarchy) |
| http://snomed.info/sct | 449159002 | AVPU - alert voice pain unresponsive scale | The older four-level scale |
| http://snomed.info/sct | 248234008 | Mentally alert | value: A |
| http://snomed.info/sct | 130987000 | Acute confusion | value: C (new confusion) |
| http://snomed.info/sct | 300202002 | Responds to voice | value: V |
| http://snomed.info/sct | 450847001 | Responds to pain | value: P |
| http://snomed.info/sct | 422768004 | Unresponsive | value: U |

**Proposed:** `Observation.code` carries SNOMED CT 1104441000000107. LOINC 80288-4 is added as a
second coding so that a reader that knows only LOINC still finds "Level of consciousness". The
value is one of the five SNOMED CT findings above. Pairing these level codes with ACVPU is this
finding's assumption (A-L6-2), not a published value set. 2776000 "Delirium" was also verified,
but it is a diagnosis, not a bedside level, and should not be the C value.

### The early-warning score

| System | Code | Display returned | Notes |
|---|---|---|---|
| http://loinc.org | 115635-5 | Early warning score EWS | Generic: component "Early warning score", method "EWS", scale Qn, example unit `{score}`, status ACTIVE. **No LOINC names NEWS or NEWS2.** NLM Clinical Tables found only this term for "early warning" |
| http://snomed.info/sct | 445416009 | Adult early warning scoring system score | Observable (parent 782487009 Assessment score) |
| http://snomed.info/sct | 1104061000000103 | Royal College of Physicians NEWS2 (National Early Warning Score 2) | The scale (parent 273249006 Assessment scales); International core module, effective 2023-11-01 |
| http://snomed.info/sct | 1287358002 | National Early Warning Score | The scale (assessment scales) |
| http://snomed.info/sct | 1104071000000105 | Assessment using Royal College of Physicians NEWS2 (National Early Warning Score 2) | A procedure: the act of scoring |
| http://snomed.info/sct | 1104281000000100 | Assessment using … NEWS2 … with oxygen saturation scale 1 | Procedure, SpO2 scale 1 |
| http://snomed.info/sct | 1104291000000103 | Assessment using … NEWS2 … with oxygen saturation scale 2 | Procedure, SpO2 scale 2 |
| http://snomed.info/sct | 445619006 | Adult early warning scoring system | The scale |

**Proposed:** `Observation.code` carries LOINC 115635-5 and SNOMED CT 445416009. `method` carries
1104061000000103 (NEWS2) or the scale the content uses. If the content uses its own table instead
of NEWS2 (the L1 fallback), `method` names that instead, a code in WardSim's own namespace.
Whether the patient is on SpO2 scale 2 is stated by `method` 1104291000000103 against
1104281000000100. A guessed "NEWS2 score" observable, 1104051000000101, was looked up and is
**not on the server**, nor are three neighbouring ids. No observable specific to NEWS2 was
found.

The parameter scores (0 to 3 for each reading) can be `component`s of the score Observation,
using each reading's LOINC code as the component code. That is our own convention, not a
published profile (A-L6-3).

### Observation categories and other HL7 codes

| System | Code | Display returned |
|---|---|---|
| http://terminology.hl7.org/CodeSystem/observation-category | vital-signs | Vital Signs |
| http://terminology.hl7.org/CodeSystem/observation-category | survey | Survey |
| http://terminology.hl7.org/CodeSystem/observation-category | exam | Exam |
| http://terminology.hl7.org/CodeSystem/observation-category | laboratory | Laboratory |
| http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation | H, L, HH, LL, N, A | High, Low, Critical high, Critical low, Normal, Abnormal |
| http://terminology.hl7.org/CodeSystem/data-absent-reason | not-performed | Not Performed |
| http://hl7.org/fhir/us/core/CodeSystem/us-core-documentreference-category | clinical-note | Clinical Note |
| http://hl7.org/fhir/request-priority | urgent, asap, stat | Urgent, ASAP, STAT |
| http://terminology.hl7.org/CodeSystem/communication-category | alert, notification | Alert, Notification |
| http://terminology.hl7.org/CodeSystem/v3-ParticipationType | ATND | attender |
| http://terminology.hl7.org/CodeSystem/v3-ActCode | IMP | inpatient encounter |

### Notes (LOINC document types)

| System | Code | Display returned | Notes |
|---|---|---|---|
| http://loinc.org | 34746-8 | Nurse Note | **For the ward nurse's note.** US Core 9.0.0 lists it among the types systems are "encouraged to support" |
| http://loinc.org | 11506-3 | Progress Note | One of US Core's ten required note types: the doctor's note |
| http://loinc.org | 89813-0 | Rapid Response Team Progress Note | For the response team's note of an attendance |
| http://loinc.org | 79428-9 | Rapid Response Team Consult Note | An alternative to 89813-0 |
| http://loinc.org | 34109-9 | Note | Generic; a fallback |
| http://loinc.org | 28651-8 | Nurse Transfer Note | **Not** a general nursing note: only for a transfer |

### Long-term conditions (SNOMED CT)

| Condition | System | Code | Display returned |
|---|---|---|---|
| Diabetes mellitus type 2 | http://snomed.info/sct | 44054006 | Type 2 diabetes mellitus |
| Obesity | http://snomed.info/sct | 414916001 | Obesity |
| Chronic kidney disease | http://snomed.info/sct | 709044004 | Chronic kidney disease |
| (CKD, if staged) | http://snomed.info/sct | 433144002 | Chronic kidney disease stage 3 |
| Essential hypertension | http://snomed.info/sct | 59621000 | Essential hypertension |
| COPD | http://snomed.info/sct | 13645005 | Chronic obstructive pulmonary disease |
| Heart failure | http://snomed.info/sct | 84114007 | Heart failure |
| Ischaemic heart disease | http://snomed.info/sct | 414545008 | Ischemic heart disease |
| Atrial fibrillation | http://snomed.info/sct | 49436004 | Atrial fibrillation |
| Dementia | http://snomed.info/sct | 52448006 | Dementia |
| Home oxygen (COPD on scale 2) | http://snomed.info/sct | 931000119107 | Dependence on supplemental oxygen |

The SNOMED CT codes checked for activity (44054006, 13645005, 1104061000000103, 1104441000000107,
1287358002, 449159002, 445416009, 713400007, 397945004, 275723000) are all `inactive = false`.
The ones checked for module are all in the International core module (900000000000207008). So
the NEWS2 and ACVPU codes, though their ids carry the UK namespace, are in the International
edition served.

### Deterioration, the response team and intensive care (SNOMED CT)

| Concept | System | Code | Display returned |
|---|---|---|---|
| Call to the response team | http://snomed.info/sct | 713400007 | Referral to medical rapid response team (parent 306206005 Referral to service) |
| Deteriorating patient | http://snomed.info/sct | 275723000 | Patient's condition deteriorating (parent 271299001 Patient's condition worsened) |
| Deterioration of status | http://snomed.info/sct | 390772001 | Deterioration of status |
| Time of call for help | http://snomed.info/sct | 405796007 | Time of call for help |
| ICU admission | http://snomed.info/sct | 305351004 | Admission to intensive care unit |
| Unplanned ICU admission | http://snomed.info/sct | 397945004 | Unexpected admission to intensive care unit |
| Adult ICU admission | http://snomed.info/sct | 305352006 | Admission to adult intensive care unit |
| ICU (as a place or service) | http://snomed.info/sct | 309904001 | Intensive care unit |

"Medical emergency team" returned only 713400007. "Critical care outreach", "clinical concern",
"escalation" (apart from 735324008 Treatment escalation plan, which was not looked up) and "emergency team
call" found nothing fitting (see Not found).

## 3. How long-term conditions are written

Both standards agree:

- **US Core 9.0.0, Condition Problems and Health Concerns.** `category` is required and must be
  `problem-list-item` or `health-concern`. `code` (extensible binding; SNOMED CT or ICD-10-CM) and
  `subject` are mandatory. `clinicalStatus` should be present for a problem-list-item (best
  practice), and if the condition has abated it must be inactive, resolved or remission. Must
  support also covers `verificationStatus`, `onset[x]`, `abatement[x]`, `recordedDate`, the
  `condition-assertedDate` extension, and `meta.lastUpdated`.
- **IPS 2.0.1, Condition (IPS).** `code` and `subject` are mandatory. `clinicalStatus`,
  `category`, `severity`, `code` and `onsetDateTime` are must support. `category` is the "Problem
  Type - IPS" value set (extensible) and `code` the SNOMED CT-based "Problems - IPS" value set
  (preferred). Creators must fill `clinicalStatus`, `code`, `subject` and `category` if known.

**Proposed form**, for content to write when a patient is first registered or admitted:

```json
{
  "resourceType": "Condition",
  "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]},
  "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]},
  "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-category", "code": "problem-list-item"}]}],
  "code": {"coding": [{"system": "http://snomed.info/sct", "code": "13645005", "display": "Chronic obstructive pulmonary disease"}]},
  "subject": {"reference": "Patient/{subject}"},
  "recordedDate": "{now}"
}
```

`onsetDateTime` is optional and, if wanted, can be drawn back from the admission. The reason for
this admission stays a separate `Condition` with category `encounter-diagnosis`, as the emergency
department writes it now. Verified: `condition-category#problem-list-item` "Problem List Item",
`#encounter-diagnosis` "Encounter Diagnosis"; US Core `condition-category#health-concern` "Health
Concern"; `condition-clinical#active` "Active"; `condition-ver-status#confirmed` "Confirmed".

**A stale problem list** (a background known to the world but missing from the record, or
written late) fits WardSim's rule that the truth and the record are separate. It is a content
choice; the engine need know nothing of which conditions exist.

## 4. What a guideline system's patient summary would need beyond this

This is for rule 1 of the plan; nothing here is to be built now.

- **IPS 2.0.1.** The required sections are the problem list, allergies and intolerances, and the
  medication summary. Recommended are immunizations, diagnostic results, history of procedures
  and medical devices. Vital signs, plan of care, functional status, history of past problems,
  alerts, advance directives, social history and patient story are optional. The Composition
  page confirms the three required sections: problems 11450-4, allergies 48765-2, medication
  summary 10160-0. WardSim today writes none of `AllergyIntolerance`, `MedicationStatement` or
  `MedicationRequest`. A reader wanting an IPS would find no allergies or medicines. IPS lets
  each be stated as absent or unknown, but even that needs writing. LOINC 60591-5 "Patient
  summary Document", 11450-4 "Problem list - Reported" and 8716-3 "Vital signs note" all resolved.
- **US Core.** Beyond `Condition` and the vital signs, a US Core reader expects `AllergyIntolerance`,
  `MedicationRequest`, `Encounter`, `Practitioner` and `DocumentReference` (clinical-note), with
  `category` on every Observation. The missing ones are allergies and medicines, and the
  `category` on WardSim's existing observations.
- **CDS Hooks `patient-view`** (hook version 1.0, maturity 5). The context is `userId` and
  `patientId` (both required) and `encounterId` (optional). A guideline service prefetches FHIR
  searches with those tokens, typically for `Patient`, `Condition`, `Observation` and medicines.
  The page does not list prefetch templates. WardSim has no CDS Hooks endpoint, and does not need
  one: an agent can do the same searches on the gateway. The gaps are the same as above.
- **Medicines are the largest gap** for a guideline reader (anticoagulants with atrial
  fibrillation, insulin with diabetes, oxygen targets with COPD). Record it in `CHANGES_NEEDED.md`
  if part 5 does not add them.

## 5. The resource choices

### (a) The call to the response team, and its answer

**Choose `Task`.** The reasons:

- WardSim's IG already defines `WardSimWorkRequest` (a `Task` with a code from the `service` code
  system). An agent's request for `rapid-response` is already a `Task`, and the engine moves it to
  `in-progress` and `completed`. If the ward's own call is written the same way, an agent sees
  staff calls and agent calls in one place.
- R4 says Task is "intended for 'administrative' actions like requesting and tracking things to be
  done". Its status set (requested, received, accepted, rejected, in-progress, on-hold, failed,
  completed, cancelled) gives the life of a call: answered, refused, never answered.
- **Why not `ServiceRequest`.** ServiceRequest is "a request for a procedure or diagnostic or other
  service", in effect a clinical order. A nurse escalating is not an order. A ServiceRequest
  would also need a Task beside it to track whether anyone came. Keep ServiceRequest for the
  intensive-care admission (305351004), as WardSim does for admission (32485007).
- **Why not `Communication`.** Communication "is a record of a communication that has occurred",
  sent once, with no lifecycle. It can record the bleep or the handover conversation, but cannot
  show whether the team came.

**Proposed form.** `Task.code` carries the service coding
(`wardsim.dev/fhir/CodeSystem/service#rapid-response`) **and** SNOMED CT 713400007 "Referral to
medical rapid response team", so a standard reader knows what it is. The other elements:

- `for`: the Patient; `encounter`: the ward stay; `priority`: `stat` or `urgent`; `authoredOn`:
  the time of the call.
- `requester`: the nurse's `Practitioner` (or the agent's `Device`).
- `reasonReference`: the score Observation that met the calling criterion, or `reasonCode`
  275723000 "Patient's condition deteriorating" for a "worry" call.
- `owner`: the team, once accepted.
- `output`: a `valueReference` to the attendance `Encounter` when done. R4 `Encounter.basedOn`
  can point only to a ServiceRequest, not a Task, so the link runs Task → Encounter.

**The attendance.** An `Encounter` with `partOf` the ward Encounter, `period` from arrival to
leaving, and a `participant` of type `ATND` (attender) for each response nurse. The R4 Encounter
page supports this: "each single visit of a practitioner during a hospitalization may lead to a
new instance of Encounter". What they found and did goes in a `DocumentReference` typed 89813-0
"Rapid Response Team Progress Note". A transfer to intensive care is a `ServiceRequest`
305351004, then the move.

### (b) The nurse's note

**Choose `DocumentReference`.** This is what a standard reader expects: US Core 9.0.0 searches
notes with `DocumentReference?patient=…&category=clinical-note`, and lists Nurse Note 34746-8 as
a type systems are encouraged to support. Write `type` 34746-8, `category` `clinical-note`,
`content.attachment` (`text/plain`), `context.encounter` the ward stay, `author` the nurse, and
`date` the simulated time.

The others do not fit:

- **Observation with `valueString`** hides the note from a notes search and is not how US Core
  carries narrative.
- **Communication** needs a sender, a recipient and a transmission. A chart note has none.
- **ClinicalImpression** is maturity level 0 (Trial Use), "particularly prone to ongoing
  revision", and framed as a clinician's diagnostic assessment.

A note that is sent to someone (the nurse telling the doctor) is a `Communication`, as WardSim
already writes. The chart note is separate.

### (c) Long-term conditions

`Condition`, category `problem-list-item`, clinicalStatus `active`, verificationStatus
`confirmed`, code SNOMED CT (§2), as in §3.

## 6. On the NEWS2 reproduction question, as it bears on codes

Using the codes is a separate matter from reproducing the chart. SNOMED CT 1104061000000103 and
the NEWS2 procedures name the Royal College of Physicians scale. They identify a method and carry
none of its table. Writing them in the record reproduces nothing from the NEWS2 chart. Whether
the score *bands* may be put in content is L1's question. If L1 finds they may not, the score
Observation keeps LOINC 115635-5 and SNOMED CT 445416009 (both generic) and changes only `method`
to the content's own table. No code choice here depends on the answer.

## Not found

- **A LOINC code for NEWS2 or NEWS total.** I searched tx.fhir.org `$expand` on loinc.org for
  "NEWS2", "early warning", "warning score" and "National early warning", and NLM Clinical Tables
  for "early warning". Only 115635-5 (generic) was found. loinc.org itself returned 403 to the
  fetch, so its pages could not be read.
- **A SNOMED CT observable specific to the NEWS2 score.** Searched "NEWS2 score", "early warning
  score 2 score" and "early warning score total"; looked up 1104051000000101, 1104271000000102,
  1104301000000104 and 1104311000000102, all not on the server. Only the scale, the assessment
  procedures and the generic adult EWS score observable exist.
- **A LOINC question or answer list for AVPU or ACVPU.** Searched "AVPU", "ACVPU" and
  "consciousness". The two LOINC consciousness terms have other answer lists.
- **A LOINC "on supplemental oxygen yes/no" observation for the ward.** 88658-0's answers are about
  chronic dependence. The US Core way (flow-rate component) is used instead.
- **A SNOMED CT concept for "medical emergency team call", "critical care outreach" or
  "clinical concern" (worry).** Searched each; only "Referral to medical rapid response team" and
  the deterioration findings fit.
- **IPS Condition's full page** (the part after its first 100,000 characters) and the IPS
  Composition's full section list were not read past the first part. The section tiers come
  from the IPS "Structure" page.
- **CDS Hooks prefetch templates.** The patient-view page does not list them.

## Assumptions it would need

- **A-L6-1.** The early-warning score Observation uses category `survey`, following US Core's
  screening-assessment profile. No profile names a category for early-warning scores.
- **A-L6-2.** The ACVPU values are five SNOMED CT findings (248234008, 130987000, 300202002,
  450847001, 422768004) under the observable 1104441000000107. Pairing them with the levels is
  ours; no published value set binds them.
- **A-L6-3.** The parameter scores, if written, are `component`s of the score Observation coded
  with each reading's LOINC code. This is our convention.
- **A-L6-4.** "On air" is written as no oxygen component on the saturation reading, not as a
  flow of 0 L/min.
- **A-L6-5.** The ward's own call is written as a `Task` (with the content's service code and
  SNOMED CT 713400007). The attendance is linked by `Task.output` and `Encounter.partOf`. This
  needs the content to gain templates for both. The engine names nothing clinical: the codes are
  content's.

## Where restricted data would help

Not applicable. The question is one of standards, not numbers. Real EHR exports (MIMIC-IV's
`chartevents` item dictionary) would show how sites actually code AVPU and oxygen, but they are
not used (decision 415).

## Sources opened

- FHIR R4 vital-signs profile, https://hl7.org/fhir/R4/observation-vitalsigns.html. Read: the
  mandatory elements, the table of LOINC codes and UCUM units, panel `hasMember`, BP components,
  2708-6 replacing 59408-5. It is silent on oxygen flow.
- FHIR R4 Observation, https://hl7.org/fhir/R4/observation.html. Read: assessment tools as
  Observations, `component`, `hasMember`, `derivedFrom`.
- FHIR R4 Task, https://hl7.org/fhir/R4/task.html, and the task-status value set,
  https://hl7.org/fhir/R4/valueset-task-status.html. Read: scope, `basedOn` and `focus`, owner and
  requester, the twelve statuses.
- FHIR R4 ServiceRequest, https://hl7.org/fhir/R4/servicerequest.html. Read: scope; the
  boundaries with Task and CommunicationRequest; priority.
- FHIR R4 Communication, https://hl7.org/fhir/R4/communication.html. Read: scope ("record of a
  communication that has occurred"), the boundary with Encounter, the elements.
- FHIR R4 ClinicalImpression, https://hl7.org/fhir/R4/clinicalimpression.html. Read: scope,
  maturity 0 (Trial Use).
- FHIR R4 DocumentReference, https://hl7.org/fhir/R4/documentreference.html. Read: scope; type,
  category, content, context.encounter, author.
- FHIR R4 Encounter, https://hl7.org/fhir/R4/encounter.html. Read: `partOf` for visits within a
  stay; `basedOn` references only a ServiceRequest.
- US Core 9.0.0 Pulse Oximetry,
  https://hl7.org/fhir/us/core/StructureDefinition-us-core-pulse-oximetry.html. Read: both
  codings fixed; components 3151-8 (L/min) and 3150-0 (%).
- US Core 9.0.0 Clinical Notes, https://hl7.org/fhir/us/core/clinical-notes.html. Read: the ten
  required note types, Nurse Note 34746-8 "encouraged", category `clinical-note`, searches.
- US Core 9.0.0 Condition Problems and Health Concerns,
  https://hl7.org/fhir/us/core/StructureDefinition-us-core-condition-problems-health-concerns.html.
  Read: category, status rules, binding, must-support.
- US Core 9.0.0 Observation Screening Assessment,
  https://hl7.org/fhir/us/core/StructureDefinition-us-core-observation-screening-assessment.html.
  Read: the `survey` category, value types, hasMember and derivedFrom.
- IPS 2.0.1 Condition, https://hl7.org/fhir/uv/ips/STU2/StructureDefinition-Condition-uv-ips.html.
  Read: mandatory and must-support elements, bindings, con-3, con-4, con-5, obligations (first
  part only).
- IPS 2.0.1 Composition, https://hl7.org/fhir/uv/ips/STU2/StructureDefinition-Composition-uv-ips.html.
  Read: the three required sections and their LOINC codes (first part only).
- IPS 2.0.1 Structure, https://hl7.org/fhir/uv/ips/STU2/Structure-of-the-International-Patient-Summary.html.
  Read: the required, recommended and optional sections.
- CDS Hooks patient-view, https://cds-hooks.org/hooks/patient-view/. Read: the context fields and
  maturity.
- tx.fhir.org R4 (`CodeSystem/$lookup`, `ValueSet/$expand`) and NLM Clinical Tables (LOINC
  search). Every code in this finding was looked up there.
- loinc.org term pages for 115635-5 and 115652-0 could not be opened (HTTP 403).
- WardSim: `docs/fhir-ig/input/pagecontent/{agent-guide,terminology,variations}.md`,
  `docs/fhir-ig/input/fsh/profiles.fsh`, `docs/FHIR_COVERAGE.md`,
  `content/hospitals/community-200-conditions/units/{medical-ward,rapid-response,emergency-department}.yaml`,
  `services/sim-engine/wardsim_engine/{codes,triggers}.py`.
