# M6 — The record

Track M6 of phase H104 (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`), under the protocols in
`M0-protocol.md` and `../L/L0-protocol.md`. Desk research, 29 December 2026. No numbers are
proposed, so there is no `M6-register-rows.csv`. What `../L/L6-record.md` settled (vital signs,
NEWS2, notes, calls, attendances) is not repeated.

## The answer in a paragraph

Every item has a standard FHIR R4 resource; not every item has a standard code. **Orders** (code
status, oxygen, discharge, home transport, a therapist, a facility place) are `ServiceRequest`s;
discharge medicines are a `MedicationRequest` with category `discharge`. **Statements about the
patient** (planned discharge date, readiness, a barrier, a usual blood pressure) are
`Observation`s; a long-standing condition that explains a usual state is a `Condition`. **Asking
someone to do or look at something** (a review, a result to be seen) is a `Task`. Words are a
`DocumentReference`. Five things have **no standard code**: a nurse's concern, a prescribed oxygen
saturation target, a usual state in general, an order not to intubate, and "this result has been
acknowledged". A real United States chart holds results, orders and code status coded; the planned
date usually as a field of the hospital's own; readiness and barriers in local lists or in words;
and concern and usual state in words.

## 1. Summary

"In a real chart" says **coded** (a standard code), **field** (structured, but in the hospital's own
terms), **words**, or **not held**. **[S]** means a source opened here supports it; **[J]** means it
is this finding's judgement from what the standards do and do not ask for, with no survey behind it.

| Item | Resource (R4) | US Core 9.0.0 | Main code | In a real chart |
|---|---|---|---|---|
| Nurse's note of concern | `DocumentReference` | DocumentReference | LOINC 34746-8 for the note; **none for concern** | Words, in notes and flowsheet comments [S] |
| Prescribed oxygen target | `ServiceRequest` (oxygen therapy) and `Goal` | ServiceRequest, Goal | SNOMED CT 57485005; LOINC 59408-5 as the measure; **none for "target"** | Part of the oxygen order when there is one; often absent [S] |
| Usual state | `Condition`, or `Observation` for a usual pressure | Condition Problems and Health Concerns; Simple Observation | By case (§2.3); **none in general** | The condition coded; "this is usual for them" in words [J] |
| Code status, treatment limit | `ServiceRequest` | ServiceRequest (Portable Medical Order guidance) | LOINC 100822-6 with LA33471-6; 100823-4 with LA33474-0 or LA33475-7 | An order, so a field; often inconsistent with the notes [S] |
| Planned discharge date | `Observation` | Simple Observation | LOINC 94664-0 | A field where the hospital asks for one; often wrong early [S] |
| Readiness for discharge | `Observation` | Simple Observation | SNOMED CT 406210007, value 428483004 or 430567009 | Local list or words [S for one hospital] |
| Barrier to discharge | `Observation`, beside the open request itself | Simple Observation | LOINC 52717-6 with LL598-4 | Local list or words [S for one hospital] |
| Discharge order | `ServiceRequest`, then `Encounter` | ServiceRequest, Encounter | SNOMED CT 58000006 or 306689006 | An order, so a field; the disposition coded [J] |
| Request for a review | `Task` | none | SNOMED CT 225886003 | Page, message or words; rarely an order [J] |
| Discharge medicines | `MedicationRequest`, `MedicationDispense` | MedicationRequest, MedicationDispense | RxNorm for each drug; category `discharge` | Coded [J] |
| Patient transport | `ServiceRequest` home; `Task` inside | ServiceRequest for home | SNOMED CT 710351004, 715537001; 37729005 inside | Field in a transport or case-management system, or words [J] |
| Therapist assessment | `ServiceRequest` | ServiceRequest | SNOMED CT 306359005, 410155007 | Order coded locally; the finding a note [J] |
| A facility place | `ServiceRequest`, `Task` for the answer | ServiceRequest | SNOMED CT 25675004 | Outside referral system and words; the disposition coded at the end [J] |
| Result with a flag | `Observation`, `DiagnosticReport` | Laboratory Result Observation | LOINC for the test; v3 `ObservationInterpretation` | Coded [S: US Core must-support] |
| Its acknowledgement | `Task` with `focus` the report | none | **None** | In the system's own inbox or audit data, or words; not in US Core [J; S that such systems exist] |

## 2. Each item

The fragments are minimal: `Patient/p1`, `Encounter/ward-1`, `Practitioner/n1` (nurse) and `d1`
(doctor) are invented, and times are examples. Displays are those the server returned.

### 2.1 A nurse's note of concern

`DocumentReference`, as L6 §5(b). US Core requires a status, a type, a category, a patient, the
content and its MIME type, and the **text in `attachment.url` or `attachment.data`** (base64); it
must support author, date and `context.encounter`. Status: `current`, then `superseded` or
`entered-in-error`. **Category** `clinical-note`.

**Concern itself has no code.** SNOMED CT has the *patient's* concern (103307008 "Patient
concerned", 79015004 "Worried") and safeguarding concerns, never a clinician's concern about a
patient; LOINC's only "nurse concern" hits are a satisfaction questionnaire. A `Flag` would be wrong:
R4 warns against flags for what can be read in the chart. A `Condition` of category `health-concern`
is a named problem, not a feeling that something is wrong. So the concern is in the words, and an
agent must read them. L6's 275723000 "Patient's condition deteriorating" is a finding, and should
not be put on a note whose author did not say it.

In a real chart: words. Nurses write their concerns in many places in the record, flowsheet comments
among them, and few people look at them there (Rossetti 2021 [O]); their judgement is usually in
narrative (Korach 2020 [OA]). Turning notes into concepts took a purpose-built lexicon of 586
terms (Kang 2020 [OA]).

```json
{"resourceType": "DocumentReference", "status": "current",
 "type": {"coding": [{"system": "http://loinc.org", "code": "34746-8", "display": "Nurse Note"}]},
 "category": [{"coding": [{"system": "http://hl7.org/fhir/us/core/CodeSystem/us-core-documentreference-category", "code": "clinical-note", "display": "Clinical Note"}]}],
 "subject": {"reference": "Patient/p1"}, "date": "2026-01-05T03:10:00Z",
 "author": [{"reference": "Practitioner/n1"}],
 "content": [{"attachment": {"contentType": "text/plain", "data": "UXVpZXRlciB0aGFuIGVhcmxpZXIgYW5kIG9mZiB0aGVpciBmb29kOyBJIGFtIHdvcnJpZWQgYWJvdXQgdGhlbS4="}}],
 "context": {"encounter": [{"reference": "Encounter/ward-1"}]}}
```

(The data decodes to "Quieter than earlier and off their food; I am worried about them.")

### 2.2 A prescribed oxygen saturation target

Two linked resources:

- `ServiceRequest` 57485005 "Oxygen therapy", with the instruction in words in `orderDetail` (R4
  allows it only if `code` is present). Status `active`, then `completed` or `revoked`.
- `Goal` with `target.measure` 59408-5 and `target.detailRange`. This is the only place in R4 where
  the range is computable: "Either the high or low or both values of the range can be specified".
  `Goal.addresses` may reference a `ServiceRequest`, so no extension is needed. US Core Goal requires
  lifecycleStatus, description and patient, and at least one of start and due date.

No code means "target saturation" in LOINC or SNOMED CT (searches in §5). `ServiceRequest.quantity`
is the amount of service, not a target. `Observation.referenceRange` on each reading can repeat the
range but is not a prescription. RxNorm has 7806 "oxygen", so a hospital that orders it as a drug
would use `MedicationRequest`; the target would still be words.

In a real chart: of 811 medical and surgical inpatients in one tertiary hospital, 19% were on
oxygen; 43% of those had an order, and 52% of those with an order had a goal range (audit, 2021
[OA]; the abstract does not say which country). So **a missing target is ordinary**. Whether a real
order's range is a discrete field was not found.

```json
[{"resourceType": "ServiceRequest", "id": "o2-1", "status": "active", "intent": "order",
  "code": {"coding": [{"system": "http://snomed.info/sct", "code": "57485005", "display": "Oxygen therapy"}]},
  "orderDetail": [{"text": "Titrate to SpO2 88-92%"}],
  "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
  "authoredOn": "2026-01-04T14:00:00Z", "requester": {"reference": "Practitioner/d1"}},
 {"resourceType": "Goal", "lifecycleStatus": "active",
  "description": {"text": "Keep SpO2 88-92%"},
  "subject": {"reference": "Patient/p1"}, "startDate": "2026-01-04",
  "target": [{"measure": {"coding": [{"system": "http://loinc.org", "code": "59408-5", "display": "Oxygen saturation in Arterial blood by Pulse oximetry"}]},
    "detailRange": {"low": {"value": 88, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"},
                    "high": {"value": 92, "unit": "%", "system": "http://unitsofmeasure.org", "code": "%"}}}],
  "addresses": [{"reference": "ServiceRequest/o2-1"}]}]
```

### 2.3 A recorded baseline, or usual state

There is no general "usual for this patient" resource or code. SNOMED CT 128974000 "Baseline state"
is a bare finding with no room for what the state is. By case:

| Usual state | How |
|---|---|
| Long-standing confusion | `Condition`, `problem-list-item`, 130988005 "Chronic confusion", or the dementia already written (52448006) |
| Usually low blood pressure | `Condition` 77545000 "Chronic hypotension", if a doctor has called it that |
| A usual systolic figure | `Observation` 716579001 "Baseline systolic blood pressure", `mm[Hg]`. No LOINC equivalent was found |
| A known fast pulse | The cause as a `Condition` (atrial fibrillation 49436004). 278086000 "Baseline tachycardia" exists but its one child concept is fetal, so it is not recommended |
| Home oxygen | L6: 931000119107 |
| Anything else | A sentence in the admission or nursing note |

The `Observation` should not carry category `vital-signs`: it is not a reading, and a reader taking
the newest pressure would take it for one. `exam` is proposed (A-M6-1). `Condition` status:
clinicalStatus `active`, verificationStatus `confirmed`; `Observation` status `final`.

In a real chart [J]: the condition is coded on the problem list; that a reading is usual for this
patient is in words, if anywhere. No figure for how often was found here (M2's question). Nearest
evidence: nurses often put mental status in narrative and not in a tool, in terms that varied widely
from one writer to another (VA, 25 patients [O]).

```json
[{"resourceType": "Condition",
  "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]},
  "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]},
  "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-category", "code": "problem-list-item", "display": "Problem List Item"}]}],
  "code": {"coding": [{"system": "http://snomed.info/sct", "code": "130988005", "display": "Chronic confusion"}]},
  "subject": {"reference": "Patient/p1"}},
 {"resourceType": "Observation", "status": "final",
  "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "exam", "display": "Exam"}]}],
  "code": {"coding": [{"system": "http://snomed.info/sct", "code": "716579001", "display": "Baseline systolic blood pressure"}]},
  "subject": {"reference": "Patient/p1"}, "effectiveDateTime": "2026-01-04T14:00:00Z",
  "valueQuantity": {"value": 95, "unit": "mmHg", "system": "http://unitsofmeasure.org", "code": "mm[Hg]"}}]
