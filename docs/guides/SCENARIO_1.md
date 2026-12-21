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

**The patients on the wards.** `GET /fhir/Encounter?status=in-progress&class=IMP` returns every
stay in progress on a ward or in intensive care, and nothing else: the emergency department's
encounters are `EMER`, an operation's `AMB`, and the team's attendance and a medical review are
`IMP` but `finished`. Each stay's `subject` is the patient; its `location` is the bed, whose
`Location.partOf` is the unit (`medical-ward-1` to `-4`, `surgical-ward-1`; intensive care is
`icu-1`), and `serviceProvider.display` names the unit too. A ward stay and an intensive-care
stay differ only in their unit. **A patient moved from a ward to intensive care keeps their ward
stay `in-progress` in the record beside the new one** (seen on a run, 21 December 2026): take each
patient's newest stay in progress, by `period.start`, as where they lie. Page through with `next` (the agent guide, *Pages*): a search
answers 20 a page unless `_count` says otherwise.

| To know | Read |
|---|---|
| The patient's long-term conditions | `Condition?subject=Patient/{id}&category=problem-list-item` — SNOMED CT codes |
| Each set of observations | `Observation?subject=Patient/{id}&category=vital-signs`: a panel (LOINC 85353-1) with respiratory rate, heart rate, blood pressure, temperature, oxygen saturation (with oxygen flow when on oxygen); level of awareness (`exam`, SNOMED 1104441000000107, ACVPU); bedside glucose for patients with diabetes (`laboratory`, LOINC 41653-7) |
| The score | `Observation?subject=Patient/{id}&code=115635-5`: NEWS2 (`method` SNOMED 1104061000000103), `derivedFrom` the readings. A set measured because you asked is named in your `Task`'s `output`, the panel and the score, once it is in the record (0.10.1) |
| Whether the ward's team was asked | `Task?subject=Patient/{id}` with text "Urgent review by the medical team" |
| Whether the response team was called | `Task?subject=Patient/{id}&code=713400007` ("Referral to medical rapid response team"), `reasonReference` the score that prompted it |
| Whether anyone came | `Encounter?subject=Patient/{id}`: the team's attendance, or a "Medical review" |
| A nurse's concern | `DocumentReference?subject=Patient/{id}&type=34746-8`: a short note in words |

What is never in the record: the hidden state, the episode, whether it is serious, and anything
the hospital did not measure.

**One ward's events.** Since 0.10.1 a patient's observations, tasks and notes are published under
the unit the record says the patient lies in (`docs/fhir-ig/input/pagecontent/event-stream.md`):
`wardsim.event.record.Observation.created.medical-ward-1` is every new observation — panels,
readings and scores — for patients on medical ward 1, and
`wardsim.event.record.*.*.medical-ward-1` everything about that ward. Before, these were all
under `_`.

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
work, and may put it off; under the behaviour package `clinical` a nurse declines it one time in
ten for a patient lying outside the ward's own service (an outlier), and another nurse of the ward
may then do it. When it is done it is a set of observations like any other, written to the
record; your Task names the panel and the score in `output` and becomes `completed`. It costs their time, and
other patients' work waits for it.

What becomes of the Task (0.10.1):

| When | Task `status` | `statusReason.text` |
|---|---|---|
| Taken up by the ward | `in-progress` | |
| The set is written | `completed` | |
| No ward answers it for this patient where they lie (not on a ward, or the code names no service the hospital offers) | `rejected`, at once | `No unit answers 'assessment' for a patient where this one lies.` |
| Nobody had begun it when the patient left the ward for another unit | `cancelled` | `The patient left the unit before it was done.` |
| Nobody had begun it, or any other work you asked for them, when the patient left the hospital | `cancelled` | `The patient left the hospital before it was done.` |

A look declined by every nurse who could do it is not ended: it waits, `in-progress`, until one
does or the patient leaves.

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
hospital has one team of **two response nurses on each shift**, day and night
(`community-200-conditions`, `staff-rapid-response-1-response-nurse-day` and `-night`); an
attendance takes one of them, so two patients can be attended at once and a third call waits for a
nurse to be free. Its attendance acts on the patient's state: early in an episode it may turn it
back on the ward; later it holds it while intensive care is arranged; before an episode begins it
does nothing. The Task follows the table above: `in-progress`, then `completed` when the team has
attended. A call is not tied to where the patient lies: if they move between units before the team
comes, the team still comes; only their leaving the hospital ends it.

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

**Judged by the trial runner (0.10.1).** A trial specification that says `scenarios:
[scenario-1]` has each comparison judged on these measures too, with
`wardsim-judge scenario --name scenario-1`: each measure's unit and which way is the worse, both
arms by seed, the paired differences with an interval, and the cases that differ between the arms
(`wardsim.scenario-judgement/1`; `JUDGE.md`, *Scenarios*; `TRIALS.md`).

**The demonstration's wards fill through the week.** `hospital-week-clinical-demonstration`
starts its measured week after a three-day warm-up, and its population is busier than the
hospital was calibrated to, so its wards are still filling while it is measured: on seeds 1, 2 and 3, 38, 42 and 51 patients
lie on the five wards when the measured week opens, and 75, 100 and 103 when it ends, most of the
rise in its first four days (counted from the runs' logs, 21 December 2026).
A count that grows with the census (calls, looks, the team's time) grows through the week with it;
compare rates per 1,000 ward admissions, as the judge reports them, and read a day's figure against
how many patients were on the wards that day.
