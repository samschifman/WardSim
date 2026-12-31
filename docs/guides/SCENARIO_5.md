# Scenario 5: the right bed at the right time

What an agent system may read, do and know about beds, in the set-ups with part 6 stage C's placement
office. **The clinical model is not clinically reviewed** (decision 413). What the sources give and what is
**assumed** is in `docs/research/findings/N/`, and the register and the content say it too. The model is in
`docs/findings/part6/scenario-5-model.md`.

| Set-up | Run manifest | What it is for |
|---|---|---|
| **Calibrated** | `hospital-week-beds` | The hospital with its wards as full as US hospitals' are, a level week after fourteen days' warm-up |
| **Demonstration** | `hospital-week-beds-demonstration` | Fuller than that, so beds run short. A judge compares two arms of it and refuses to hold it to a standard |

The same hospital holds scenarios 1 and 2 (`SCENARIO_1.md`, `SCENARIO_2.md`). **There is no switch for a
scenario**; a trial chooses what it is judged on (`scenarios: [scenario-1, scenario-2, scenario-5]`).

## What happens to a request for a bed

1. Every patient who needs a bed on a ward or in intensive care has one looked for by the **placement
   office**, one coordinator at a time: from the emergency department, before an operation, from home, up to
   intensive care, and out of it.
2. The coordinator takes them in this order: theatre patients, those leaving intensive care, those
   coming from home or a ward, the emergency department last; the longest wait first within each. The one US
   order found has theatres before home and wards, and the emergency department last; where those leaving intensive care come is
   assumed, and other sources rank otherwise.
3. The bed must be clean, empty, kept for nobody, on a ward of the patient's service, with a nurse who has
   room for one more. Of those, the ward with the most beds free.
4. If the service has no bed free at all, a bed on **another service's ward** is taken at once. If it has
   one being cleaned, the patient waits for that, for up to 4 hours (assumed).
5. The bed is then **kept** for them until they come, for up to 12 hours (assumed). After that it is let go and
   another looked for. A patient has one bed kept, and one search, at a time.
6. A patient who goes up to intensive care gives up their ward bed as they get there (assumed). When they can
   leave, a ward bed is looked for, and they stay in the intensive-care bed until one is had.
   The bed is chosen, kept, and shown in the record **as the coordinator begins** the search; the patient sets off, and the next search
   begins, when they are done with it. That takes them about 11 minutes for half of patients, over 30 for one in eight, over an hour for
   one in 45, and very rarely about two hours, though beds stand ready all the while: it is how long that patient takes to place, drawn once,
   with the coordinator's breaks and more urgent calls added. **It is meant**, and the others wait behind it. How long the work takes is
   assumed (register row `p6_bed_assignment_work`). The coordinator is searching for about a third of the day, and about half of the late morning.
7. **No operation is called off for want of a bed.** No US figure was found for how often one is; the
   patient has the operation and waits in recovery.

## What the record shows

| What | Read |
|---|---|
| A bed looked for, by whatever way | `Task`, code `inpatient-bed-placement` or `critical-care-bed-placement`, id `bed-…`, `in-progress`; `requester.display` is the unit the patient waits in (none: at home), and from 0.13.1 `input` "Where the patient waits" refers to its `Location` (FHIR lets no `requester` be a place); `input` "Service of the ward wanted" is `medical` or `surgical` (a ward bed only) |
| Which patients a ward is for (0.13.1) | `HealthcareService?service-type=inpatient-stay`: its `specialty`, `medical` or `surgical` in `…/CodeSystem/inpatient-service`, and its `location` |
| Its answer | The same `Task`, `completed`, with the bed in `output`; or `cancelled`, with why |
| **A bed kept for someone** | `Appointment`, id `kept-…`, `booked`, naming the patient and the bed, until `end`; then `fulfilled` or `cancelled`. **The bed itself reads `U`**: take the kept ones away before calling a bed free |
| **A bed held that is not free yet** (`bed-hold`; 0.13.1) | `Appointment`, id `held-…`, `pending`, naming the patient and the bed, until `end`; then `fulfilled` when the bed is kept for them, or `cancelled` with why in `cancelationReason` |
| A bed | `Location.operationalStatus`: `O` a patient in it, `U` empty and ready, `H` waiting to be cleaned or being cleaned, `C` empty and no nurse has room for its patient |
| When a patient is expected to leave | `Observation?code=94664-0`, written at 10:00 each day for about half of patients. **It is often wrong**, as real ones are: right to the day for 24% of patients four days or more ahead and 34% the day before. **Today's can be read two ways.** Of those who left having a date, it said that day for 61 to 65%; of all who left, for about a third, as many have no date. **Of those it says will leave today, 27 to 29% do** (five weeks of each set-up). It is a guess at when their care will be done, not at when they get away: about three in four of the rest are held up after it, and may be marked for today day after day |
| That a patient is leaving | The order, `ServiceRequest` code `58000006`; the bed is empty a median of about two hours later |
| Where a patient lies | `Encounter`, class `IMP`, id `ward-…`: its last `location` |