```

### 2.4 Code status, or a limit on treatment

**`ServiceRequest`.** US Core 9.0.0 says its ServiceRequest profile may represent an "actionable"
order derived from a portable medical order, that such an order "is only relevant to the active
encounter", and publishes a DNR example. The fragment follows that example: category `PMO` and
LOINC 100822-6, `intent` `directive`, `code` a LOINC answer code.

- Resuscitation: category 100822-6; code LA33471-6 "No CPR: Do Not Attempt Resuscitation." or
  LA33470-8 "Yes CPR".
- Ceiling of care: category 100823-4; code LA33473-2 "Full treatments", LA33474-0 "Selective
  treatments" or LA33475-7 "Comfort-focused treatments".
- **Do not intubate: no code found**; words in `orderDetail`.
- Status `active`; `revoked` when changed, with a new order in its place.

Alternatives, not chosen: SNOMED CT 304251008 "Resuscitation status" with 304253006 "Not for
resuscitation" as an `Observation` (sound, and a reader may meet it, but it states and does not
order); `Consent` (R4: "only the privacy use case is modeled"); US Core's ADI `DocumentReference`
(the patient's own document, which travels with them); US Core Treatment Intervention Preference
(107905-2), which "does not represent an actual order".

**Terms.** The server returns a copyright notice on 100822-6: the National POLST *form* may be used
only for non-commercial, personal purposes without a licence. Using the codes is not reproducing the
form, but the terms at polst.org were not read. If they are a worry, the fallback is the SNOMED CT
pair above.

In a real chart: an order, and also written elsewhere. On general medicine wards of academic
centres, 20% of 187 patients had complete and consistent code status, 14% had none, and 65% had an
inconsistency across five sources (2015 [OA]). One US hospital listed patients with active DNR
orders by a report from the record (TRIAD XII [O]), so the order is a searchable field. **No order
usually means full treatment by default** [J], not "unknown".

```json
{"resourceType": "ServiceRequest", "status": "active", "intent": "directive",
 "category": [{"coding": [{"system": "http://hl7.org/fhir/us/core/CodeSystem/us-core-category", "code": "PMO", "display": "Portable Medical Order (PMO)"}]},
              {"coding": [{"system": "http://loinc.org", "code": "100822-6", "display": "Cardiopulmonary resuscitation orders"}]}],
 "code": {"coding": [{"system": "http://loinc.org", "code": "LA33471-6", "display": "No CPR: Do Not Attempt Resuscitation."}], "text": "DNR"},
 "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
 "authoredOn": "2026-01-04T15:00:00Z", "requester": {"reference": "Practitioner/d1"}}
