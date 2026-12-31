# Scenario 2: getting patients home when they are ready

What an agent system may read, do and know about patients leaving, in the set-ups with part 6's wards
(0.12.0). **The clinical model is not clinically reviewed** (decision 413). Much of what stands between a
patient and home has thin sources: `docs/research/findings/M/M7-what-is-sourced.md` says which figures are
sourced and which are **assumed**, and the register, the content and every judgement say it too.

| Set-up | Run manifest | What it is for |
|---|---|---|
| **Calibrated** | `hospital-week-wards` | The hospital as the sources describe it, a level week after fourteen days' warm-up |
| **Demonstration** | `hospital-week-wards-demonstration` | Sicker, no busier. A judge compares two arms of it and refuses to hold it to a standard |

The same hospital holds scenario 1 (`SCENARIO_1.md`). **There is no switch for a scenario**: patients
get worse and patients go home on the same wards, under the same nurses, whichever is judged. A trial
chooses what it is judged on (`scenarios: [scenario-1, scenario-2]`), and its system chooses what it does.

## What happens to a patient

1. A patient's care takes the time it takes, drawn as they arrive. Nothing an agent does shortens it.
2. They are **fit to go** when that is over and no vital sign has been outside its limits for 24 hours:
   temperature 37.8 °C or more, pulse 100 or more, breathing 25 or more, systolic pressure 90 or less,
   oxygen saturation under 90%, not alert. That is the truth, and it is not in the record.
3. A doctor **says so** on the next morning's round. It is written then, or later, or in about one stay in
   three never (as published): the later order always is. Now and then a doctor calls care done
   with up to a day to run, or misses a sign that is out: patients do leave too soon, as real ones do.
4. Then what is in the way is asked for, each thing by someone, some time after: see the table. Most patients
   have nothing but the order, the medicines and the ride; some wait days.
5. When all of it is there the doctor writes the **order**, medicines to take home and a ride are asked for,
   and the patient goes when they come.
6. Some **come back**: a new `Patient` in the record with the same name, birth date and record number, and
   `link` (`seealso`) to the one before. Only the returns that come of how they left are added; the
   hospital's ordinary returns are among its arrivals.

A patient who is getting worse is not fit, and one for whom an intensive-care bed is wanted is not sent home.

## What stands in the way, and what the record shows

Each is in the record from being asked for to being had: `active` or `requested`, then `completed`. That open
order or task **is** the record of the delay; nobody writes a reason, as in real hospitals they seldom do.

| What | Read | Who does it | Can it be hurried? |
|---|---|---|---|
| Fit to go | `Observation?code=406210007`, value `428483004` ("Medically fit for discharge") | The ward's doctor, on the round, which begins at 10:00 | By asking them to come and see |
| A therapist's assessment | `ServiceRequest`, code `306359005` | Therapists, weekdays 08:00–16:30 | Yes |
| A specialist's advice | `ServiceRequest`, code `11429006` | Specialists, 08:00–18:00 | Yes |
| A test | `ServiceRequest`, text "Laboratory test wanted before going home" | The laboratory, day and night | No: it is quick |
| **A result nobody has looked at** | `DiagnosticReport`, code `11502-2`; a `Task` "Result back, to be seen by the patient's team", open until read | The ward's doctor, in the afternoon | Yes: tell them it is back |
| An insurer's authorisation | `Task`, text "Insurer's authorisation for care after the hospital" | The discharge office asks, weekdays; the insurer answers | **No** |
| A place in a facility | `ServiceRequest`, code `25675004` | The discharge office asks; the facility answers | **No** |
| The family | `Task`, text "Family to be ready to receive the patient" | The discharge office asks; the family answers | **No** |
| The order to discharge | `ServiceRequest`, code `58000006` | The ward's doctor, 08:00–20:00 | No |
| Medicines to take home | `Task`, code `373784005` | The pharmacy, 08:00–19:00, for half of patients | Yes |
| A ride | `ServiceRequest`, code `710351004` | A driver from outside | No |

## What an agent may ask

Each is a `Task` as the agent guide's *Ask for work* gives it. It takes the time of whoever does it, from
the same people everyone else's work waits for; it may be refused; and it ends in the record. A second Task
for the same thing while the first is open is `rejected` ("is already open for this patient"), and one every
member of staff on duty has declined ends `rejected`. The patient's own doctors never decline: what they are asked waits its turn.

| Service | What happens | What it costs |
|---|---|---|
| `discharge-review` | The patient's doctor comes to see whether they can go, without waiting for the round. If they are fit it is said there and then. **A doctor asked is likelier to call care done early** (twice, assumed), and a patient let go early is likelier to come back | A doctor, about 10 minutes |
| `discharge-chase` | A ward nurse rings round: therapy, a specialist's advice and medicines that have been asked for come off the list and go to the front | A nurse, about 6 minutes |
| `result-told` | The doctor is told that **the test one waits for before going home** is back, and reads it without waiting for the afternoon. For any other result, with part 6 stage D's ward tests, page a named doctor instead ([`SCENARIO_4.md`](./SCENARIO_4.md)) | A doctor, about 3 minutes, then the reading |
| `therapy-assessment`, `specialist-advice`, `insurance-authorisation`, `facility-place`, `family-ready`, `discharge-medicines`, `ride-home` | Asked for ahead, before the hospital would. It is done once: the ward does not ask again | Whoever does it, whether or not it turns out to be needed |

