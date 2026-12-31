# Coding and terminology

## The rule: no code is used until it has been verified

Never write a clinical code from memory. Look it up, and verify it on a FHIR terminology server,
before it goes into content. The default server is `https://tx.fhir.org/r4`; the public SNOMED
browsers are not reachable from everywhere and are not relied on.

```bash
uv run wardsim content verify-codes
```

That command reads every record template in every content package, finds each coding, and looks
each one up. Codes in WardSim's own code systems are listed and not looked up. A test pins the set
of standard codes in use, so adding one means verifying it and saying so.

## Which code system for what

| For | Use |
|---|---|
| Problems, procedures, findings, body sites, clinical specialties | SNOMED CT — `http://snomed.info/sct` |
| Laboratory tests and observations, vital signs | LOINC — `http://loinc.org` |
| Medications | RxNorm — `http://www.nlm.nih.gov/research/umls/rxnorm` |
| Diagnoses for billing or classification | ICD-10-CM — `http://hl7.org/fhir/sid/icd-10-cm` |
| Vaccines | CVX — `http://hl7.org/fhir/sid/cvx` |
| Units of measure | UCUM — `http://unitsofmeasure.org` |
| Encounter class, physical type of a location, bed status | The HL7 terminology code systems (`http://terminology.hl7.org/CodeSystem/…`) |
| Anything the content defines — roles, services, kinds of place, states | WardSim's own code systems; see [Variations](variations.md) |

## Standard codes in use today

| System | Code | Display | Where |
|---|---|---|---|
| `http://terminology.hl7.org/CodeSystem/v3-ActCode` | `EMER` | emergency | `Encounter.class` of an emergency visit |
| `http://snomed.info/sct` | `32485007` | Hospital admission | `ServiceRequest.code` of an order to admit |
| `http://terminology.hl7.org/CodeSystem/location-physical-type` | `si`, `area` | Site, Area | `Location.physicalType` of the site and of a unit |
| `http://terminology.hl7.org/CodeSystem/v2-0116` | `O`, `U`, `C` | Occupied, Unoccupied, Closed | `Location.operationalStatus` of a place; `C` is a free place nobody has room for (not staffed, H31) — verified on tx.fhir.org 10 December 2026 |
| `http://terminology.hl7.org/CodeSystem/v2-0116` | `H` | Housekeeping | The same, in a hospital that names its states of getting ready (part 6, stage C): a bed waiting for cleaning or being cleaned — verified on tx.fhir.org 30 December 2026 |
| `http://loinc.org` | `94664-0` | Anticipated discharge date | `Observation.code` of the day a patient is expected to leave (part 6, stage C) — verified on tx.fhir.org 30 December 2026 |
| `http://loinc.org` | `718-7`, `6690-2`, `2823-3`, `2951-2`, `2160-0`, `2524-7` | Hemoglobin, leukocytes, potassium, sodium, creatinine, lactate | `Observation.code` of a ward's blood test (part 6, stage D) — verified on tx.fhir.org 30 December 2026 |
| `http://loinc.org` | `58410-2`, `24321-2` | CBC panel; basic metabolic 2000 panel | `DiagnosticReport.code` (part 6, stage D) — the same |
| `http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation` | `N`, `L`, `H`, `LL`, `HH` | Normal, Low, High, Critical low, Critical high | `Observation.interpretation` (part 6, stage D) — the same |
| `http://snomed.info/sct` | `363109007` | Evaluation of test results | `Task.code` of a result waiting to be seen (part 6, stage D) — the same |
| `http://loinc.org` | `11506-3` | Progress note | `DocumentReference.type` of a doctor's note of a review (part 6, stage D) — the same |

All verified on `tx.fhir.org` (R4).

## Conventions

- **Prefer active concepts.** A retired code verifies as inactive; do not use it.
- **Several codings for one concept are welcome** where systems overlap — a SNOMED CT code and an
  ICD-10-CM code on one condition.
- **`AllergyIntolerance.code` is the substance**, not "allergy to" the substance.
- **Do not invent a value to fill a required element.** Use `dataAbsentReason`.
- **UCUM for every quantity.**
- **Vital signs** use the LOINC codes of the FHIR vital-signs profile.

## Terminology servers

| System | Where to look it up |
|---|---|
| SNOMED CT | `https://tx.fhir.org/r4/CodeSystem/$lookup?system=http://snomed.info/sct&code=<code>`; search with `ValueSet/$expand?url=http://snomed.info/sct?fhir_vs&filter=<words>` |
| RxNorm | RxNav, `https://rxnav.nlm.nih.gov/REST/` |
| LOINC, ICD-10-CM | NLM Clinical Tables, `https://clinicaltables.nlm.nih.gov/` |
| CVX | The CDC's published table; there is no JSON API |

`wardsim_fhir.terminology` wraps these (`verify`, `find`).

**CVX cannot be verified today.** The helper reads the CDC table from a data file that is not in
the repository, and treats the missing file as no match, so every CVX code comes back not found.
No shipped content uses a vaccine code. Until the table is added, look a CVX code up in the CDC's
table by hand and do not use it in content (`CHANGES_NEEDED.md` §26).