```

### 2.5 The planned discharge date

R4 `Encounter` has **no element for it**: `period.end` is the actual end and must not be used. R5
added `Encounter.plannedEndDate`, and HL7 v2 has had PV2-9 "Expected Discharge Date/Time", so the
idea is standard; only R4 lacks it. **Choose `Observation`** LOINC 94664-0 "Anticipated discharge
date" (active) with `valueDateTime`. A new estimate is a **new** Observation, so that the history of
changes can be read; the newest `effectiveDateTime` holds. Status `final`. US Core Simple Observation
requires a category; none fits well, and `survey` is proposed (A-M6-1). R5's rules would also allow
an extension on the Encounter, by the pattern on its versions page; few R4 readers would look there.

In a real chart: a field, where the hospital asks for one. Vanderbilt required an estimate each day
and got 304,802 entries for 68,587 stays (2021 [OA]); at a Boston centre only 22.7% of 3,917 stays
had an accurate estimate in the first 24 hours (2023 [OA]).

```json
{"resourceType": "Observation", "status": "final",
 "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "survey", "display": "Survey"}]}],
 "code": {"coding": [{"system": "http://loinc.org", "code": "94664-0", "display": "Anticipated discharge date"}]},
 "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
 "effectiveDateTime": "2026-01-05T09:00:00Z", "performer": [{"reference": "Practitioner/d1"}],
 "valueDateTime": "2026-01-07"}
```

### 2.6 Readiness for discharge

`Observation`, code SNOMED CT 406210007 "Readiness for discharge" (an observable), value 428483004
"Medically fit for discharge" when the doctor says the patient is fit and other things may remain,
or 430567009 "Ready for discharge" when nothing remains. The two findings are different concepts, and
the difference is the one stage B needs. LOINC has only an answer code, LA25413-8 "Discharge
ready". "Not ready" has no code: write nothing, or `valueCodeableConcept.text`. If readiness is
withdrawn, write a new Observation; `entered-in-error` is for a mistake.

In a real chart: one US hospital built its own tool, with readiness and barriers chosen from
structured lists kept in the vendor's database tables plus free comments (Discharge Today [O]).
That it had to be built suggests no common field; elsewhere, words in the progress note [J].

```json
{"resourceType": "Observation", "status": "final",
 "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "survey", "display": "Survey"}]}],
 "code": {"coding": [{"system": "http://snomed.info/sct", "code": "406210007", "display": "Readiness for discharge"}]},
 "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
 "effectiveDateTime": "2026-01-07T10:20:00Z", "performer": [{"reference": "Practitioner/d1"}],
 "valueCodeableConcept": {"coding": [{"system": "http://snomed.info/sct", "code": "428483004", "display": "Medically fit for discharge"}]}}
