# Scenario 1: catching the patient who is getting worse

What an agent system may read, do and know when it attaches to WardSim's clinical set-ups (part
5). **The clinical model is not clinically reviewed** (decision 413): it is built from published
sources and our assumptions, every one listed in `docs/ASSUMPTIONS.md` (268–280) and labelled in
the register, the content and every judgement. The largest — how much a late response costs — is
decision 419.

| Set-up | Run manifest | What it is for |
|---|---|---|
| **Calibrated, settled** (0.11.0) | `hospital-week-clinical-settled` | The hospital as the sources describe it, for a week that is level. For any figure meant to be like a real hospital's |
| **Demonstration, settled** (0.11.0) | `hospital-week-clinical-demonstration-settled` | Twice the serious episodes, the calibrated arrivals, a level week. **For new trials** |
| **With part 6's wards** (0.12.0) | `hospital-week-wards`; its demonstration `hospital-week-wards-demonstration` | The same patients on wards made richer: concern that cannot be polled, limits on treatment in the record, a team that leaves its own patients, and stays that end when the patient is fit. **What differs is below**, *The set-ups with part 6's wards*. They hold scenario 2 too |
| Calibrated, as in 0.10 | `hospital-two-weeks-clinical` | From an empty hospital |
| Demonstration, as in 0.10 | `hospital-week-clinical-demonstration` | A quarter busier as well as sicker, after three days' warm-up |

A judge compares two arms of a demonstration and **refuses** to judge it against a standard: nothing
from it is a claim about a real hospital.

**The four older set-ups give other runs from 0.12.0 than before** (decision 491). In every one of them some
patients who were ready to leave were never sent home, and filled about 13 of the settled week's 172 ward beds. **Do not
compare a run made on 0.12.0 with one made before it**: make the baseline again. To repeat an earlier run, use the
release it was made on (`v0.11.1` or before).

## How full the hospital is, and how scarce its people

**Use a settled set-up.** Patients at each midnight of the measured week, mean of the seeds, nothing
attached (0.12.0's content; the settled rows are five seeds, the others three. The same table before decision 491:
`docs/findings/part6/check2-does-it-settle.md`):

| Patients on the wards (172 beds) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| **Calibrated, settled** | 89 | 94 | 96 | 100 | 95 | 96 | 92 | 90 |
| **Demonstration, settled** | 88 | 92 | 94 | 98 | 96 | 96 | 94 | 90 |
| Calibrated, 3 days | 36 | 49 | 62 | 70 | 75 | 78 | 83 | 87 |
| Demonstration, 3 days (0.10) | 45 | 59 | 75 | 84 | 96 | 98 | 101 | 97 |

| In the emergency department (24 bays) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| **Calibrated, settled** | 15 | 30 | 35 | 30 | 34 | 22 | 21 | 12 |
| **Demonstration, settled** | 18 | 36 | 37 | 33 | 37 | 25 | 21 | 14 |
| Calibrated, 3 days | 10 | 32 | 37 | 27 | 24 | 20 | 11 | 21 |
| Demonstration, 3 days (0.10) | 26 | 61 | 69 | 46 | 48 | 59 | 36 | 44 |

With three days' warm-up the wards more than double during the week. The demonstration of 0.10 does not
settle however long it warms up: its intensive care is full, patients waiting for it hold the emergency
department's bays, and the queue there grows for as long as the run lasts. **Do not lengthen its warm-up; use the settled one.**
A single seed can still end the week with half as many patients again as it began with, so judge over several.

