# WardSim — FHIR Guide

The authoritative reference for everything FHIR in WardSim: the data model, **how to get
codes right**, the terminology-server strategy, bundle/seeding conventions, and validation.
Referenced from [`ARCHITECTURE.md`](./ARCHITECTURE.md) (§4.1, §5, §16.5, §18) and
[`DEVELOPMENT_PLAN.md`](./DEVELOPMENT_PLAN.md) (implementer note, Phases 1–2 and 12).

> **Provenance:** the terminology and coding guidance here is distilled from a prior, evaluated
> FHIR-authoring project (an IPS-bundle writer). This document is **self-contained** — an
> implementer does not need that project. Where a runnable helper is described, WardSim should
> ship its own copy (see §4.4 and the development plan).

WardSim is **not** building IPS clinical-summary documents. It builds **operational + clinical**
resources for hospital scenarios (schedules, appointments, staffing, devices, conditions). So we
borrow the *coding discipline* from IPS work, not its `Composition`/section structure.

---

## 1. Version & scope

- **FHIR R4 (4.0.1)** everywhere — server, client, seed data, examples.
- Profiles: target **base R4** resource definitions. Do not adopt IPS or US-Core profiles unless
  a scenario specifically needs them; base R4 keeps seed data simple and HAPI-validatable.
- Server: **HAPI FHIR** (R4) is WardSim's EHR and the single source of truth (ARCHITECTURE §4.1).

---

## 2. The golden rule: verify every code — never hallucinate

This is the single most important lesson carried over from prior FHIR work, and it has been
validated by evals:

> **LLMs are good at recognizing "this is osteoarthritis of the knee" but bad at recalling
> "SNOMED CT 239873007". A remembered code looks right, passes schema validation, and resolves
> to nothing — or worse, to the wrong concept.**

Therefore, for **every coded element** in seed data or scenario effects:

1. **Look the code up** by text against a terminology server (`find`).
2. **Verify** any code you intend to emit resolves and (ideally) is **active** (`verify`).
3. **Never** hand-write a code from memory. If you can't find/verify it, **coarsen** the concept
   to a more general code you *can* verify, or flag it — but stay correct. Don't paper over a
   `not-found` by guessing a similar-looking code.
4. Don't fabricate **required values** you don't have (dates, etc.) — use `dataAbsentReason`
   (§7.3), don't invent.

This applies to authoring seed bundles by hand, the authoring CLI, and the `wardsim-scenario`
Skill alike.

---

## 3. Code systems & canonical URIs

Use these exact system URIs (a wrong/missing `system` is a common validator failure):

```
SNOMED CT     http://snomed.info/sct
LOINC         http://loinc.org
RxNorm        http://www.nlm.nih.gov/research/umls/rxnorm
ICD-10-CM     http://hl7.org/fhir/sid/icd-10-cm
ICD-10 (WHO)  http://hl7.org/fhir/sid/icd-10
CVX           http://hl7.org/fhir/sid/cvx
UCUM          http://unitsofmeasure.org
ATC           http://www.whocc.no/atc
NDC           http://hl7.org/fhir/sid/ndc
```

Plus HL7 terminology code systems used on operational resources, e.g.
`http://terminology.hl7.org/CodeSystem/...` (appointment-type, service-type, practitioner-role,
v3-ActCode/RoleCode, etc.) — verify these against the FHIR server too where a ValueSet binding
applies.

---

## 4. Terminology strategy

### 4.1 Prefer a FHIR terminology server (general rule)
Resolve and validate codes through **FHIR terminology operations** wherever possible — they are
standard, server-agnostic, and return canonical displays:

- **`ValueSet/$expand`** with a text `filter` → find candidate codes (search by text).
- **`CodeSystem/$lookup`** by `system` + `code` → verify a code exists and get its display /
  `inactive` status.