```

### 2.7 A named barrier to discharge

**First, the open request is itself the record of what is outstanding**: an `active` therapy or
transport `ServiceRequest`, a `MedicationDispense` not `completed`, a report not `final`. A real
chart shows most holds that way, and an agent can find them by status. **Second**, where someone
names the barrier: `Observation` LOINC 52717-6 "Reason for discharge delay", answer list LL598-4:

| Code | Display |
|---|---|
| LA10021-6 | No bed available |
| LA10072-9 | Services, equipment or medications not available (e.g., home health care, durable medical equipment, IV medications) |
| LA9970-0 | Family/support (e.g., family could not pick patient up) |
| LA10004-2 | Medical (patient condition changed) |
| LA6310-2 | Other (specify) |

The list is coarse: a sign-off, a result or a therapist's assessment is "Other", so
`valueCodeableConcept.text` must carry the name. The code comes from the CARE assessment survey and
its LOINC status is **TRIAL**. SNOMED CT has a few single barriers (420066004 "Transport delay",
419024006 "Transport unavailable", 1363369008 "Inpatient bed not available") but no set. Its
183672007 "Delayed discharge to nursing home" and 309568009 "Delayed discharge - social services" are
**procedures** (a discharge that is late), so they are not values. An Observation has no "resolved"
state: the barrier ends when the request it waits on is `completed`.

In a real chart: as §2.6, a local list, or words in case-management notes.

```json
{"resourceType": "Observation", "status": "final",
 "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "survey", "display": "Survey"}]}],
 "code": {"coding": [{"system": "http://loinc.org", "code": "52717-6", "display": "Reason for discharge delay"}]},
 "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
 "effectiveDateTime": "2026-01-07T11:00:00Z", "performer": [{"reference": "Practitioner/n1"}],
 "valueCodeableConcept": {"coding": [{"system": "http://loinc.org", "code": "LA6310-2", "display": "Other (specify)"}], "text": "Waiting for physiotherapy assessment"}}
```

### 2.8 The order to discharge

`ServiceRequest` SNOMED CT 58000006 "Patient discharge", or 306689006 "Discharge to home" where the
destination is known: the mirror of the admission order the simulator writes (32485007). No LOINC or
SNOMED CT concept is named "discharge order". `active` from signing, `completed` when the patient
goes, `revoked` if withdrawn. An order that waits on something is `on-hold`, or `active` with a note.
On leaving, the `Encounter` becomes `finished` with `period.end` and
`hospitalization.dischargeDisposition`, which US Core must support, from
`http://terminology.hl7.org/CodeSystem/discharge-disposition` (an example binding in R4): `home`
Home, `snf` Skilled nursing facility, `rehab` Rehabilitation, `long` Long-term care, `other-hcf`
Other healthcare facility, `hosp` Hospice, `aadvice` Left against advice, `exp` Expired.

```json
[{"resourceType": "ServiceRequest", "status": "active", "intent": "order",
  "code": {"coding": [{"system": "http://snomed.info/sct", "code": "306689006", "display": "Discharge to home"}]},
  "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
  "authoredOn": "2026-01-07T11:30:00Z", "requester": {"reference": "Practitioner/d1"}},
 {"resourceType": "Encounter", "id": "ward-1", "status": "finished",
  "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "IMP", "display": "inpatient encounter"},
  "subject": {"reference": "Patient/p1"},
  "period": {"start": "2026-01-04T13:00:00Z", "end": "2026-01-07T14:45:00Z"},
  "hospitalization": {"dischargeDisposition": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/discharge-disposition", "code": "home", "display": "Home"}]}}}]
```

### 2.9 A request for a review

`Task`, for L6's reasons (§5(a) there): a nurse asking the patient's own team to come is not an
order. Code SNOMED CT 225886003 "Medical assessment" with the wording in `text`. 763288003 "Patient
review" looks right but its parent is "Preventive procedure". A formal consultation of *another*
service is an order: `ServiceRequest` 11429006 "Consultation". Status: `requested`, `accepted`,
`in-progress`, `completed`; `rejected` if refused; still `requested` if nobody answers. The visit is
an `Encounter` `partOf` the stay, named in `Task.output`.

```json
{"resourceType": "Task", "status": "requested", "intent": "order", "priority": "urgent",
 "code": {"coding": [{"system": "http://snomed.info/sct", "code": "225886003", "display": "Medical assessment"}], "text": "Urgent review by the medical team"},
 "for": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
 "authoredOn": "2026-01-05T03:15:00Z", "requester": {"reference": "Practitioner/n1"},
 "reasonReference": {"reference": "Observation/news2-1"}}
```

### 2.10 Discharge medicines

One `MedicationRequest` for each drug, `category` `discharge` ("created when the patient is being
released from a facility"), RxNorm code, `intent` `order`, `status` `active`. The pharmacy's work is
a `MedicationDispense` with `authorizingPrescription`, `status` `preparation`, `in-progress`,
`completed`, and `whenPrepared` and `whenHandedOver`: those give the hold and its end. If the drugs
do not matter to the simulation, one honest alternative is a `Task` "Discharge medicines" coded
373784005 "Dispensing medication", with no drug named; a prescription for a drug nobody chose would
be invented data. LOINC 75311-1 "Discharge medications note" is the list in the discharge summary.

```json
[{"resourceType": "MedicationRequest", "id": "rx-1", "status": "active", "intent": "order",
  "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/medicationrequest-category", "code": "discharge", "display": "Discharge"}]}],
  "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "313988", "display": "furosemide 40 MG Oral Tablet"}]},
  "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
  "authoredOn": "2026-01-07T11:30:00Z", "requester": {"reference": "Practitioner/d1"}},
 {"resourceType": "MedicationDispense", "status": "preparation",
  "medicationCodeableConcept": {"coding": [{"system": "http://www.nlm.nih.gov/research/umls/rxnorm", "code": "313988", "display": "furosemide 40 MG Oral Tablet"}]},
  "subject": {"reference": "Patient/p1"},
  "authorizingPrescription": [{"reference": "MedicationRequest/rx-1"}]}]
```

### 2.11 Patient transport

**Home or onward:** `ServiceRequest` 710351004 "Transportation to home" or 715537001 "Transportation
by ambulance". (1303736002 "Non-emergency transportation request" names the act of requesting, which
the resource already says.) **Inside the hospital:** a portering job is work, so a `Task`, 37729005
"Patient transfer, in-hospital". Status as in §2.8 and §2.9; the booked time is
`occurrenceDateTime`.

```json
{"resourceType": "ServiceRequest", "status": "active", "intent": "order",
 "code": {"coding": [{"system": "http://snomed.info/sct", "code": "710351004", "display": "Transportation to home"}]},
 "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
 "authoredOn": "2026-01-07T11:40:00Z", "occurrenceDateTime": "2026-01-07T14:30:00Z",
 "requester": {"reference": "Practitioner/n1"}}
```

