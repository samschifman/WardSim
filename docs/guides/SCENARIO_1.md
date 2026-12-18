# Scenario 1: catching the patient who is getting worse

What an agent system may read, do and know when it attaches to WardSim's clinical set-ups (part
5). **The clinical model is not clinically reviewed** (decision 413): it is built from published
sources and our assumptions, every one listed in `docs/ASSUMPTIONS.md` (268–280) and labelled in
the register, the content and every judgement. The largest — how much a late response costs — is
decision 419.

| Set-up | Run manifest | What it is for |
|---|---|---|
| Calibrated | `hospital-two-weeks-clinical` | The hospital as the sources describe it: about 45 unplanned moves to intensive care and 30 response-team calls per 1,000 ward admissions |
| **Demonstration** | `hospital-week-clinical-demonstration` | Busier and sicker, so a week shows a difference. A judge compares two arms of it and **refuses** to judge it against a standard: nothing from it is a claim about a real hospital |

## What happens to a patient

Each admitted patient has long-term conditions, drawn together as they occur in inpatients of
their age and reason for admission, and a hidden state. A few have an episode of worsening: from
what they came with, from a long-term condition meeting what is done to them (low blood glucose
in a patient on insulin fasting for an operation), or from the care itself (an infection
acquired on the ward, likelier when care lapses). Most episodes show in vital signs hours before
the patient needs intensive care; about a third give no warning at all. Many more patients have
a raise that settles by itself. Nothing an agent does changes who has an episode, or when it
begins: only what happens next.

## What may be read

All standard FHIR R4, codes verified on a terminology server (`docs/research/findings/L/L6-record.md`).

| To know | Read |
|---|---|
| The patient's long-term conditions | `Condition?subject=Patient/{id}&category=problem-list-item` — SNOMED CT codes |
| Each set of observations | `Observation?subject=Patient/{id}&category=vital-signs`: a panel (LOINC 85353-1) with respiratory rate, heart rate, blood pressure, temperature, oxygen saturation (with oxygen flow when on oxygen); level of awareness (`exam`, SNOMED 1104441000000107, ACVPU); bedside glucose for patients with diabetes (`laboratory`, LOINC 41653-7) |
| The score | `Observation?subject=Patient/{id}&code=115635-5`: NEWS2 (`method` SNOMED 1104061000000103), `derivedFrom` the readings |
| Whether the ward's team was asked | `Task?subject=Patient/{id}` with text "Urgent review by the medical team" |
| Whether the response team was called | `Task?subject=Patient/{id}&code=713400007` ("Referral to medical rapid response team"), `reasonReference` the score that prompted it |
| Whether anyone came | `Encounter?subject=Patient/{id}`: the team's attendance, or a "Medical review" |
| A nurse's concern | `DocumentReference?subject=Patient/{id}&type=34746-8`: a short note in words |

What is never in the record: the hidden state, the episode, whether it is serious, and anything
the hospital did not measure.

## The hospital's own rule

Published so an agent can tell what the ward will do by itself. NEWS2 is reproduced unchanged
from the Royal College of Physicians (2017), with its acknowledgement; the RCP states there is
no copyright restriction on NEWS2 provided it is acknowledged and not changed.

<!-- example: calling-rule -->
```yaml
score: news2
observations:            # the next set is due this long after the last
  - {at_least: 0, every: 12h}
  - {at_least: 1, every: 4h}
  - {at_least: 5, part_at_least: 3, every: 1h}
  - {at_least: 7, every: 30min}
review:                  # the patient's own team is asked for an urgent review
  at_least: 5
  part_at_least: 3
calls:                   # the response team is called
  at_least: 7
```

Staff do not always follow it: observations are missed (more at night), reviews and calls come
late or not at all, and a nurse may be worried short of the rule. How often is sourced
(`docs/research/findings/L/L3-readings.md`, `L4-response-teams.md`) and set in the behaviour
package `clinical`.

**A worked example.** A patient without lung disease, on air, alert:

<!-- example: worked-example -->
```yaml
readings: {respiratory-rate: 23, oxygen-saturation: 95, oxygen: air, systolic: 108,
           pulse: 104, consciousness: A, temperature: 38.4}
background: []
news2: 6                 # 2 + 1 + 0 + 1 + 1 + 0 + 1
next-observation: 1h
asks-for: review         # 5 or more, short of 7
```

## What an agent may do

**Ask a ward nurse to look at a patient now.** A `Task` for the service `assessment`, `for` the
patient. It goes to the ward the patient lies on, never another. The nurse takes it on as other
work, may put it off or refuse it under the behaviour package's rules, and when they do it, it
is a set of observations like any other, written to the record. It costs their time, and other
patients' work waits for it.

<!-- example: assess-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "assessment"}]},
  "for": {"reference": "Patient/{{patient}}"}
}
```

**Call the response team.** A `Task` for the service `rapid-response`, `for` the patient. The
hospital has one team; while it attends one patient a second call waits. Its attendance acts on
the patient's state: early in an episode it may turn it back on the ward; later it holds it while
intensive care is arranged; before an episode begins it does nothing.

<!-- example: call-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "rapid-response"}]},
  "for": {"reference": "Patient/{{patient}}"}
}
```

## What is measured

The judge (`docs/guides/JUDGE.md`) reports, for scenario 1: for each serious episode, time from
its first sign to the first response at or after it; unplanned moves to intensive care, counted
when the patient is admitted there (and, apart, every need for one, met or not); harm (an
assumption, labelled: logged beside each unplanned move and for severe low glucose); calls made
for patients with nothing serious; the response team's load and nurse time taken by requests,
within the measured period. Episodes already under way when the measured period opens count.
Rates are per 1,000 patients on a ward in the measured period (admitted in it, or still in care
from before it), and count those patients only. A response is the team or the ward's doctors at
the bedside, whatever came of it.
Each count lists its cases (patient, time), so a result can be told as a story.