Its people (0.12.0's content; before decision 491: `docs/findings/part6/check3-how-scarce.md`):

| | Calibrated, 3 days | **Calibrated, settled** | Demonstration, 3 days (0.10) | **Demonstration, settled** |
|---|---|---|---|---|
| Seeds | 3 | 5 | 3 | 5 |
| Patients per ward nurse on duty: mean (least and most by day) | 1.9 (1.0–2.7) | 2.6 (1.8–3.3) | 2.3 (1.4–3.1) | 2.6 (1.7–3.2) |
| Nurse-hours with five patients or more | 0% | 1% | 1% | 1% |
| Ward nurse's work, ready to begun: median, nine in ten | 1.0, 3.7 min | 1.1, 4.0 min | 1.1, 3.9 min | 1.1, 4.0 min |
| Patients admitted to a ward, a week | 154 | 151 | 180 | 150 |
| Response-team calls, a week | 5.7 | 8.2 | 17.7 | 9.0 |
| Calls per 1,000 patients admitted in the week | 37 | 54 | 98 | 60 |
| Calls begun within 30 min of another | 0 of 17 | 1 of 41 | 4 of 53 | 3 of 45 |
| Team with patients, of 168 h | 3.3 h | 4.7 h | 10.2 h | 5.2 h |
| An attendance, median | 35 min | 34 min | 35 min | 35 min |
| Calls that found both responders busy | 0 of 17 | 0 of 41 | 0 of 53 | 0 of 45 |
| Waits over 4 h for a ward bed | 30% | 29% | 37% | 25% |
| Intensive care: patients in its 12 beds, mean | 7.1 | 7.8 | 9.9 | 10.3 |
| Waits over 4 h for an intensive-care bed | 17 of 46 | 24 of 64 | 44 of 60 | 38 of 64 |

**The settled demonstration shows less in a week than the 0.10 one**: about half the calls. Plan more
seeds, or a longer run.

**Neither the response team nor a ward's nurse is scarce here**: no call here found both
responders busy, and a ward nurse begins work a minute after it is ready. That agrees with what is
published, where a call seldom overlaps another (6.3%). A system that rations calls saves nothing
anyone is waiting for; what a needless call costs is the time of those who come. What is scarce is **a bed in
intensive care**: patients who need one wait hours for it, in the demonstrations often a day or more. **That is
said of the four set-ups in the table above**, with the older wards. With part 6's wards (`hospital-week-wards`) it depends on the week:
over five seeds an emergency patient waited half an hour at most by the median in four, and 32 hours in the fifth, when the unit was full;
in its demonstration, 17 to 45 hours in three of five. With the placement office (`hospital-week-beds`), see `SCENARIO_5.md`.

The calibrated set-up calls the team more often than the register's 30 per 1,000 admissions (range 15
to 60), which this guide used to give as its own figure. `team-calls` in a judgement is lower, about 34,
because it divides by everyone on a ward in the week, those already there included.

## What happens to a patient