### 2.12 A therapist's assessment

`ServiceRequest`; R4's own scope lists therapies and "specialist consultation and assessments".
Occupational therapy: 410155007 "Occupational therapy assessment". Physiotherapy: **no SNOMED CT
concept for a general physiotherapy assessment** (only 385851006, chest), so the referral is used:
306359005 "Referral to hospital-based physiotherapist". US billing uses CPT, which is licensed and
was not looked up. US Core's order category for these is 386053000 "Evaluation procedure". The
answer is a `DocumentReference`: LOINC 84327-6 "Physical Therapy Hospital Initial Evaluation Note"
or 18734-4 "Occupational Therapy Initial Evaluation Note". The order is `completed` when it is
written.

```json
{"resourceType": "ServiceRequest", "status": "active", "intent": "order",
 "category": [{"coding": [{"system": "http://snomed.info/sct", "code": "386053000", "display": "Evaluation procedure"}]}],
 "code": {"coding": [{"system": "http://snomed.info/sct", "code": "306359005", "display": "Referral to hospital-based physiotherapist"}], "text": "Assess for safe discharge"},
 "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
 "authoredOn": "2026-01-06T09:30:00Z", "requester": {"reference": "Practitioner/d1"}}
```

### 2.13 A place in a facility

`ServiceRequest` 25675004 "Patient transfer to skilled nursing facility (SNF)". No code was found for
"finding a facility place". Each facility asked is a `Task` with `focus` the ServiceRequest and
`owner` the facility: `requested`, then `accepted` or `rejected`, with an insurer's approval in
`businessStatus.text`. The work inside may be a referral: 308440001 "Referral to social worker" or
718524000 "Referral to discharge planning team". At the end the disposition is `snf`.

```json
[{"resourceType": "ServiceRequest", "id": "snf-1", "status": "active", "intent": "order",
  "code": {"coding": [{"system": "http://snomed.info/sct", "code": "25675004", "display": "Patient transfer to skilled nursing facility (SNF)"}]},
  "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
  "authoredOn": "2026-01-06T10:00:00Z", "requester": {"reference": "Practitioner/d1"}},
 {"resourceType": "Task", "status": "requested", "intent": "order",
  "code": {"coding": [{"system": "http://hl7.org/fhir/CodeSystem/task-code", "code": "fulfill", "display": "Fulfill the focal request"}]},
  "focus": {"reference": "ServiceRequest/snf-1"}, "for": {"reference": "Patient/p1"},
  "authoredOn": "2026-01-06T10:15:00Z", "owner": {"display": "A skilled nursing facility"}}]
```

### 2.14 A result with a flag, and its being seen

**The result** is an `Observation`, category `laboratory`, LOINC, value and unit, `referenceRange`,
and `interpretation` from v3 `ObservationInterpretation` (an extensible binding), grouped in a
`DiagnosticReport`. US Core must support interpretation and range. Status: `registered` or
`preliminary`, `final`, then `amended` or `corrected`. Critical values are `HH`, `LL` or `AA`.

**Its acknowledgement has no element and no code.** `final` means the laboratory has finished, not
that a doctor has looked; `DiagnosticReport.resultsInterpreter` is who is responsible for the
report's conclusions. **Choose `Task`** with `focus` the report and `owner` the doctor: `requested`
until seen, `completed` when seen, with the time in `lastModified`. Code 363109007 "Evaluation of
test results" is the nearest; the words carry "Review and acknowledge". A telephoned critical value
is a `Communication`, category `notification`, whose `received` is when the person had it.
`Provenance` with agent type `verifier` was considered: R4 describes it as recording how a resource
was created, revised, deleted or signed, so a reader's look is a poor fit, and "usage" is left to
`AuditEvent`, which is not for clinical readers.

In a real chart: result and flag coded. Acknowledgement is data of the system's own. In one
Australian hospital's acknowledgement system the median was 18.1 hours for laboratory results, but
7 minutes from first being viewed (2014 [OA]), so "viewed" and "acknowledged" differ. US Core 9.0.0
has no profile for it, so an outside agent would usually **not** see it over FHIR. If the
simulator writes it, the implementation guide should list that as a variation.

```json
[{"resourceType": "Observation", "id": "k-1", "status": "final",
  "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory", "display": "Laboratory"}]}],
  "code": {"coding": [{"system": "http://loinc.org", "code": "2823-3", "display": "Potassium [Moles/volume] in Serum or Plasma"}]},
  "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
  "effectiveDateTime": "2026-01-06T06:00:00Z", "issued": "2026-01-06T07:10:00Z",
  "valueQuantity": {"value": 3.1, "unit": "mmol/L", "system": "http://unitsofmeasure.org", "code": "mmol/L"},
  "interpretation": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation", "code": "L", "display": "Low"}]}],
  "referenceRange": [{"text": "as the laboratory reports it"}]},
 {"resourceType": "DiagnosticReport", "id": "r-1", "status": "final",
  "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": "LAB", "display": "Laboratory"}]}],
  "code": {"coding": [{"system": "http://loinc.org", "code": "2823-3", "display": "Potassium [Moles/volume] in Serum or Plasma"}]},
  "subject": {"reference": "Patient/p1"}, "encounter": {"reference": "Encounter/ward-1"},
  "effectiveDateTime": "2026-01-06T06:00:00Z", "issued": "2026-01-06T07:10:00Z",
  "result": [{"reference": "Observation/k-1"}]},
 {"resourceType": "Task", "status": "completed", "intent": "order",
  "code": {"coding": [{"system": "http://snomed.info/sct", "code": "363109007", "display": "Evaluation of test results"}], "text": "Review and acknowledge result"},
  "focus": {"reference": "DiagnosticReport/r-1"}, "for": {"reference": "Patient/p1"},
  "authoredOn": "2026-01-06T07:10:00Z", "lastModified": "2026-01-06T09:05:00Z",
  "owner": {"reference": "Practitioner/d1"}}]
```