Nothing in the record says that a patient is truly fit to go, or when.

## What an agent may ask

An agent advises; the coordinator acts. Each is a `Task` as the agent guide's *Ask for work* gives it. It
takes the coordinator a look of about 5 minutes (assumed), out of the time everyone's beds wait for. Then it is
`completed`, or `rejected` with the reason in `statusReason`.

| Service | What it asks | Refused when |
|---|---|---|
| `bed-choice` | **Place** a waiting patient on the ward, or in the bed, that `location` names. It may be another service's. It holds for 4 hours, or until `restriction.period.end` if sooner; after that any bed that would do is taken | They have no search open; the bed is in use, not clean, kept, or without a nurse; it is no place for such a stay |
| `bed-hold` | **Hold** the bed `location` names, not free yet, for a waiting patient: it goes to them once it is clean. For 12 hours at most, or until `restriction.period.end` | It is kept or held for another; no search is open; since it was asked for, the bed has been given to someone new, or its ward has closed (0.13.1) |
| `bed-first` | **Put first**: the patient goes before everybody else waiting | They have been already; no search is open |
| `bed-move` | **Move** a patient from the ward they are on to the ward or bed `location` names, or, with none named, to another ward of their service. A nurse gets them ready, a porter takes them, a cleaner does the bed they left, and a nurse there settles them in. **What the nurses knew of them is handed over.** (All of it, in this set-up; with stage D's ward tests about a third is lost, as at a change of shift) | They are in no ward bed; they are there already; a bed is being arranged; none came free in 24 hours |

**You may withdraw your own ask before the coordinator has begun it**: change its `status` to `cancelled` (part 6, stage D). **It saves all of their time**: the look is never made, and for a move the search is not
either. A move still waiting for a bed has not begun, so it may be withdrawn while it waits. Once they have begun, nothing is saved: the `Task` goes back to `in-progress`, *It has begun, and goes on*, and so it does for anyone but
the asker. Withdrawing does not undo what an ask already `completed` did, but a bed
held for a move is given up with the move.

**While a bed is held, that is the bed the patient waits for**: no other is found for them, though one comes free, until the hold is over. It is over
when the bed is kept for them, when its time is up, when something else is asked for them, or, from 0.13.1, at once when the bed is taken by somebody else or its ward closes. Then any bed that would do is
looked for. Before 0.13.1 a hold on a bed already given away was accepted, and the patient waited out its hours for nothing.

**An ask can come too late.** With few asks, half are looked at within half an hour, a quarter take over an hour, and the longest took six; with 60 in a day, half
take over 1.3 hours. Most patients' beds are found sooner than that, and the answer is then `rejected`, "No request for a place is open for this
patient." It took the coordinator's 5 minutes all the same. Ask for those whose wait will be long. If the bed is found before the
coordinator has begun your ask, withdraw it, and it costs them nothing. (From 0.14.0; before it, no ask could be withdrawn.)

While a request of the same kind is open for a patient, a second is `rejected`. **Not offered:** calling off an
operation, discharging a patient, and sending one out of intensive care before their doctor has.

<!-- example: place-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "bed-choice"}]},
  "for": {"reference": "Patient/{{patient}}"},
  "location": {"reference": "Location/{{ward}}"}
}
```

<!-- example: hold-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "bed-hold"}]},
  "for": {"reference": "Patient/{{patient}}"},
  "location": {"reference": "Location/{{bed}}"},
  "restriction": {"period": {"end": "{{until}}"}}
}
```

<!-- example: first-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "bed-first"}]},
  "for": {"reference": "Patient/{{patient}}"}
}
```

<!-- example: move-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "bed-move"}]},
  "for": {"reference": "Patient/{{patient}}"},
  "location": {"reference": "Location/{{ward}}"}
}
```

## The hospital's own week

Five seeds, fourteen days' warm-up, one week, nothing attached. In brackets, each seed.

| | Calibrated | Demonstration | A source |
|---|---|---|---|
| Ward beds held | **74%** (66, 80, 77, 78, 71) | 89% (89, 90, 91, 89, 83) | 75.3%, US average |
| … the surgical ward | 82% | 92% | |
| Intensive care held | 72% (69, 84, 99, 60, 46) | 88% (96, 99, 99, 87, 59) | 65%, 60 to 76 |
| Hours in which a medical ward had no bed ready, each | **none** | 13 to 17%: up to 46 and 32 in two seeds, under 5 in three | |
| … surgical; intensive care | 8%; 23% | 25%; 60% | |
| Emergency department to a ward, median hours; over 4 h | 0.37; 0.1% | 0.54; 7% | 2.4 below 85% held, 6.6 above; from another moment |
| Emergency department to intensive care, median hours | 0.3 to 0.4, and 28 in one seed | 2.5, 40, 76, 1.0, 0.3 | – |
| A ward to intensive care, median hours | 0.4 to 0.9, and 13 in one seed | 2.9, 8.3, 14, 1.4, 0.5 | – |
| Intensive care to a ward; recovery to a ward | 0.2; none | 0.2; none | 15 on average, one hospital; 8 in 100 patients delayed, one hospital |
| Placed on the wrong ward | 2.8% | 9.3% | 20 to 33% of medical patients lie on one, in fuller hospitals |
| Operations called off for want of a bed | none, by the model | none | No US figure |