Nothing an agent writes sends a patient home. The hospital does not chase: no source was found for how often
a real one does, so the baseline has none, and that is an assumption in an agent's favour.

<!-- example: chase-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "discharge-chase"}]},
  "for": {"reference": "Patient/{{patient}}"}
}
```

<!-- example: review-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "discharge-review"}]},
  "for": {"reference": "Patient/{{patient}}"}
}
```

<!-- example: result-request POST Task -->
```json
{
  "resourceType": "Task",
  "status": "requested",
  "intent": "order",
  "code": {"coding": [{"system": "http://wardsim.dev/fhir/CodeSystem/service", "code": "result-told"}]},
  "for": {"reference": "Patient/{{patient}}"}
}
```

## The hospital's own week

Five seeds, fourteen days' warm-up, nothing attached. In brackets, the lowest and highest seed.

| | New wards | Demonstration | The sources |
|---|---|---|---|
| Patients leaving in the week | 139 (118–164) | 138 (118–160) | – |
| `fit-to-gone`, hours, median | 15.6 (14.3–17.3) | 14.6 (13.7–16.2) | No source has a clock for "fit" |
| Gone a day or more after being fit | 15% (11–22) | 14% (11–20) | 17.9% of stays held a day or more |
| `fit-days`, bed-days | 129 (106–153) | 130 (113–153) | – |
| Order written, hour of day, median | 12:30 | 12:24 | 11:50 |
| Order to gone, hours, median | 2.2 (2.0–2.3) | 2.2 (2.1–2.3) | 2.2 (134 minutes) |
| `left-with-signs-out` | 16% (14–21) | 17% (14–21) | 18.7% |
| `left-with-care-to-do` | 3.4% (0–6.7) | 3.8% (1.4–5.6) | None; assumed |
| `came-back`, per 100 leaving | 0.9 (0–1.7) | 1.8 (0.7–2.5) | About 1.1 back for having left too soon; set to that |
| `before-noon` | 21% (17–31) | 20% (16–30) | – |
| `ward-bed-wait`, hours, median | 0.35 | 0.35 | – |

**What stands in the way, in a week:** everybody's ride (139) and most people's medicines (68); a specialist's advice
(28), a therapist (15), an insurer (11), a place in a facility (6), a family (3). An answer takes a median of about 0.8 hours
for the ride, 1.5 for medicines, 6 for advice, 22 for therapy, 24 for a family, 26 for an insurer and 41 for a place. The last
three are outside the hospital and cannot be hastened.

**What asking does**, by two fixed rules that are nobody's agents (`docs/findings/part6/scenario-2-levers.md`): ringing round about
every open thing brought `fit-to-gone` down by 1.7 hours for 14.5 hours of nurses' time a week. Asking every
patient's doctor every day took 162 hours of doctors' time and did not shorten the wait: by the median it was longer.

## What is measured

`wardsim-judge scenario --name scenario-2`, or `scenarios: [scenario-2]` in a trial (`JUDGE.md`, `TRIALS.md`).

| Measure | What it is | Worse |
|---|---|---|
| `fit-to-gone` | Hours from fit to gone, median, of those who left having been fit | higher |
| `fit-days` | Bed-days spent by patients fit to go, those still there included. **The steadier of the two** | higher |
| `left-with-signs-out`, `left-with-care-to-do` | Shares who left too soon, by each way | higher |
| `came-back` | Returns seen in the period, per 100 discharges. Assumed. Half come after four days, so a week shows few | higher |
| `ward-bed-wait`, `ward-bed-wait-long` | The wait downstairs for a ward bed, and the share over four hours | higher |
| `before-noon` | Share leaving before noon. Described only: no study read shows that it shortens stays | neither |
| `staff-time-asked`, `discharges` | What an attached system's requests took; how many left | neither |

Each case says when the patient was fit, when a doctor said so and the order was written, what stood in the
way and who asked for it, and how it ended. **What the scenarios share** (nurses', doctors' and the response
team's time by who asked, beds held) is in every judgement under `shared`, and in a trial's report once, above
the scenarios.

What is the same for a patient in every arm, and what is not, is in `SCENARIO_1.md`. It holds here: how long
their care takes, what will stand in their way, and whether a doctor errs on a given day are drawn for the
patient, and no other patient's fate uses them up.

## What a trial of one day shows

**That your system runs, what it asks for, and what that costs; and a gain in patients going home only if it is very large.** Over two seeds the judge shows
a difference only when both agree to within about 15%.

| | A day holds | Two seeds would need to differ by |
|---|---|---|
| `discharges` | 20; between seeds it varies by 7 | 10 |
| `fit-to-gone`, hours, median | 22 | 18 |
| `fit-days`, bed-days | 23 | 4.4 |
| `left-with-signs-out`, share | 0.16 | 0.24: more than there is |
| `came-back` | none | cannot be shown: nobody has had time to |

Asking the ward to ring round about every open thing got 2.6 more patients home in the day, for 3 hours of nursing. Five seeds showed it; two would
not be expected to. For a gain of that size, run a week and five seeds.

The figures, and how they were made: [`scenario-5-levers.md`](../findings/part6/scenario-5-levers.md) §4, from the demonstration of scenario 5's set-up.
Beside scenario 4's set-ups, which include these: [`scenario-4-levers.md`](../findings/part6/scenario-4-levers.md) §4.