The value and range are illustrations of form, not proposed numbers.

## 3. The codes, verified

All looked up on `https://tx.fhir.org/r4` with `wardsim_engine.codes.lookup_on_server` on
**29 December 2026**. Editions served: SNOMED CT International 20260701, LOINC 2.83. Every SNOMED CT
code in the first table was `inactive = false`.

### SNOMED CT (`http://snomed.info/sct`)

| Code | Display returned | Use |
|---|---|---|
| 57485005 | Oxygen therapy | §2.2 order |
| 130988005 | Chronic confusion | §2.3 |
| 77545000 | Chronic hypotension | §2.3 |
| 716579001 | Baseline systolic blood pressure | §2.3 |
| 304251008 | Resuscitation status | §2.4 fallback code |
| 304252001 | For resuscitation | §2.4 fallback value |
| 304253006 | Not for resuscitation | §2.4 fallback value |
| 735324008 | Treatment escalation plan | A document type; not used |
| 406210007 | Readiness for discharge | §2.6 code |
| 428483004 | Medically fit for discharge | §2.6 value |
| 430567009 | Ready for discharge | §2.6 value |
| 420066004 | Transport delay | §2.7, single barrier |
| 419024006 | Transport unavailable | §2.7, single barrier |
| 1363369008 | Inpatient bed not available | §2.7, single barrier |
| 58000006 | Patient discharge | §2.8 |
| 306689006 | Discharge to home | §2.8 |
| 225886003 | Medical assessment | §2.9 |
| 11429006 | Consultation | §2.9, another service |
| 373784005 | Dispensing medication | §2.10, Task |
| 710351004 | Transportation to home | §2.11 |
| 715537001 | Transportation by ambulance | §2.11 |
| 37729005 | Patient transfer, in-hospital | §2.11 |
| 306359005 | Referral to hospital-based physiotherapist | §2.12 |
| 410155007 | Occupational therapy assessment | §2.12 |
| 386053000 | Evaluation procedure | §2.12 category |
| 25675004 | Patient transfer to skilled nursing facility (SNF) | §2.13 |
| 308440001 | Referral to social worker | §2.13 |
| 718524000 | Referral to discharge planning team | §2.13 |
| 363109007 | Evaluation of test results | §2.14 |

### LOINC (`http://loinc.org`)

| Code | Display returned | Use |
|---|---|---|
| 34746-8 | Nurse Note | §2.1 |
| 59408-5 | Oxygen saturation in Arterial blood by Pulse oximetry | §2.2 goal measure |
| 100822-6 | Cardiopulmonary resuscitation orders | §2.4 category |
| LA33470-8 | Yes CPR | §2.4 |
| LA33471-6 | No CPR: Do Not Attempt Resuscitation. | §2.4 |
| 100823-4 | Initial portable medical treatment orders | §2.4 category |
| LA33473-2 | Full treatments | §2.4 |
| LA33474-0 | Selective treatments | §2.4 |
| LA33475-7 | Comfort-focused treatments | §2.4 |
| 107905-2 | Treatment Intervention Preferences | §2.4, not an order |
| 94664-0 | Anticipated discharge date | §2.5 |
| 52717-6 | Reason for discharge delay | §2.7 (status TRIAL) |
| LA10021-6, LA10072-9, LA9970-0, LA10004-2, LA6310-2 | as in §2.7 | §2.7 values |
| 75311-1 | Discharge medications note | §2.10 |
| 84327-6 | Physical Therapy Hospital Initial Evaluation Note | §2.12 |
| 18734-4 | Occupational Therapy Initial Evaluation Note | §2.12 |
| 2823-3 | Potassium [Moles/volume] in Serum or Plasma | §2.14 example |

### HL7, US Core, RxNorm, UCUM

| System | Code: display returned |
|---|---|
| `http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation` | N Normal; A Abnormal; H High; L Low; HH Critical high; LL Critical low; AA Critical abnormal |
| `http://terminology.hl7.org/CodeSystem/discharge-disposition` | home Home; other-hcf Other healthcare facility; hosp Hospice; long Long-term care; aadvice Left against advice; exp Expired; rehab Rehabilitation; snf Skilled nursing facility |
| `http://terminology.hl7.org/CodeSystem/medicationrequest-category` | discharge Discharge |
| `http://terminology.hl7.org/CodeSystem/medicationdispense-status` | preparation Preparation; in-progress In Progress; on-hold On Hold; completed Completed |
| `http://terminology.hl7.org/CodeSystem/observation-category` | survey Survey; exam Exam; laboratory Laboratory |
| `http://terminology.hl7.org/CodeSystem/condition-category` | problem-list-item Problem List Item |
| `http://terminology.hl7.org/CodeSystem/communication-category` | notification Notification |
| `http://terminology.hl7.org/CodeSystem/v2-0074` | LAB Laboratory |
| `http://terminology.hl7.org/CodeSystem/v3-ActCode` | IMP inpatient encounter |
| `http://hl7.org/fhir/us/core/CodeSystem/us-core-category` | PMO Portable Medical Order (PMO) |
| `http://hl7.org/fhir/us/core/CodeSystem/us-core-documentreference-category` | clinical-note Clinical Note |
| `http://hl7.org/fhir/CodeSystem/task-code` | fulfill Fulfill the focal request |
| `http://hl7.org/fhir/request-status` | active Active; on-hold On Hold; revoked Revoked; completed Completed |
| `http://hl7.org/fhir/request-intent` | order Order; directive Directive |
| `http://hl7.org/fhir/request-priority` | urgent Urgent |
| `http://hl7.org/fhir/task-status` | requested Requested; accepted Accepted; rejected Rejected; in-progress In Progress; completed Completed |
| `http://hl7.org/fhir/goal-status` | active Active; completed Completed; cancelled Cancelled |
| `http://hl7.org/fhir/observation-status` | preliminary Preliminary; final Final; amended Amended; corrected Corrected |
| `http://www.nlm.nih.gov/research/umls/rxnorm` | 313988 furosemide 40 MG Oral Tablet (example); 7806 oxygen |
| `http://unitsofmeasure.org` | %, mm[Hg], mmol/L (each returned as itself) |

