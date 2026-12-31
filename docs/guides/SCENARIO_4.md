# Scenario 4: nothing falls through the cracks

What an agent system may read, do and know about results, who acts on them, and what is passed from one doctor to the next, in
the set-ups with part 6 stage D's ward tests. **The clinical model is not clinically reviewed** (decision 413). What the
sources give and what is **assumed** is in `docs/research/findings/N/` (`N4` to `N7`), and the register and the content say it too. The model
is in `docs/findings/part6/scenario-4-model.md`.

| Set-up | Run manifest | What it is for |
|---|---|---|
| **Calibrated** | `hospital-week-results` | Stage C's hospital with blood tests on its wards, a level week after fourteen days' warm-up |
| **Demonstration** | `hospital-week-results-demonstration` | A little fuller, and with twice as many of the two troubles only a blood test shows. A judge compares two arms of it and refuses to hold it to a standard |

The same hospital holds scenarios 1, 2 and 5. **There is no switch for a scenario**; a trial chooses what it is judged on
(`scenarios: [scenario-1, scenario-2, scenario-4, scenario-5]`).

## What happens to a result

1. **Blood is taken on the wards**: as a patient arrives, in the early morning from three in four patients, after about half of doctors' reviews (with a lactate), and
   again some six hours after a treatment ordered on a result. A nurse takes it and the laboratory examines it, after its urgent work.
2. **A result is a reading of the patient at the moment the blood was taken.** It comes of the same hidden course as the vital signs. Two troubles,
   a slow bleed and failing kidneys, move a blood test hours before they move a warning score. An infection moves the white cells, and a failing circulation the lactate.
3. **Most results outside the laboratory's range mean nothing new.** About five in six ward results have at least one flag, most of them a haemoglobin that is low because the patient is old
   or ill. Long-term kidney disease raises potassium and creatinine. What makes a result expected is in the record: the conditions and the earlier results.
4. **A critical result is telephoned to the ward**, a median of 5 minutes after it is ready. The patient's nurse pages the doctor responsible *now*
   (a median of 10 minutes later, assumed), who reads it in about 3. If it is not taken on, the nurse tries again after half an hour; the third time they speak to them. About 1 in 8
   pages is read and comes to nothing.
5. **A result that is only flagged is telephoned to nobody.** It waits until a doctor looks through what is back, which they do by day; one look in eight misses it. At night
   nobody looks.
6. **The doctor's list has an order**: a critical result, or what is asked for as `stat`; then a review asked for, and what was ordered on a result; then the rest, oldest first. Nothing interrupts what
   they are doing. At night one doctor covers the four medical wards, above the 25 to 75 patients US night doctors usually cover.
7. **Nothing changes in the patient until a doctor has seen the result, ordered something, and a nurse has given it.** How likely that is to end the
   trouble falls as the trouble goes on. A doctor who sees a result that shows trouble orders something 9 times in 10; on a critical one that shows none, half the time; on one only flagged, 1 in 20 (assumed).
8. **A result stops waiting** when a later one is back, when it has been seen, or when the patient leaves the ward.
9. **At a change of doctor, each thing held in mind is passed on 4 times in 5** (assumed, between two published rates of what a sign-out leaves out): a result awaited, one to act on, a test to repeat. What is lost is found again only by someone
   who looks at the record. No one ever writes a wrong statement: the only rate found was of medicines.

## What the record shows

| What | Read |
|---|---|
| Blood asked for | `ServiceRequest`, id `tests-…`, `active` until the results are back. No `requester` where it is the ward's routine |
| **A result** | `Observation`, id `lab-…`, category `laboratory`: value, `referenceRange`, `effectiveDateTime` (when the blood was taken), `issued` (when it was back), and `interpretation`: `N`, `L`, `H`, or **`LL`, `HH` for critical**. Each is in a `DiagnosticReport`, id `report-…` |
| **Whether a doctor has seen it** | `Task`, id `ack-…`, code `363109007`, `focus` the report, `owner` the doctor responsible now, `authoredOn` when it was back. `requested` until seen; then `completed`, with *treatment ordered* or *nothing ordered* in `businessStatus`; or `cancelled`, "Not seen: …". Written for every flagged result, critical or not |
| A critical result telephoned | `Communication`, id `called-…`, to the nurse who took it. **That a nurse then paged a doctor is not in the record** |
| A sign-out | `DocumentReference`, type *Sign-out*, id `signout-…`: what the leaving doctor wrote is still to do, for each patient they wrote of. What they left out is not marked as left out |
| A doctor's visit | `Encounter`, id `review-…`; the vital signs of it; and a progress note (LOINC `11506-3`): *Seen. Treatment changed.* or *Seen. Nothing changed.* |
| What was ordered on a result, given | `Procedure`, id `treated-…` |
| **Who is responsible now** | `CareTeam`, id `team-…`. From the moment a patient reaches the ward it names the team; **a doctor is in it only once the team has taken the patient up**, a median of about two hours later. It follows cover and the change of shift |