Each admitted patient has long-term conditions, drawn together as they occur in inpatients of
their age and reason for admission, and a hidden state. A few have an episode of worsening: from
what they came with, from a long-term condition meeting what is done to them (low blood glucose
in a patient on insulin fasting for an operation), or from the care itself (an infection
acquired on the ward, likelier when care lapses). Most episodes show in vital signs hours before
the patient needs intensive care; about a third give no warning at all. Many more patients have
a raise that settles by itself. Nothing an agent does changes who arrives with an episode ahead of
them, or when it begins: only what happens next. An episode that comes from the care itself can move
(*What is the same for a patient in every arm*, below).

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
| Whether anyone came | `Encounter?subject=Patient/{id}`: the team's attendance, or a "Medical review" (`type.text`). In the set-ups with a placement office the attendance has a `type` too, "Response team attendance" (0.13.1). In the others it has none; tell it from an intensive-care stay by its `id`, `response-…`, and by being `finished` from the start |
| A nurse's concern | `DocumentReference?subject=Patient/{id}&type=34746-8`: a short note in words, in `content[0].attachment.data`, plain text in base64. Nothing else in the resource says what they wrote |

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
does or the patient leaves. (With part 6's wards it ends `rejected`.)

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
does nothing. (With part 6's wards the team is intensive care's own nurses instead, six on each shift, and an
attendance takes one of them from their patients.) The Task follows the table above: `in-progress`, then `completed` when the team has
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

## The set-ups with part 6's wards (0.12.0)

Everything above holds for `hospital-week-wards` and its demonstration but for this
(`docs/DECISIONS.md` §41; what is sourced and what assumed: `docs/research/findings/M/M7-what-is-sourced.md`).

| | Here | In the set-ups before |
|---|---|---|
| **A nurse's concern** | One judgement a patient and shift, there as the shift begins or coming during it. **Asking for looks brings out no more of them**: ten looks give no more notes than one. About half are written; some bring the ward's review or the response team by themselves | Drawn afresh at every look |
| **The words of a note** | A larger authored set, by what the studies say nurses are worried about, weighted by what is wrong with the patient and their long-term conditions. Most say nothing a number would. Still phrases someone wrote, not language only a model can read | A few phrases |
| **A limit on treatment** | `ServiceRequest?subject=Patient/{id}&category=PMO` (US Core's portable medical orders), text "DNR", for some patients, more of the old. They are sent to intensive care about four times in ten as often as others like them; the rest are cared for on the ward. **Such a patient's score may be high and stay high, with nothing more to be done by calling.** It limits what is done, not who looks: the order says nothing of watching a patient less, telling their doctor less or asking for a review less, and their ward still treats them | Not in the record |
| **An oxygen target** | `Goal` "Keep SpO2 88-92%" and the order it addresses, for patients who retain carbon dioxide: the ones scored on the second oxygen scale | Computed, not said |
| **The response team** | Two of **intensive care's own nurses**; their patients there wait while they are gone. They come from `icu-1` | A unit of its own with no other work |
| **Waiting for intensive care** | On the ward, bed kept, until one is free there; then back to the ward. Not sent home meanwhile | Left the ward at once, and could be discharged while waiting |
| **The hospital's own Tasks** | The call and the request for review are `completed` when answered | Stayed `requested` |
| **A look every nurse on duty declines** | `rejected` | Waited |
| **A stay** | Ends when the patient is fit, a doctor has said so, and what is in the way is done (`SCENARIO_2.md`). A patient getting worse is not fit | Ended after a drawn length |

**The hospital's own week on both**, five seeds, fourteen days' warm-up, nothing attached. Rates are per 1,000
patients on a ward in the week; in brackets, the lowest and highest seed.

| Measure | New wards | The clinical set-up before | New demonstration |
|---|---|---|---|
| `ward-admissions` | 254 (235–281) | 244 (223–266) | 253 (233–275) |
| `serious-episodes` | 29.6 (17–36) | 27.1 (17–31) | 48.5 (36–60) |
| `sign-to-response`, hours, median | 2.7 (1.4–4.8) | 3.1 (1.9–5.6) | 3.3 (1.1–5.5) |
| `unplanned-critical-care` | 19.4 (4–27) | 18.2 (8–27) | 31.1 (22–39) |
| `harm-assumed` (assumed) | 23.6 (13–34) | 20.0 (13–31) | 37.5 (29–52) |
| `team-calls` | 29.0 (17–42) | 33.5 (20–50) | 40.2 (13–102) |
| `team-calls-needless`, share | 0.37 (0.25–0.50) | 0.39 (0.17–0.80) | 0.27 (0–0.60) |
| `team-busy`, hours | 5.6 (3.7–9.6) | 4.7 (3.0–6.8) | 10.3 (1.6–29) |
| Notes of concern in the week | 87 (67–102) | 7 (4–12) | 85 (59–105) |

But for the notes of concern, the seeds' ranges overlap on every row: five weeks do not show the two hospitals to differ. In the new
wards 37 calls came for 755 patients admitted to a ward, 49 per 1,000, within the sourced range (30, 15 to 60).

**The ward's own doctors can be asked to come** (`ward-review`; accepted since 0.12.0 and not said here until part 6's stage D). The patient's team doctor comes for about
20 minutes and does what the response team would, so it is what to ask for a patient whose limit on treatment makes a call to the team the wrong thing. It is a `Task` like the
one above, with that code. It waits on one doctor's list, at night a long one, and it counts as an attendance: the hospital's nurses do not then ask for their own at the same
score. In these set-ups its `Task` says only `completed`; with stage D's ward tests it can be marked urgent, may be answered without a visit, and names the note written
([`SCENARIO_4.md`](./SCENARIO_4.md)).

## What is the same for a patient in every arm, and what is not

Every arm of a seed has the same patients with the same luck: each draw is made for a named thing,
never in turn, so one arm's extra work cannot use up another patient's. What an agent does still moves
the hospital's staff, and whatever depends on when they act moves with them.

| The same in every arm | Not the same once an arm acts |
|---|---|
| Who arrives, when, and the patient's id | Case, request and step ids: **match arms on the patient's id** |
| Reason for admission, acuity, drawn lengths, long-term conditions, resting readings | When observations are made, and so the noise in each reading and which are missed |
| **Episodes brought on arrival** (infection worsening, breathing or circulation failing, sudden collapse, a raise that settles): whether, the moment, size and pace | **Episodes that come from exposure** (an infection acquired in hospital or after missed care, low glucose): the moment moves with delay and workload |
| How the patient responds to an attendance at a given point of an episode | **Notes of concern**: each look draws afresh, so another moment is another draw. (With part 6's wards a shift's judgement is one draw, the same in every arm for the same state) |
| Whether a call is made at a given score on a given unit | Which nurse does what, interruptions, breaks, queues |

How much, from ten pairs of week-long runs of the demonstration (five seeds, a simple rule and a
system of agents, each against the same baseline; `docs/findings/part6/check1-course-across-arms.md`):

- **Brought on arrival: 539 of 539 episodes seen in both arms began at the same moment**, with the same
  size and pace. The 9 seen in one arm only were of patients who had left the hospital by then in the
  other: an episode after discharge is never seen.
- **From exposure: 8 of 28 moved**, by seconds to 8 hours; all were infections.
- **Notes: 45 of the baseline's 136 were on the same patient at the same moment in the other arm.** Of
  the patients with a note in the baseline, four to five in ten had none in the other arm.

What follows for a comparison:

- A case that differs between the arms by an episode brought on arrival differs because of what was
  done. One that differs by an acquired infection or a note may differ by luck: count those over
  seeds, never patient by patient.
- **Patients nobody acted on differ a little too**, because staff they share were busy elsewhere. That
  is noise between the arms, not an effect on them.
- An agent must not be told, or learn from another arm, when an episode begins. The one exception is a
  declared test instrument, in an arm the trial tells its baseline (`tell: [baseline]`; `TRIALS.md`, *An
  arm told its baseline*): its figures are marked, and shown only as a reference.

Two tests hold this: arrivals and drawn courses
(`services/sim-engine/tests/test_same_patients_whatever_an_agent_does.py`), and arrival episodes on
this content with every ward patient looked at every hour
(`content/tests/test_same_course_in_every_arm.py`).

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
hospital was calibrated to, so its wards are still filling while it is measured: on seeds 1, 2 and 3, 39, 44 and 52 patients
lie on the five wards when the measured week opens, and 80, 105 and 105 when it ends, most of the
rise in its first five days (0.12.0's content).
A count that grows with the census (calls, looks, the team's time) grows through the week with it;
compare rates per 1,000 ward admissions, as the judge reports them, and read a day's figure against
how many patients were on the wards that day.

## What a trial of one day shows

**That your system runs, what it asks of the staff, and what that costs. Not that a patient is safer.** In one settled day none to two patients on the
wards have a serious episode. Over two seeds the judge shows a difference only when both agree to within about 15%.

| | A day holds | Two seeds would need to differ by |
|---|---|---|
| `serious-episodes`, per 1,000 admissions | 6.8: none to two patients | – |
| `sign-to-response`, hours | 3.7 | 8.4: more than there is |
| `unplanned-critical-care`, `harm-assumed`, per 1,000 | 2.9; 6.8 | 58: many times what there is |
| `team-calls`, `nurse-time-for-requests` | few; none | shown only if both seeds ask for much the same |

Asking a nurse to look at every patient every hour, for one day over five seeds, was shown to cost 317 hours of nursing and to raise the calls; nothing was
shown for any patient. For what a system does for patients, run a week and at least five seeds.

The figures, and how they were made: [`scenario-5-levers.md`](../findings/part6/scenario-5-levers.md) §4, from the demonstration of scenario 5's set-up.
Beside scenario 4's set-ups, which include these: [`scenario-4-levers.md`](../findings/part6/scenario-4-levers.md) §4.