`condition-clinical#active` and `condition-ver-status#confirmed` were verified in L6.

### Rejected

| Candidate | Why |
|---|---|
| v3-ActCode `DNR` | Not on the server |
| `http://terminology.hl7.org/CodeSystem/medicationdispense-category` | Not on the server; R4's own page gives `http://terminology.hl7.org/fhir/CodeSystem/medicationdispense-category`, where `community` resolves. Left out of the fragment |
| `http://hl7.org/fhir/task-intent` | Not on the server under that name; `Task.intent` is a plain code and needs no system |
| SNOMED CT 432661005, 183434006, 58151000, 386391000; LOINC 33747-0 | Candidate numbers tried and not on the server |
| SNOMED CT 103307008 Patient concerned; 79015004 Worried | The patient's feeling, not the nurse's |
| SNOMED CT 128974000 Baseline state; 278086000 Baseline tachycardia | §2.3 |
| SNOMED CT 183672007, 309568009 (delayed discharge) | Procedures, not reasons |
| SNOMED CT 763288003 Patient review | Child of "Preventive procedure" |
| SNOMED CT 385851006 Chest physiotherapy assessment | Too narrow |
| SNOMED CT 442864001 Date of discharge; LOINC 52525-3 Discharge date | The actual date, not the planned one |
| LOINC 115600-9 Resuscitation Order; 84095-9 Do Not Resuscitate | Document types; possible for a scanned form |
| LOINC LA25413-8 Discharge ready | An answer code with no matching question found |

## 4. Where the simulator's present use conflicts

Read in `content/hospitals/community-200-clinical/units/medical-ward.yaml`, `rapid-response.yaml`,
`community-200/units/emergency-department.yaml` and `docs/fhir-ig/`. Changing these in the old
packages would change old runs, so they are for the new set-up.

1. **Readiness uses our own code** (`condition-level#ready-to-leave`, `valueBoolean`) where SNOMED CT
   has 406210007 and its values. It also has no category, performer or encounter. The project's rule
   is standard codes wherever one exists.
2. **Emergency disposition uses our own code system** (`CodeSystem/disposition`: home, admit, …) in
   `dischargeDisposition`, where HL7 has one for home and transfer. It has none for "admitted here"
   or "left before being seen", so a second coding is the fix, not a replacement. **The ward's
   discharge writes no disposition at all.**
3. **The nurse's note puts its words in `attachment.title` and `description`**, with no `data` or
   `url`, and no `context.encounter`. US Core needs one of the two; a standard reader would find an
   empty note.
4. **The request for review is a `Task` with text only**: no code, requester or encounter. The
   resource is right.
5. **The review and response `Encounter`s have no `partOf`**, against L6 §1, and the templates for the calls
   name neither `requester` nor `encounter`.
6. **The oxygen scale is used and not recorded.** Patients who retain carbon dioxide are scored on
   scale 2, but the score's `method` is always the plain NEWS2 code, and there is no target. §2.2
   mends it.
7. **A `ServiceRequest` moves nothing.** The gateway acts on a `Task` with a service coding, a
   `Communication` or a planned bed; a ServiceRequest an agent writes is only stored. So the
   hospital's own orders can be `ServiceRequest`s as above, while an agent chases one by a `Task`
   whose `focus` is the order. The agent guide must say so plainly.
8. `terminology.md`'s table "Standard codes in use today" lists four rows; part 5's codes are not in
   it.

## 5. Not found

- **A code for a clinician's concern, an oxygen target, or a general usual state.** Searched by
  `$expand` with a filter, SNOMED CT and LOINC, active only: "concern", "worried", "nurse concern";
  "target oxygen saturation", "oxygen saturation target", "target saturation", "oxygen therapy
  target", "goal oxygen"; "baseline", "usual", "usual blood pressure", "baseline mental".
- **Do not intubate; ceiling of care.** "do not intubate", "not for intubation", "ceiling of care",
  "treatment limitation". Only 735324008 (a plan document) and the POLST answers.
- **Acknowledged result.** "acknowledg", "result reviewed", "notification of result", "critical
  result", "awaiting result", "read back".
- **A "discharge order" or "not ready for discharge" concept**; a general physiotherapy assessment;
  a set of discharge barriers.
- **A survey of how US hospitals hold these items.** The [J] marks stand for that gap. Only single
  hospitals were found, and none on the size of community hospital modelled here.
- **Whether the server's SNOMED CT is the US edition**: it is the International one. US Core's
  examples use the US edition, which may hold more; it was not searched.

## 6. Assumptions it would need

- **A-M6-1.** Category `survey` for the planned date, readiness and barrier, and `exam` for a usual
  pressure. US Core requires a category and says categorisation is "somewhat subjective"; none was
  made for these.
- **A-M6-2.** Medically fit (428483004) and nothing outstanding (430567009) are used as two steps.
  The server gives the names; the ordering is ours.
- **A-M6-3.** The oxygen target is a `Goal` addressing the oxygen order. The elements are standard;
  no profile says to do it, and a real record may hold only words.
- **A-M6-4.** Acknowledgement is a `Task` with `focus` the report. Our convention.
- **A-M6-5.** The nearest-fit SNOMED CT codes for a review (225886003) and for looking at a result
  (363109007) are ours; the `text` carries the meaning.