**Nothing in the record says that something is going wrong**, nor what a doctor holds in mind. A result with no one's eye on it reads just
like one about to be looked at. Real records seldom show an acknowledgement so plainly (`variations` in the FHIR guide).

## What an agent may ask

An agent advises; people act. Each is a `Task` as the agent guide's *Ask for work* gives it, costs somebody's time, and ends saying who did it and what came of it, or `rejected` with the
reason in `statusReason`.

| Service | What it asks | Costs | Ends |
|---|---|---|---|
| `doctor-told` | **Tell** the doctor `owner` names of a patient: a page, with your words in `code.text` | The doctor a minute | `completed` once read. **Reading is not acting, and the `Task` does not say which it will be**: about 1 page in 8 comes to nothing, and otherwise the patient's results join the doctor's list, at the front if critical. `rejected`, *They are not on duty*, without saying who is. If they are not the one responsible you are not told so |
| `ward-review` | **Review**: the patient's own team comes, about 20 minutes. `priority: stat` goes ahead of the hospital's own reviews | The doctor's time, and everyone's behind them | `completed`, with the note in `output`. Or the doctor **answers without coming**, `rejected` with why: half the time (assumed) when the patient was seen in the last two hours, is no worse and has nothing new. A second while one is open is `rejected` |
| `doctor-spoken-to` | **Escalate**: the patient's nurse finds the doctor responsible and speaks to them. Nobody spoken to lets it pass | The nurse's time and the doctor's | `completed` |
| Withdraw | End **your own** ask that nobody has begun, one of scenario 5's about beds included: change its `status` to `cancelled` | Nothing | `cancelled` |

**A needless review has a second cost.** It counts as a doctor's visit, so the hospital's own nurses do not ask for another at the same score, nor while yours is
open (decision 523).

**Not offered**: ordering a test or a treatment, or acknowledging a result in a doctor's place.

<!-- example: tell-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "doctor-told"}],
           "text": "Potassium 6.4 an hour ago, nobody has acknowledged it"},
  "for": {"reference": "Patient/{{patient}}"},
  "owner": {"reference": "Practitioner/{{doctor}}"}
}
```

<!-- example: review-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "priority": "urgent",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "ward-review"}],
           "text": "Haemoglobin has fallen by 3 since yesterday"},
  "for": {"reference": "Patient/{{patient}}"}
}
```