- **`CodeSystem/$validate-code`** / **`ValueSet/$validate-code`** → confirm a code is valid
  (and, for `$validate-code` against a ValueSet, that it's a member of a binding).

### 4.2 The public SNOMED problem → use `tx.fhir.org`
**The public IHTSDO/Snowstorm SNOMED APIs are not reliably reachable from program code.** Do not
depend on them. Use the **HL7 public FHIR R4 terminology server** instead:

```
https://tx.fhir.org/r4
```

It hosts SNOMED CT (and LOINC and more) and supports the standard `$expand` / `$lookup` /
`$validate-code` operations. This is WardSim's **default** terminology server for authoring.

> Caveats: `tx.fhir.org` is a shared public service (possible rate limits / occasional
> downtime). For reliability you can point at a **local terminology server** or configure
> **HAPI** with terminology loaded; the operations are identical. Keep the server URL
> configurable (`WARDSIM_TX_URL`, default `https://tx.fhir.org/r4`).

### 4.3 Validate at load time with HAPI
The EHR server (HAPI) can validate seeded resources: `POST [base]/Resource/$validate`. Use this
as a backstop in `wardsim scenario validate` (§8 / dev-plan Phase 2). HAPI ships with some
terminology (e.g. LOINC) and can be configured to validate codes against `tx.fhir.org`. Treat a
HAPI `$validate` error as a blocker; treat terminology *warnings* (unverified binding) as
advisory but worth resolving.

### 4.4 The `terminology_lookup` helper (WardSim should ship one)
Bundle a small CLI in the scenario tooling (and the `wardsim-scenario` Skill) with two modes —
this is what makes "verify every code" cheap. Contract (mirrors the proven prior design):

```
terminology_lookup find   --system <key> --text "<description>" [--limit 5]
terminology_lookup verify --system <key> --code <code> [--text "<hint>"]
```
- `<key>` ∈ `snomed | loinc | rxnorm | icd10cm | cvx`. JSON to stdout; **exit 0 always** —
  callers parse `status` (`ok | not-found | network-error | unsupported-system`).
- `find` → `{status, system, matches:[{code, display}]}`.
- `verify` → `{status, system, code, display, active?, matches_hint?}` where `matches_hint` is a
  token-overlap check between the canonical display and your hint text.
- **Never silently accept a system the helper can't check** — return `unsupported-system` so the
  caller flags it rather than trusting an unverified code.

Per-system backends and their gotchas are in §10. The key one: **SNOMED via `tx.fhir.org`
`$expand` pads results with low-ID irrelevant concepts at the tail** — filter client-side to rows
whose display shares ≥1 query token, then rank by token overlap (more = better) and shorter
display (more general) first.

---

## 5. Picking the right terminology per resource/field

| Resource / field | Preferred system | Also add when known |
|---|---|---|
| `Condition.code` (diagnoses) | SNOMED CT | ICD-10-CM / ICD-10 |
| `Procedure.code` / `ServiceRequest.code` | SNOMED CT | ICD-10-PCS / CPT |
| `AllergyIntolerance.code` | SNOMED CT **substance** | RxNorm (if a drug) |
| `Medication.code` / `MedicationRequest.medication[x]` | SNOMED product or RxNorm | ATC, NDC |
| `Observation.code` (labs & vitals) | LOINC | — |
| `Immunization.vaccineCode` | CVX | SNOMED, ATC |
| `Device.type` / `DeviceDefinition.type` | SNOMED CT | — |
| `Appointment.appointmentType` / `serviceType` | HL7/SNOMED valuesets | — |
| `PractitionerRole.code` / `.specialty` | `practitioner-role` / SNOMED specialty | — |
| `Location.type`, `HealthcareService.type` | HL7 service/role valuesets, SNOMED | — |
| `Flag.code`, `Communication`/`Task` codes | SNOMED CT (or local codes) | — |
| Units on any `Quantity` | **UCUM** (`http://unitsofmeasure.org`) | — |

---

## 6. WardSim resource → coding map (knee-replacement scenario)

ARCHITECTURE §5 lists the domain→resource mapping (and [`DOMAIN.md`](./DOMAIN.md) §9 the
clinical/operational rationale); this is the **coding** layer for the seed pack. **Every code
below MUST be looked up and verified** (§2) — the displays are the search text, not trusted codes.

| Concept | Resource.field | System | How to obtain the code |
|---|---|---|---|
| Knee osteoarthritis | `Condition.code` | SNOMED | `find --system snomed --text "osteoarthritis of knee"` → verify |
| Total knee replacement (ordered) | `ServiceRequest.code` | SNOMED | `find --system snomed --text "total knee replacement"` → verify |
| Total knee replacement (performed) | `Procedure.code` | SNOMED | same concept as above |
| Knee prosthesis (catalog) | `DeviceDefinition.type` | SNOMED | `find --system snomed --text "knee joint prosthesis"` → verify |
| Knee prosthesis (instance) | `Device.type` | SNOMED | same |
| OR location | `Location.type` | HL7 `v3-RoleCode` (e.g. `OR`) | verify against the bound ValueSet |
| Orthopedic surgery service | `HealthcareService.type` | SNOMED / service-type VS | `find` + `$validate-code` |
| Surgeon / nurse / anesthetist role | `PractitionerRole.code`,`.specialty` | `practitioner-role` / SNOMED specialty | `find` + verify |
| "Rep delayed" notification | `Communication` (no required code) | category VS if used | optional |
| Blocking alert on appointment | `Flag.code` | SNOMED or local | `find` + verify |
| Pre-op vitals/labs | `Observation.code` | LOINC (see §9 vitals list) | `find --system loinc` |

> Practicing what we preach: the doc deliberately does **not** assert raw SNOMED IDs here,
> because an unverified ID is exactly the failure mode §2 warns about. The scenario seed bundle
> stores the verified codes; this table tells you how to produce them.

---

## 7. Coding conventions & pitfalls

### 7.1 Multi-coding (parallel codings) is good practice
When you have more than one valid code for a concept (e.g. SNOMED + ICD-10 for a diagnosis, or
SNOMED + RxNorm + ATC for a drug), put them all on the **same** `CodeableConcept.coding` array.
This improves interoperability and lets agents match on whichever system they understand.

```json
"code": {
  "coding": [
    {"system":"http://snomed.info/sct","code":"<verified>","display":"Osteoarthritis of knee"},
    {"system":"http://hl7.org/fhir/sid/icd-10-cm","code":"<verified>","display":"..."}
  ]
}
```

### 7.2 `AllergyIntolerance.code` is the **substance**, not "Allergy to X"
- **Right:** the substance, e.g. SNOMED "Substance with penicillin structure", or RxNorm
  "Penicillin".
- **Wrong:** SNOMED "Allergy to penicillin" / "Latex allergy" — those are *condition* concepts
  and belong on `Condition.code`, not here.
- "No known allergy" is asserted with the negation substance concept (e.g. SNOMED "No known food
  allergy"), as a real `AllergyIntolerance`, when the source explicitly says so.

### 7.3 `dataAbsentReason` — don't fabricate required values
When a **required primitive** is genuinely unknown, omit the value and add the underscore-sibling
extension instead of inventing data:

```json
"_occurrenceDateTime": {
  "extension": [{"url":"http://hl7.org/fhir/StructureDefinition/data-absent-reason",
                 "valueCode":"unknown"}]
}
```
For absent **coded/complex** elements (e.g. `Observation.value[x]`), use a `dataAbsentReason`
CodeableConcept sibling. Allowed R4 codes: `unknown, asked-unknown, temp-unknown, not-asked,
asked-declined, masked, not-applicable, unsupported, as-text, error, not-a-number,
negative-infinity, positive-infinity, not-performed, not-permitted`.

### 7.4 Prefer active concepts
`verify` returns `active`. Avoid inactive/retired SNOMED concepts in seed data unless a scenario
deliberately needs one. Prefer the most **specific clinically faithful** match; for ties prefer
the shorter/more general display only when the specific one isn't warranted.

### 7.5 UCUM for all quantities
Any `Quantity` (vitals, labs, dosages) must use `system: http://unitsofmeasure.org` with a UCUM
`code`. Common codes: `/min`, `Cel`, `mm[Hg]`, `kg`, `cm`, `%`, `mg/dL`, `mmol/L`, `mL/min/{1.73_m2}`.

---

## 8. Bundles & seeding conventions

Seed data is loaded as a **FHIR transaction `Bundle`** POSTed to the server base. Get the
references right or the whole load fails or silently dangles.

- `Bundle.type` = `"transaction"` for seeding (vs `"document"` for clinical summaries — different
  use case; WardSim uses **transaction**).
- **Intra-bundle references use `urn:uuid:`**: each entry has
  `"fullUrl": "urn:uuid:<uuid>"`, the resource refers to others by
  `"reference": "urn:uuid:<same-uuid>"`, and **every entry carries a `request`**:
  ```json
  { "fullUrl":"urn:uuid:1a2b...", "resource":{...},
    "request": { "method":"POST", "url":"Patient" } }
  ```
- On a transaction, the server assigns real IDs and rewrites the `urn:uuid:` references.
  **Capture the returned IDs** (the response Bundle maps each `urn:uuid:` to its created
  resource) so later scenario effects can `update`/reference them.
- Don't mix absolute `https://…/Type/id` fullUrls with `urn:uuid:` in the same seed bundle; pick
  `urn:uuid:` for seeds (simplest and server-independent).
- Set `meta.profile` only if you intend to validate against that profile (base R4 needs none).

This is the most common FHIR seeding mistake — verify a dry-run load resolves every reference
(§4.3 / dev-plan Phase 2 acceptance).

---

## 9. Vital-signs LOINC quick reference

For pre-op observations in scenarios (verify before use, but these are the canonical ones):

| LOINC | Vital | UCUM |
|---|---|---|
| 8867-4 | Heart rate | `/min` |
| 9279-1 | Respiratory rate | `/min` |
| 8310-5 | Body temperature | `Cel` |
| 8302-2 | Body height | `cm` |
| 29463-7 | Body weight | `kg` |
| 39156-5 | BMI | `kg/m2` |
| 85354-9 | Blood pressure panel | — |
| 8480-6 | Systolic BP | `mm[Hg]` |
| 8462-4 | Diastolic BP | `mm[Hg]` |
| 59408-5 | O₂ saturation (pulse oximetry) | `%` |

All vital-sign Observations carry `category` =
`{system:"http://terminology.hl7.org/CodeSystem/observation-category", code:"vital-signs"}`,
`code.system = http://loinc.org`, and `valueQuantity.system = http://unitsofmeasure.org`.

---

## 10. Appendix — terminology API contracts (self-contained)

These let an implementer rebuild the `terminology_lookup` helper without the source project.
All return JSON; the helper should never raise — it maps failures to a `status`.

### SNOMED CT — `tx.fhir.org` (FHIR; **default/preferred**)
- **Find:** `POST https://tx.fhir.org/r4/ValueSet/$expand`
  ```json
  {"resourceType":"Parameters","parameter":[
    {"name":"url","valueUri":"http://snomed.info/sct?fhir_vs"},
    {"name":"filter","valueString":"<text>"},
    {"name":"count","valueInteger":40},
    {"name":"activeOnly","valueBoolean":true}]}
  ```
  Response: `expansion.contains[] = {system, code, display}`. **Pad-filter client-side** (§4.4):
  keep rows sharing ≥1 query token; rank by token overlap desc, then display length asc.
- **Verify:** `GET https://tx.fhir.org/r4/CodeSystem/$lookup?system=http://snomed.info/sct&code=<code>&property=inactive`
  Response: a `Parameters` resource; `display` = `parameter[name=="display"].valueString`;
  `inactive` = the `property` part whose `code`==`inactive`.
- Headers: `Accept: application/fhir+json` (and `Content-Type: application/fhir+json` on POST).

### RxNorm — RxNav (NLM)
- **Find:** `GET https://rxnav.nlm.nih.gov/REST/rxcui.json?name=<name>&search=2` →
  `idGroup.rxnormId[]`. Fallback for branded/typo: `…/approximateTerm.json?term=<t>&maxEntries=N`
  → `approximateGroup.candidate[].rxcui`.
- **Display/verify:** `GET …/REST/rxcui/<rxcui>/property.json?propName=RxNorm%20Name` →
  `propConceptGroup.propConcept[0].propValue`. No name ⇒ not-found.

### LOINC & ICD-10-CM — NLM Clinical Tables
- **LOINC find:** `GET https://clinicaltables.nlm.nih.gov/api/loinc_items/v3/search?terms=<q>&maxList=10`
  → 4-element array `[total,[codes],null,[[display],…]]`.
- **ICD-10-CM find:** `GET https://clinicaltables.nlm.nih.gov/api/icd10cm/v3/search?sf=code,name&terms=<q>&maxList=10`
  → `[total,[codes],null,[[code,name],…]]`.
- **Verify:** search by the code as `terms=` and match the returned code exactly.

### CVX (vaccines) — offline file (no JSON API)
- Download `https://www2a.cdc.gov/vaccines/iis/iisstandards/downloads/cvx.txt` into the helper's
  assets. Pipe-delimited, no header, 7 columns: `code | short | full | notes | status | non-vaccine | updated`.
- Match by **token subset** (query tokens ⊆ description tokens), prefer `Active`, prefer matches
  in the short description, tie-break on shorter short-description. (XML alt:
  `https://www2a.cdc.gov/vaccines/iis/iisstandards/XML2.asp?rpt=cvx`.)

---

## 11. References

- FHIR R4 (4.0.1): https://hl7.org/fhir/R4/
- Key resources: [Appointment](https://hl7.org/fhir/R4/appointment.html) ·
  [Schedule](https://hl7.org/fhir/R4/schedule.html) · [Slot](https://hl7.org/fhir/R4/slot.html) ·
  [Encounter](https://hl7.org/fhir/R4/encounter.html) ·
  [ServiceRequest](https://hl7.org/fhir/R4/servicerequest.html) ·
  [Procedure](https://hl7.org/fhir/R4/procedure.html) ·
  [PlanDefinition](https://hl7.org/fhir/R4/plandefinition.html) ·
  [Practitioner](https://hl7.org/fhir/R4/practitioner.html) ·
  [PractitionerRole](https://hl7.org/fhir/R4/practitionerrole.html) ·
  [Location](https://hl7.org/fhir/R4/location.html) ·
  [HealthcareService](https://hl7.org/fhir/R4/healthcareservice.html) ·
  [Device](https://hl7.org/fhir/R4/device.html) ·
  [DeviceDefinition](https://hl7.org/fhir/R4/devicedefinition.html) ·
  [Communication](https://hl7.org/fhir/R4/communication.html) ·
  [Task](https://hl7.org/fhir/R4/task.html) · [Flag](https://hl7.org/fhir/R4/flag.html)
- Transactions & bundles: https://hl7.org/fhir/R4/http.html#transaction
- Terminology operations: [$expand](https://hl7.org/fhir/R4/valueset-operation-expand.html) ·
  [$lookup](https://hl7.org/fhir/R4/codesystem-operation-lookup.html) ·
  [$validate-code](https://hl7.org/fhir/R4/valueset-operation-validate-code.html)
- HL7 public terminology server: https://tx.fhir.org/
- HAPI FHIR validation: https://hapifhir.io/hapi-fhir/docs/validation/introduction.html
- NLM RxNav: https://rxnav.nlm.nih.gov/ · NLM Clinical Tables: https://clinicaltables.nlm.nih.gov/ ·
  CDC CVX: https://www2a.cdc.gov/vaccines/iis/iisstandards/vaccines.asp?rpt=cvx
- UCUM: https://ucum.org/

---

## 11. WardSim FHIR extensions

WardSim defines custom extensions and CodeSystems under the `http://wardsim.dev/fhir/` namespace
to model OR-specific operational state that has no standard FHIR representation. All extensions
use base R4 extension mechanics (`extension` array with `url` + `value[x]`).

### 11.1 Custom CodeSystems

**`http://wardsim.dev/fhir/CodeSystem/or-room-status`**

Codes for OR room operational status, set on `Location.operationalStatus`:

| Code | Display | Description |
|------|---------|-------------|
| `available` | Available | Room is clean, equipped, and ready for the next case |
| `in-use` | In Use | A surgical case is currently underway |
| `turnover` | Turnover | Room is being cleaned/prepared between cases |
| `blocked` | Blocked | Room is out of service (maintenance, equipment issue) |

**`http://wardsim.dev/fhir/CodeSystem/shift-type`**

Codes for staff shift classification, used on Slot extension:

| Code | Display | Description |
|------|---------|-------------|
| `primary` | Primary | Regular scheduled shift |
| `on-call` | On Call | Available if needed, not actively staffed |
| `overtime` | Overtime | Extended shift beyond normal schedule |

**`http://wardsim.dev/fhir/CodeSystem/surgical-phase`**

Codes for granular surgical case phases, used on Encounter extension:

| Code | Display | Description |
|------|---------|-------------|
| `pre-op` | Pre-Op | Patient preparation before entering OR |
| `in-or` | In OR | Patient in OR, setup underway |
| `surgery` | Surgery | Active surgical procedure |
| `recovery` | Recovery | Immediate post-operative recovery in OR |
| `pacu-discharge` | PACU Discharge | Patient transferred to post-anesthesia care |

### 11.2 Extensions

**`http://wardsim.dev/fhir/StructureDefinition/or-status-since`**

- **Context:** `Location`
- **Type:** `valueInstant`
- **Purpose:** Timestamp of the last `operationalStatus` transition. Used by the OR Board to
  show how long a room has been in its current state.
- **Example:**
  ```json
  {
    "url": "http://wardsim.dev/fhir/StructureDefinition/or-status-since",
    "valueInstant": "2026-06-15T07:30:00Z"
  }
  ```

**`http://wardsim.dev/fhir/StructureDefinition/shift-type`**

- **Context:** `Slot`
- **Type:** `valueCoding`
- **Purpose:** Classifies the type of shift (primary, on-call, overtime) for a practitioner's
  scheduled time block.
- **Example:**
  ```json
  {
    "url": "http://wardsim.dev/fhir/StructureDefinition/shift-type",
    "valueCoding": {
      "system": "http://wardsim.dev/fhir/CodeSystem/shift-type",
      "code": "primary",
      "display": "Primary"
    }
  }
  ```

**`http://wardsim.dev/fhir/StructureDefinition/surgical-phase`**

- **Context:** `Encounter`
- **Type:** `valueCoding`
- **Purpose:** Tracks granular surgical case phase beyond `Encounter.status`. The standard
  `Encounter.status` provides coarse lifecycle (`planned` → `arrived` → `in-progress` →
  `finished`); this extension adds OR-specific phases.
- **Example:**
  ```json
  {
    "url": "http://wardsim.dev/fhir/StructureDefinition/surgical-phase",
    "valueCoding": {
      "system": "http://wardsim.dev/fhir/CodeSystem/surgical-phase",
      "code": "surgery",
      "display": "Surgery"
    }
  }
  ```

### 11.3 Usage in seed bundles

**Location** — Set `operationalStatus` and `or-status-since` extension:
```python
"operationalStatus": {
    "system": "http://wardsim.dev/fhir/CodeSystem/or-room-status",
    "code": "available",
    "display": "Available",
},
"extension": [{
    "url": "http://wardsim.dev/fhir/StructureDefinition/or-status-since",
    "valueInstant": "2026-06-15T06:00:00Z",
}]
```

**Slot** — Add `shift-type` extension:
```python
"extension": [{
    "url": "http://wardsim.dev/fhir/StructureDefinition/shift-type",
    "valueCoding": {
        "system": "http://wardsim.dev/fhir/CodeSystem/shift-type",
        "code": "primary",
        "display": "Primary",
    },
}]
```

**Encounter** — Add `surgical-phase` extension alongside standard `status`:
```python
"status": "planned",
"extension": [{
    "url": "http://wardsim.dev/fhir/StructureDefinition/surgical-phase",
    "valueCoding": {
        "system": "http://wardsim.dev/fhir/CodeSystem/surgical-phase",
        "code": "pre-op",
        "display": "Pre-Op",
    },
}]
```

### 11.4 Effects on extensions

The sim engine transitions these values during simulation:

- **Location.operationalStatus:** `available → in-use → turnover → available` as cases
  progress. The `or-status-since` extension is updated on each transition.
- **Encounter.status + surgical-phase:** `planned/pre-op → arrived/in-or → in-progress/surgery
  → in-progress/recovery → finished/pacu-discharge` as the case progresses through phases.
- **Slot.status:** `free → busy → busy-unavailable` as staff are assigned and shifts end.