**At the occupancy US hospitals report there is little to win on the wards.** A medical bed is always there; what a patient waits for is the
coordinator's own few minutes. What is short is **intensive care, in some weeks**, and now and then the surgical ward. Nothing was added to make beds scarcer
than the sources do. The demonstration is made so that they are; it is a claim about no hospital.

**The hospital is easier than life in three ways**: fewer lie on the wrong ward, nobody waits long to leave intensive care or recovery, and nobody
dies of waiting.

## What is measured

`wardsim-judge scenario --name scenario-5`, or `scenarios: [scenario-5]` in a trial (`JUDGE.md`, `TRIALS.md`).

| Measure | What it is | Worse |
|---|---|---|
| `bed-wait` | Every hour in the period that anyone waited for a bed, by every way to one, those still waiting included. It holds the office's own work, so it is never nought | higher |
| `wait-emergency-to-ward`, `wait-recovery-to-ward`, `wait-home-to-ward`, `wait-into-critical-care`, `wait-out-of-critical-care` | The same hours, by the way | higher |
| `bed-wait-long` | Share of requests for a bed not answered in four hours | higher |
| `usable-bed-idle` | Bed-hours that a clean, empty, staffed bed kept for nobody stood while someone of its service waited | higher |
| `kept-bed-hours`, `kept-unused` | Bed-hours kept for someone not yet come; how many were kept and never come to | neither; higher |
| `wrong-ward-days`, `placed-on-wrong-ward` | Bed-days on another service's ward; share of ward beds found that were | neither: the studies of what it does to a stay disagree |
| `moves`, `facts-lost-at-moves` | Patients moved from ward to ward because someone asked, per 100 stays; what the nurses knew and did not pass on | higher |

Each case says who waited, for what, where, what was asked about it and by whom, and how it ended. From 0.13.1 it names the bed
(`ended.reference`), the unit they waited in (`troubleBegan.reference`; none: at home) and when a patient last left that bed (`recordHeld`, `bed-left`); and `usable-bed-idle` has a case for each
patient who waited while a bed that would do stood ready, with the first three such beds (`JUDGE.md`). `shared` holds the
coordinator's, porters' and cleaners' time, and the part a system asked for.

**What `bed-wait` is made of.** In a mean calibrated week (351 hours) a third is the office and two thirds a want of beds, nearly all of that in one seed of the five; in the other four, a bed was
short for a few hours at most and the wait is the office's. In the demonstration (1,096 hours) four fifths is a want of beds, most of it intensive care's
([`beds-0.13.1.md`](../findings/part6/beds-0.13.1.md)).

**A bed-hour is not a patient-hour.** Shortening `bed-wait` by asking for everybody to be first moves the wait to whoever is asked
for last. Read it beside `coordinator-time-asked`, `moves` and `facts-lost-at-moves`.

## What a trial of one day shows

**It shows that your system runs, what it asks for, what is refused and why, and what that costs. It can show a large change in the total wait. It
cannot show a small one.** Over two seeds the judge's interval is so wide that a difference is shown only when both seeds agree to within
about 15%.

One settled day of the demonstration, nothing attached; the last column is the least that two seeds would usually need to differ by.

| | A day holds | Two seeds would need |
|---|---|---|
| `bed-wait`, hours | 67; between seeds it varies by 93 | 20 or more |
| `wait-emergency-to-ward`, hours | 9.9 | more than there is |
| `wait-into-critical-care`, hours | 54, nearly all in some seeds | 14 or more |
| `usable-bed-idle`, bed-hours | 14 | more than there is |
| `moves`, and the time asked for | none, unless asked for | shown, if both seeds ask for much the same |

- **In a calibrated day two fixed rules found nothing to ask for, in any of five seeds.** Use the demonstration for one day, or run the week.
- **Ask only when it is needed.** An arm that asked for every emergency patient to be first had 264 of 270 asks refused, and each took the
  coordinator's time: the day's wait went from 8 hours to 41.
- **Give the arm `state: {mode: none}`.** One that keeps what it learns between runs gets no interval at all.
- Over a week and five seeds, neither rule was shown to shorten a wait. In the two fullest weeks, holding beds took hours from the emergency department's
  patients and gave about as many to those from home and those waiting for intensive care.

The figures, for all three scenarios: [`scenario-5-levers.md`](../findings/part6/scenario-5-levers.md).
Beside scenario 4's set-ups, which include these: [`scenario-4-levers.md`](../findings/part6/scenario-4-levers.md) §4.

## What is the same in every arm

As in scenarios 1 and 2: who comes, when, with what, and how their illness would run by itself; which day each expected date says and how wrong it is.
What is not: which bed a patient has, when they get to it, and so which nurses look after them and what those know. A patient's stay is counted from
reaching the ward, so an earlier bed can mean an earlier leaving.