<!-- example: escalate-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "doctor-spoken-to"}],
           "text": "Told twice of the potassium, no answer"},
  "for": {"reference": "Patient/{{patient}}"}
}
```

<!-- example: withdraw PATCH Task/{{task}} -->
```json
[{"op": "replace", "path": "/status", "value": "cancelled"}]
```

## The hospital's own week

> **These figures are from before 0.13.1**, which changes how the bed office works. They are to be made again on it.

Mean of seeds 1 to 5, nothing attached (30 December 2026; `docs/findings/part6/scenario-4-levers.md` has every figure and its spread). **Seeds differ a great deal**: `action-wait` runs from 3 to 73 hours by seed in the
calibrated set-up and from 71 to 361 in the demonstration.

| | Calibrated | Demonstration |
|---|---|---|
| Results of ward blood tests back | 904 | 994 |
| of which flagged | 86% | 85% |
| of which critical | 4.6 | 6.8 |
| of which showed a trouble | 4.2 | 10 |
| Median hours until a doctor looks at a flagged result | 5 | 5.6 to 9.7 by seed |
| `action-wait`, hours | 38 | 172 |
| `never-acted-on` | 0.26 | 0.44 |
| `critical-wait`, hours | 0.89 | 0.78 |
| `flagged-never-seen` | 0.21 | 0.27 |
| `urgent-wait-night`, hours | 0.69 | 1.17 |
| Medical ward doctors busy, day and night | 90%, 93% | 97%, 97% |

**What there is to win is a few patients.** About one trouble a week (calibrated), or four (demonstration), waits more than 8 hours, and those few make most of `action-wait`. They sit among some 800 flagged results.

**Three fixed rules**, tried as they stand and not adjusted afterwards. The difference from the hospital's own week, calibrated; bold is shown by five seeds:

| | Page criticals unacknowledged for 30 minutes | Page everything flagged, hourly | Review whatever is an hour old |
|---|---|---|---|
| Asked for in a week | 3.4 | 13,500 | 861 |
| `action-wait`, hours | −0.4 (±0.9) | +8 (±31) | +7 (±42) |
| `flagged-never-seen` | 0.00 | **+0.34** | **−0.09** |
| `urgent-wait-night`, hours | −0.05 (±0.19) | **+2.3** | **+1.3** |
| `doctor-time-asked`, hours | **+0.06** | **+225** | **+349** |
| `discharges` | −1.4 (±3.5) | **−71** | **−106** |
| `ward-beds-held`, bed-days | 0 (±4) | **+129** | **+198** |

The demonstration says the same. The first rule costs minutes and is not shown to help, since the hospital already telephones its critical results. The other two stop the hospital: what they ask for takes the time
of the doctors who would have acted. **None of the three is shown to shorten `action-wait`.** Whether anything can, nobody has shown yet.

## What is measured

`wardsim-judge scenario --name scenario-4`, or `scenarios: [scenario-4]` in a trial (`JUDGE.md`, `TRIALS.md`).

| Measure | What it is | Worse |
|---|---|---|
| **`action-wait`** | Hours, all told, from the first result back that showed a trouble to something being done for it, those still waiting included | higher |
| `action-wait-typical` | The median of the same | higher |
| `never-acted-on` | Share of those troubles that ended in intensive care, or with the patient gone, with nothing done | higher |
| `critical-wait`, `critical-late` | Median hours from a critical result being back to a doctor seeing it; the share over an hour | higher |
| `flagged-never-seen` | Share of flagged results nobody saw before they stopped mattering | neither |
| `doctor-told`, `doctor-told-asked` | Times a doctor was told of a patient; those asked for from outside | neither |
| `told-needless` | Of those asked for, the share where no result showed a trouble still to be acted on and no critical one was unseen | higher |
| `told-wrong-person` | Told, and not the one responsible | higher |
| `reviews-asked`, `reviews-needless` | Reviews asked for from outside; the share where nothing was wrong that a doctor could do anything about | neither; higher |
| **`urgent-wait-night`** | Median hours a review, or a critical result put before a doctor, waited at night, whoever asked. **This is the cost of asking for too much** | higher |
| `lost-at-sign-out`, `lost-found-again` | Things a leaving doctor held in mind and did not pass on; the share of them found again | higher; neither |

Which result showed a trouble is the truth, read from the log; the record does not say. A patient who then needs intensive care is counted by scenario 1 as harm and not here again. Each case says when the result
was back, what the record held, who was responsible, each act, who asked for it, what its taker was doing meanwhile, and how it ended. Doctors' and nurses' time, and the part of it a system asked for, are in `shared`.

## What a trial of one day shows

> **These figures are from before 0.13.1**, which changes how the bed office works. They are to be made again on it.

Measured in the demonstration, five seeds of one day, with each fixed rule.

- **A day holds none to three troubles that a result showed**, and none in two seeds of five. Two seeds could show `action-wait` to change only if it changed by 5 hours of the 8.4 a day holds.
- **So one day and two seeds cannot show that a trouble was acted on sooner.** They show that a system runs, what it asks for and is refused, what that costs, and that it has overloaded the doctors: paging everything cost 18.5 hours of doctors' time (±8.4, five seeds) and 5 discharges.
- **`no-night-doctor` begins at 19:00** and a run at midnight, so a one-day run has five of that night's twelve hours, and nothing was shown to change. Give it two days: reviews on the medical wards that night then wait 4.6 to 8.3 hours (medians by seed) against 1.2 to 4.1.

## What is the same in every arm

As in scenarios 1, 2 and 5: who comes, when, with what, and how their illness would run by itself. And **what a blood test would read**: its luck is named by the
patient, the occasion and the reading, and by nothing else. What is not: when the blood is taken (a busy nurse is later), so a value may differ by as much as the patient has changed; and which tests follow a review or a
treatment, for those happen only if the review or the treatment does.