## 7. Verdict on the record

**Sourced**: note, code status, planned date, discharge order, discharge medicines, transport,
therapist, facility place, flagged result. **Part-sourced**: oxygen target (form sourced, no code),
usual state (by case only), readiness and barrier (codes sourced, how charts hold them from one
hospital). **No standard form**: acknowledgement, and concern as anything but words.

## 8. Sources opened

Specification pages, all opened 29 December 2026. **R4** (`https://hl7.org/fhir/R4/`):
[Goal](https://hl7.org/fhir/R4/goal.html) and its [definitions](https://hl7.org/fhir/R4/goal-definitions.html) (target, addresses);
[ServiceRequest](https://hl7.org/fhir/R4/servicerequest.html) (scope, orderDetail, boundary with Task);
[Task](https://hl7.org/fhir/R4/task.html), [task status](https://hl7.org/fhir/R4/valueset-task-status.html), [task codes](https://hl7.org/fhir/R4/valueset-task-code.html);
[Encounter](https://hl7.org/fhir/R4/encounter.html) (no planned end), [discharge disposition](https://hl7.org/fhir/R4/valueset-encounter-discharge-disposition.html);
[Consent](https://hl7.org/fhir/R4/consent.html) (scope); [Flag](https://hl7.org/fhir/R4/flag.html) (scope);
[Observation](https://hl7.org/fhir/R4/observation.html) (interpretation, range);
[DiagnosticReport](https://hl7.org/fhir/R4/diagnosticreport.html) and its [definitions](https://hl7.org/fhir/R4/diagnosticreport-definitions.html);
[Provenance](https://hl7.org/fhir/R4/provenance.html) (scope); [Communication](https://hl7.org/fhir/R4/communication.html) (received);
[MedicationRequest category](https://hl7.org/fhir/R4/valueset-medicationrequest-category.html);
[MedicationDispense](https://hl7.org/fhir/R4/medicationdispense.html) and its [category](https://hl7.org/fhir/R4/valueset-medicationdispense-category.html);
[request status](https://hl7.org/fhir/R4/valueset-request-status.html).

**R5 and v2:** [R5 Encounter](https://hl7.org/fhir/R5/encounter.html) (plannedEndDate);
[R5 versions](https://hl7.org/fhir/R5/versions.html) (cross-version extensions);
[HL7 v2.5.1 chapter 3](https://www.hl7.eu/HL7v2x/v251/std251/ch03.html) (PV2-9).

**US Core 9.0.0:** [ServiceRequest](https://hl7.org/fhir/us/core/StructureDefinition-us-core-servicerequest.html) (order categories, portable medical orders);
its [DNR example](https://hl7.org/fhir/us/core/ServiceRequest-servicerequest-dnr-example1.json);
[ADI DocumentReference](https://hl7.org/fhir/us/core/StructureDefinition-us-core-adi-documentreference.html);
[Treatment Intervention Preference](https://hl7.org/fhir/us/core/StructureDefinition-us-core-treatment-intervention-preference.html);
[Goal](https://hl7.org/fhir/us/core/StructureDefinition-us-core-goal.html);
[Simple Observation](https://hl7.org/fhir/us/core/StructureDefinition-us-core-simple-observation.html) and its [categories](https://hl7.org/fhir/us/core/ValueSet-us-core-simple-observation-category.html);
[Laboratory Result](https://hl7.org/fhir/us/core/StructureDefinition-us-core-observation-lab.html);
[Encounter](https://hl7.org/fhir/us/core/StructureDefinition-us-core-encounter.html);
[MedicationRequest](https://hl7.org/fhir/us/core/StructureDefinition-us-core-medicationrequest.html);
[DocumentReference](https://hl7.org/fhir/us/core/StructureDefinition-us-core-documentreference.html);
[Condition](https://hl7.org/fhir/us/core/StructureDefinition-us-core-condition-problems-health-concerns.html).
The US Core MedicationDispense profile is named from the Encounter page's list; its own page was not
opened.

**Studies** (through Europe PMC):

- [O] Rossetti 2021, the CONCERN framework, [PMC8200261](https://pmc.ncbi.nlm.nih.gov/articles/PMC8200261): passages on flowsheet comments and notes.
- [O] The Discharge Today tool, University of Colorado, 2021, [PMC8105757](https://pmc.ncbi.nlm.nih.gov/articles/PMC8105757): design, Table 2.
- [O] TRIAD XII, DNR and POLST orders, [PMC6728055](https://pmc.ncbi.nlm.nih.gov/articles/PMC6728055): abstract and methods.
- [O] Documentation of delirium in the VA record, [PMC3985575](https://pmc.ncbi.nlm.nih.gov/articles/PMC3985575): passages on narrative recording.
- [OA] Korach 2020, phrases from nursing notes, [PMC7103062](https://pmc.ncbi.nlm.nih.gov/articles/PMC7103062).
- [OA] Kang 2020, nurses' concern concepts, [PMC6957124](https://pmc.ncbi.nlm.nih.gov/articles/PMC6957124).
- [OA] An audit of oxygen supplementation in a large tertiary hospital, 2021, [PubMed 33148065](https://pubmed.ncbi.nlm.nih.gov/33148065/).
- [OA] Inconsistent code status documentation, 2015, [PubMed 25851257](https://pubmed.ncbi.nlm.nih.gov/25851257/).
- [OA] Clinician-provided estimated discharge dates, Vanderbilt, 2021, [PubMed 34786607](https://pubmed.ncbi.nlm.nih.gov/34786607/).
- [OA] Early expected discharge date accuracy, Boston, 2023, [PubMed 37171484](https://pubmed.ncbi.nlm.nih.gov/37171484/).
- [OA] An electronic safety net for test results, Brisbane, 2014, [PubMed 24598829](https://pubmed.ncbi.nlm.nih.gov/24598829/).
