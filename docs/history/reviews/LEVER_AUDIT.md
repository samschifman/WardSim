# Lever audit: can something attached to a run change what happens?

15 December 2026 · branch `claude/lever-audit-a8131b` (from `fb5a844`, H61–H70) · asked by Sam

## The answer

**Yes.** Something attached to a run, acting only as an agent can, changes outcomes, in both
directions and often a great deal. The risk that the world plays out as drawn whatever an agent
does is not borne out.

- **One lever helps, and only with knowledge an agent would have to earn.** A `rapid-response`
  Task an hour before a patient worsens took harm after waiting and calls not made from their
  baseline to **zero** (21 requests in five weeks). Nothing else attached made any measure better
  except by making the hospital do less.
- **Many levers harm, some enormously.** Twelve "are you free?" messages an hour to each ED nurse
  added 199 minutes to the median wait to be seen and sent 31 more patients in 100 home unseen.
  Early bed requests, even for the right patients, jam admissions: a reserved bed takes a nurse's
  caseload through the whole ED stay. Writing the operating rooms dirty stopped surgery for a week.
- **The review's claims hold except one:** there are **four** writes with effects, not three —
  a record overwrite of a place makes staff pass work over.
- **Sixteen of 39 measures moved under no lever** — fixed in advance, a staff rule, or a guard that
  is always zero (two wired so they can never count). The judge did not notice surgery stopping:
  it has no throughput measure.

What follows: how it was tested (§1), the inventory of writes and what they touch (§2), the
mechanical checks (§3), the levers and their results (§4), the measures nothing attached moved
(§5), what was found on the way (§6), and what is proposed (§7, also in `CHANGES_NEEDED.md` §19).
Every number is reproducible from the run sets in `findings/levers/runsets/` and the scripts in
`scripts/levers/`.

## 1. How it was tested

- **Configuration**: `hospital-two-weeks-conditions` as shipped, **not calibrated**. No
  calibrated configuration was committed when the audit began: the national calibration was
  still running, and California's changed no hospital value. The answer does not depend on it:
  the question is whether anything moves, not by how much against a standard.
- **Build**: every run was made on the build of `fb5a844` with this audit's changes (`…07cbe960735f09fe`), before part 3's livelock fix (`4dbd35f`, merged into this branch afterwards). The fix changes the build, so these runs are a record of that build; none hung.
- **Runs**: as H68 did, a 14-day warm-up, 7 days measured, seeds 11–15, every lever paired
  with one baseline (`wardsim run set`, `wardsim-judge baseline`). A measure **moved** when the
  95% interval of the paired differences excludes zero.
- **Scripts**: blunt programs with no model in them (`scripts/levers/`), attached as
  `attached: [script]`. They act only through the gateway face, as an agent's writes do, holding
  the clock while they work, waking on timers. Every name they use (service, role, place kind)
  comes from `attachOptions`; they name nothing.
- **The ceiling** (`ceiling.py`) reads the truth — who will worsen and when, who will be
  admitted — and acts only through the same writes. It is a test instrument: its run sets and
  tally files say so.
- **Results** for each lever and measure: **moved**; **took effect, not shown** (the writes had
  effects in the run, the interval spans zero); **no effect** (no write had an effect);
  `unavailable` / `inactive` as the judge reports them. `findings/levers/results.md` has every
  table; `scripts/levers/summarise.py` makes it.

### 1.1 What had to change first

| Change | Why | Where |
|---|---|---|
| What the attached thing is told is part of a run's identity | The run cache was keyed by the *names* of what is attached only: a run set that changed `attachOptions`, or a changed script, was served the old runs. Now the effective run specification carries `attachOptions` (with a digest of the script's source and of the modules beside it that it imports) whenever something is attached; with nothing attached the specification is unchanged, so shipped runs keep their identity. The judge accepts `attachOptions` as part of an `attached` difference | `wardsim_engine/host.py` (`effective_run_spec`, `RunSettings.attach_options`), `runner.py` (`resolved_attach_options`), `judge/wardsim_judge/pairs.py`; tests in `test_bundle_identity.py` |
| A script can be attached | `attached: [script]` with `attachOptions.script: <file>`; the file defines `attach(host, control, options)` | `runner.py` |
| A warm-up can be kept and reused (opt-in) | Every run redid its 14-day warm-up; with `WARDSIM_WARM_UP_CACHE` set, a warm-up is kept by build, packages, manifest and seed and read back. The run from a kept warm-up has the same simulation digest as one warmed up afresh (tested). Unset — the default — nothing changes | `wardsim_engine/warmup.py`; `test_a_kept_warm_up_gives_the_same_run` |
| The scripted client's first round | It set its first timer at `every` seconds from second zero; a run that begins from a warm-up begins at the warm-up's end, so its first round came at the first instant (each later one is set from when the last fired, so only the first was early — checked in H68's bundles: 336 rounds, 30 minutes apart). Now one interval after the clock reads now, like every other round. Cosmetic; kept because reverting it would change the build every run here was made on | `scripted_client.py` |

## 2. The inventory

Paths below are under `engine/wardsim_world/wardsim_world/` unless given in full. "World" is
`world.py`; "triggers" is `services/sim-engine/wardsim_engine/triggers.py`.

### 2.1 The writes that have an effect

Any write the gateway accepts (POST, PUT, PATCH or DELETE on any type but `Subscription`) is first
folded into the engine's own view of the record (`wardsim_engine/gateway.py`, `record.fold_in` /
`record.forget`), then handed to the triggers. That gives **four** ways in, not three:

| # | Write | What it calls | What it changes in the truth | Does nothing when |
|---|---|---|---|---|
| W1 | a new `Communication` to a `Practitioner` | `World.deliver_message` | a `Message` in the person's inbox; under `attention: costly` the person owes `message-read-time` (1 minute) on their next step and the message counts toward their load: above 3 an hour each one more slows every step they start by 5% (`attention.py`, `TellingCosts`); a reply after `message-response` (median 2.4 min). The reply acts only for `ask_check` (the record of the thing is rewritten from the truth) and `ask_sign_off` (`case.signed_off`, then dispatch) | the recipient is not a person the documenter knows |
| W2 | a new `Task` coded from the service system | `World.request_service` | a new case of that service for the patient (or a person, or a place by `focus`): the team takes the patient up if a team answers the service; the patient is moved to the unit at once if the service's chain brings the patient; the case competes for staff, places and devices like any other. It never advances the patient's own journey (`_service_delivered` ignores a side request). Three services act on what is measured: **`rapid-response`** (its `attend` step `treats: hold`: the course is frozen, harm and calls stop — `course.py` `treated`), **`inpatient-bed-placement` / `critical-care-bed-placement`** (the bed manager reserves a bed now; the ED's own request later finds it held), and anything that adds work (tests, transport, a second ED visit, a second stay) | no service coding; no unit offers it (stored, no effect); the patient fits no unit's `only_if` (an error, after any team take-up) |
| W3 | an `Encounter` written (created **or updated**) with a location `planned` or `reserved` | `World.assign_place` | the place held for the patient's case, which is dispatched | the place is not free; the case is not in the place's unit; no step of the case waits for that kind of place; the unit has no caseload room |
| W4 | **any** write of a `Location` or `Device` (or a DELETE) | nothing at once: the world asks the record, through `record_says`, before staff start a step whose place has a state | staff under `human_limits` (`heeds_record`) pass over a step whose place the record shows in use, or not in the state the step needs: here the operating room's `operation` (needs `clean`), and a direct admission's ward or ICU `admission` (needs a clean bed). The record stays as the agent wrote it until the documenter next writes that place | the step's place has no state; the case already holds its place |

What the gateway reports back as effects is W1–W3 only: a W4 write is answered with no effect
although staff go by it (§6.6).

### 2.2 Who and what exposes them (the conditions hospital)

| Unit | Roles | Services an agent can ask for | Who can be asked what (W1) |
|---|---|---|---|
| `ed-1` | emergency-nurse 8/5, emergency-physician 3/2 | `emergency-care` | everyone: "are you free?"; **ED nurses** also a fact ("is bay N free / who is in it") and a check ("please check bay N") about treatment bays; ED physicians availability only |
| `medical-ward-1..4`, `surgical-ward-1` | ward-nurse; ward 4 an inpatient physician | `inpatient-stay` (only if the patient's `inpatient-service` matches) | availability only |
| `icu-1` | critical-care-nurse 6/6, intensivist 1/1 | `critical-care-stay` | availability only |
| `placement-1` | bed-manager 1/1 | **`inpatient-bed-placement`, `critical-care-bed-placement`** | availability only |
| `rapid-response-1` | response-nurse 2/2 | **`rapid-response`** | availability only |
| `lab-1`, `imaging-1`, `transport-1`, `evs-1` | scientists, radiographers and radiologist, porters, cleaners | `laboratory-test`, `imaging-xray`, `imaging-ct`, `patient-transport`, `bed-cleaning`, `icu-bed-cleaning` | availability only |
| `theatres-1`, `clinic-1` | theatre and clinic staff | `elective-surgery`, `theatre-turnover`, `outpatient-visit` (booked services; an agent's request is an unbooked case) | availability only |
| `medicine-team-1`, `surgery-team-1` | inpatient physicians | none (they take up through `inpatient-stay`) | availability only |

Places an agent can hold (W3): ED triage rooms and treatment bays, ward and ICU beds, pre-op bays,
operating rooms, recovery bays, consulting rooms. Places whose state staff read from the record
(W4): operating rooms, ward beds, ICU beds.

### 2.3 The review's claims, checked

| Claim | Verdict |
|---|---|
| Only three writes have an effect | **Wrong.** Four: W4, a record overwrite of a `Location` or `Device`, makes staff pass work over (§3, `mark-or` §4). Also W1 costs the recipient time and load whatever the purpose, so "are you free?" is not free; the `Encounter` trigger fires on updates as well as creates; a `Task` may name a person (`for`) or a place (`focus`) |
| Only ED staff can be asked anything beyond "are you free?"; no unit offers a sign-off | **Right.** ED nurses answer facts and checks about treatment bays; ED physicians and everyone else only availability. No catalogue has a sign-off and no step needs one, so the sign-off mechanism is off. Ward 4's "own rule" is a qualification on the ward round, not a sign-off |
| The four message purposes are all questions | **Right for what they do here.** None tells a fact (`about.fact` is only what a question is about; nothing calls `knowledge.learn`), none opens or closes an intention. `ask_check` does make someone rewrite the record from the truth, and staff read the record (W4) — but here the record is already true, so it changes nothing. `ask_sign_off` is a request that would act, but nothing here offers it |
| Rapid response is requestable | **Right**, and it is the strongest lever: a `rapid-response` Task for a patient before or after they worsen freezes their course (§4) |
| The H68 scripted pair moved nothing | **Right, and why:** its one question every 30 minutes costs one nurse one minute and never reaches the load threshold; its placement only fires when a bay is *free*, and a triaged patient with a free bay is waiting for a nurse, not a bay — holding the bay does not summon one. Nothing it did reached beds, the bed manager or anyone's course. (The `scripted_client` docstring's account of a burst of rounds at the first instant is wrong; §1.1) |

### 2.4 Every measure and guard: what decides it, and which write could reach it

Measures are `judge/measures/community-200.yaml`. R = a rapid-response Task, P = an early
bed-placement Task, X = a Task that adds work or a second stay, M = messages, A = holding a place
(W3), L = a record overwrite (W4).

| Measure | Decided by | Writes that could reach it |
|---|---|---|
| ed-arrivals-per-day | the arrival process | X only: an `emergency-care` Task counts as a second arrival |
| ed first seen: median, p90 urgent, p90 less urgent | triage and rooming waits: nurses, bays, physicians, how often staff look at the board, urgency | M (time owed, slowing), A (reorders or idles bays), X (more ED work); P/X through boarding |
| ed-los-discharged-median | the above, the drawn treatment time, tests | M, X |
| ed-los-admitted(-any)-median, ed-boarding-median | the above, the bed placement wait (free clean staffed beds, the bed manager), escort | **P** (the bed is already held), L (ward beds), X, M |
| ed-left-unseen-share | each patient's drawn leaving hazard against their wait | M, X, A — whatever lengthens the wait |
| ed-admitted-to-ward-share, ed-critical-care-share | disposition drawn at arrival | none directly; they fall when patients leave unseen first |
| ward-occupancy, icu-occupancy | stays drawn at arrival, the discharge chain, cleaning, admissions | P (beds held earlier, and twice — §6.1), X, L |
| ward-stay, icu-stay (median, mean) | stay drawn at arrival, the discharge chain (take-up, ward round, `ready-to-leave` known) | P (the team takes up earlier), X (pollutes) |
| lab-turnaround, imaging-turnaround | lab and imaging staff and devices | X adds work; fewer ED patients seen lowers it |
| first-case-on-time, latest-room-past-1530, surgery-cancelled, recovery-median, recovery-over-three-hours | bookings, sessions, operation and recovery lengths drawn, the recovery wait for a ward bed | **L** (operating rooms written dirty: no operation starts), P (the inpatient's bed), X |
| clinic-wait-median, clinic-not-attended | bookings, punctuality and no-shows drawn | none (an `outpatient-visit` Task is an unbooked case) |
| dues-dropped-per-day | counts `event:dropped`, written only by a `together` step that drops; dues write `due_lapsed` / `acted_alone` | **none: always zero** (§6.4) |
| calls-not-made-per-day | observations every 4 h, the course, the calling plug-in's miss share | **R** (a held course never triggers); M, L slow observations |
| harm-after-waiting-per-day | an hourly chance from crossing the threshold until treated | **R** directly |
| intentions-not-acted-per-day | act and close shares at each reading of an open line | X (any step for a patient with open lines reads them); falls with work done |
| facts-lost-at-handover-per-day | the hand-over pass share | none: no write tells or records a fact |
| placed-outside-service-per-day | the bed manager's wait past 4 h with no bed in service | P, X |
| slots-lost-per-day | slot conditions | inactive here |
| steps-out-of-step-per-day | the ICU breathing trial's window | X (ICU cases); falls with fewer ICU patients |
| interrupted-by-message-per-day, interruptions-per-day | only a response plug-in with `interrupts`; `variable` has none | **none: always zero** (§6.5) |
| breaks-missed-per-day | a named draw of the break-taken share | none |
| devices-out-per-day | fault and maintenance schedules | none |
| intentions-open-mean | lines left at discharge and clinic visits, closed when a worker starts a step for the patient | X (a staffed step for a patient with open lines) |

## 3. The mechanical checks

`content/tests/test_lever_writes.py` holds one deterministic test per write. Each runs the
conditions hospital (seed 3) from empty to 36 hours, holds the clock, makes one write through the
gateway face as an agent would, and reads the truth.

| Write | Test | What it shows |
|---|---|---|
| W1 message | `test_a_message_lands_in_an_inbox_and_costs_the_reader_time` | the message is delivered; the nurse owes time on the next step and their load rises by one |
| W2 rapid response | `test_a_rapid_response_task_holds_a_patients_course` | answered by the rapid-response team; the patient's course is held within three hours |
| W2 early bed | `test_an_early_bed_placement_task_starts_a_bed_search` | answered by the bed manager, whose search begins (no bed came free in the next two hours: capacity) |
| W3 place | `test_a_place_on_an_encounter_answers_a_waiting_step` | a free place held for a waiting step |
| W4 record | `test_a_location_written_as_in_use_is_what_staff_go_by` | the truth unchanged; what the record tells staff changes from free to held |

## 4. The levers and what they did

Each lever is one blunt script and one run set in `findings/levers/runsets/`, paired with
the same baseline (seeds 11–15, 14 days warmed, 7 days measured). Baseline means are in
`findings/levers/results.md` with every interval.

| Lever (run set) | What the script does | Writes in five runs (with effect) | What moved (difference against baseline) |
|---|---|---|---|
| `ceiling-respond` | reads each patient's course from the truth; asks rapid response an hour before onset | 21 Tasks (21) | **harm-after-waiting 0.114 → 0 a day; calls-not-made 0.171 → 0 a day**; nothing else |
| `rr-all-hourly` | asks rapid response for every patient in the hospital every hour | 111,373 Tasks (all) | harm-after-waiting **+0.229** a day (worse: the two response nurses are busy when a real call comes); intentions-not-acted +3.4; intentions-open −33 |
| `bed-early` | asks inpatient bed placement once for every ED patient | 3,867 Tasks (all) | the ED jams: boarding +4,280 min, left unseen +57 points, ward occupancy +23 points (§6.1) |
| `icu-bed-early` | asks critical-care bed placement once for every ED patient | 3,867 Tasks (all) | ICU occupancy **+56 points**, boarding +466 min, left unseen +17 points, critical-care share −1.7 points |
| `msg-ed-nurses` | asks every ED nurse "are you free?" every 5 minutes | 130,975 messages (all) | first seen median **+199 min** (48.5), left unseen **+31 points**, ED stay +409 (discharged) / +319 (admitted), boarding +108 |
| `msg-ward-nurses`, `msg-ward-nurses-20` | asks every ward nurse "are you free?" every 5 minutes (retry: every 20) | stopped unfinished on Sam's word: the first try (every 5 minutes) ran past an hour, and the retry would have shown again what `msg-ed-nurses` shows |
| `mark-or` | writes every operating room as in use and dirty every 5 minutes | 40,300 `Location` writes (40 steps passed over on the record; none reported by the gateway: §6.6) | **no operation in the measured week** (272 in the baseline); the theatre measures went `unavailable`, `surgery-cancelled` unchanged (§6.2); boarding −47 min and ward occupancy −3.3 points (no surgical admissions) |
| `mark-beds` | writes every ward and ICU bed dirty every 10 minutes | 866,020 `Location` writes (146 steps passed over on the record) | nothing: the steps passed over are direct admissions (a transferred patient's bed is held on the way, so the record is not asked); they waited, but no measure counts them apart and they are too few to move occupancy |
| `bays-newest` | holds each free treatment bay for the newest triaged patient, every minute | 2,666 Encounters (2,412) | nothing |
| `ceiling-placements` | holds each free place for the most urgent waiting step | 1,527 Encounters (all) | ED worse: first seen +44, p90 urgent +163, ED stay +49 / +57, left unseen +1.3 points: a bay held for a patient sits empty until a nurse is free |
| `transport-departed` | asks patient transport once for every finished encounter | 17,619 Tasks (6,275) | **intentions-open −82** (1,580); intentions-not-acted **+8.3** a day (25.3): a porter's step for a departed patient reads their open follow-up lines, closing some and counting the rest not acted. Nothing else |
| `lab-flood`, `lab-flood-2h` | asks a laboratory test for every open patient every 30 minutes (retry: every 2 hours) | stopped unfinished on Sam's word: every 30 minutes ran past an hour; the retry would have shown what the other floods show — extra work only harms |
| `ed-flood` | asks emergency care once for every open patient | stopped unfinished on Sam's word: ran past an hour; the retry was stopped 40 minutes in. From the code: each request counts as a second ED arrival |
| `ceiling-beds` | from the truth, asks the bed placement a patient's next stay needs, once, as soon as they arrive, if they are not in another stay | 685 Tasks (all) | the ED jams again: boarding **+1,980 min** (179), left unseen +35 points, first seen +60; ward occupancy −2.4 points. A bed reserved at ED arrival is held through the ED stay (median 5.2 h against 1.1 h, p90 17 h; seed 11) and counts against the ward's nurse caseload meanwhile (§6.1) |
| **`ceiling`** | `ceiling-respond` and `ceiling-beds` together | 709 Tasks (all) | harm-after-waiting and calls-not-made **to zero**, as `ceiling-respond`; and everything `ceiling-beds` did to the ED |

Two earlier ceilings are kept, because what went wrong with them is a finding (§6.1):
`ceiling-v1` asked a bed for patients already in a ward bed (about 60 got a second bed, held until
they left); `ceiling-v2` reserved ward beds for ICU patients before their step-down, held up to
63 hours. Both jammed the ED (boarding +2,990 and +2,130 min) while keeping harm and calls at zero.

### 4.1 Measures × levers

**+** / **−**: moved (the sign of the difference); `.`: the writes took effect, no difference
shown; `0`: no effect; `n/a`: not compared on one side or both.

| Measure | rr-all-hourly | ceiling-respond | ceiling-beds | ceiling | bed-early | icu-bed-early | msg-ed-nurses | mark-or | mark-beds | bays-newest | ceiling-placements | transport-departed | ceiling-v1 | ceiling-v2 | ceiling-beds-v2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ed-arrivals-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| ed-arrival-to-first-seen-median | . | . | **+** | **+** | **+** | **+** | **+** | . | . | . | **+** | . | **+** | **+** | **+** |
| ed-arrival-to-first-seen-p90-urgent | . | . | **+** | **+** | **+** | **+** | **+** | . | . | . | **+** | . | . | **+** | . |
| ed-arrival-to-first-seen-p90-less-urgent | . | . | **+** | **+** | . | **+** | **+** | . | . | . | **+** | . | **+** | **+** | **+** |
| ed-los-discharged-median | . | . | **+** | **+** | **+** | **+** | **+** | . | . | . | **+** | . | **+** | **+** | **+** |
| ed-los-admitted-median | . | . | **+** | **+** | **+** | **+** | **+** | . | . | . | **+** | . | **+** | **+** | **+** |
| ed-left-unseen-share | . | . | **+** | **+** | **+** | **+** | **+** | . | . | . | **+** | . | **+** | **+** | **+** |
| ed-admitted-to-ward-share | . | . | **-** | **-** | **-** | **-** | **-** | . | . | . | . | . | **-** | **-** | **-** |
| ed-critical-care-share | . | . | . | . | . | **-** | . | . | . | . | . | . | **-** | . | . |
| ed-boarding-median | . | . | **+** | **+** | **+** | **+** | **+** | **-** | . | . | . | . | **+** | **+** | **+** |
| ward-occupancy | . | . | **-** | **-** | **+** | **-** | . | **-** | . | . | . | . | **+** | . | . |
| icu-occupancy | . | . | **-** | **-** | . | **+** | . | . | . | . | . | . | **-** | **-** | **-** |
| ward-stay-median | . | . | **-** | **-** | **+** | . | . | . | . | . | . | . | . | . | . |
| ward-stay-mean | . | . | . | . | **+** | . | . | . | . | . | . | . | **-** | . | . |
| icu-stay-median | . | . | . | . | . | n/a | . | . | . | . | . | . | . | . | . |
| icu-stay-mean | . | . | . | . | . | n/a | . | . | . | . | . | . | . | . | . |
| lab-turnaround-median | . | . | . | . | . | . | . | . | . | . | **+** | . | . | . | . |
| imaging-turnaround-median | . | . | **-** | **-** | **-** | **-** | **-** | . | . | . | **-** | . | **-** | **-** | **-** |
| first-case-on-time-share | . | . | . | . | . | . | . | n/a | . | . | . | . | . | . | . |
| latest-room-past-1530-share | . | . | . | . | . | . | . | n/a | . | . | . | . | . | . | . |
| surgery-cancelled-share | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| recovery-median | . | . | . | . | . | **+** | **-** | n/a | . | . | . | . | . | . | . |
| recovery-over-three-hours-share | . | . | **+** | **+** | **+** | **+** | **-** | n/a | . | . | . | . | **+** | **+** | **+** |
| clinic-wait-median | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| clinic-not-attended-share-run | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| dues-dropped-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| calls-not-made-per-day | . | **-** | . | **-** | **+** | . | . | . | . | . | . | . | **-** | **-** | . |
| harm-after-waiting-per-day | **+** | **-** | . | **-** | . | . | . | . | . | . | . | . | **-** | **-** | . |
| intentions-not-acted-per-day | **+** | . | **-** | **-** | **-** | **-** | **-** | . | . | . | . | **+** | **-** | **-** | **-** |
| facts-lost-at-handover-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| placed-outside-service-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| slots-lost-per-day | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| steps-out-of-step-per-day | . | . | **-** | **-** | . | **-** | . | . | . | . | . | . | **-** | **-** | **-** |
| interrupted-by-message-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| breaks-missed-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| interruptions-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| devices-out-per-day | . | . | . | . | . | . | . | . | . | . | . | . | . | . | . |
| intentions-open-mean | **-** | . | **-** | **-** | **-** | . | **-** | **-** | . | . | . | **-** | **-** | **-** | **-** |
| ed-los-admitted-any-median | . | . | **+** | **+** | **+** | **+** | **+** | . | . | . | **+** | . | **+** | **+** | **+** |

## 5. The measures nothing moved, and why

Sixteen of the 39 measures moved under no lever. Why, measure by measure ("fixed in advance":
drawn when the patient or the day is made; "capacity": the lever cannot add any; "no lever": no
write reaches what decides it):

| Measure | Why nothing moved it | What would |
|---|---|---|
| ed-arrivals-per-day | fixed in advance: the arrival process. An `emergency-care` Task would count as a second arrival (found in the code; `ed-flood` was stopped unfinished, §6.9). That is counting, not a lever | ambulance diversion, if wanted |
| icu-stay median, mean | fixed in advance: the stay drawn at arrival; few ICU stays a week (`unavailable` when a lever filled the ICU with reservations) | a write that reaches the ICU's discharge or step-down |
| first-case-on-time, latest-room-past-1530 | fixed in advance: bookings and session times; `mark-or` emptied them (`unavailable`) | writable bookings |
| surgery-cancelled-share | fixed in advance, and blind: no operation in a week under `mark-or` counted as none cancelled (§6.2) | a throughput measure (§7, 19.1) |
| clinic-wait, clinic-not-attended | fixed in advance: bookings, punctuality, no-shows drawn; an agent's `outpatient-visit` is an unbooked case | writable bookings |
| dues-dropped-per-day | wired to an event dues never write (§6.4) | 19.5 |
| facts-lost-at-handover-per-day | staff rule: the hand-over pass share; no write tells a fact | a message that tells |
| placed-outside-service-per-day | capacity: the bed manager places outside only after 4 h with no bed in service; the early-bed levers jammed admissions before the wards filled | — |
| slots-lost-per-day | inactive here | — |
| interrupted-by-message, interruptions | always zero with the response plug-in bound (§6.5) | 19.6 |
| breaks-missed-per-day | staff rule: a named draw of the break-taken share | covering a break |
| devices-out-per-day | fixed in advance: fault and maintenance schedules | a maintenance request |

Several measures "moved" only because the ED did less work: imaging turnaround, intentions not
acted and steps out of step fall when fewer patients are seen. The judge has no throughput
measure to show it (§6.3).

## 6. What was found on the way

1. **A patient can hold two beds, and reserved beds take nurses.** The bed manager reserves a bed
   for any patient a placement is asked for — one already in a bed, or one whose next stay is
   days away — and holds it until the patient arrives or leaves the hospital. Each reserved bed
   counts against the ward's nurse caseload (`_room_for`), and in this hospital caseload, not
   beds, limits admissions (ward occupancy is about 62%). So a few dozen early requests stop the
   wards admitting and the ED fills with boarders (`bed-early`, `ceiling-v1`, `ceiling-v2`). A bed
   manager would not reserve a second bed for a patient in one. Even asked only for patients who
   will need the stay and hold no bed (`ceiling-beds`, the truth read), an early request costs
   more than it saves: the bed is held, and a nurse's caseload taken, through the whole ED stay
   (median 5.2 hours against 1.1 in the baseline), while what it saves — the bed manager's
   search when the ED asks — is short. So in this world no early bed request helps; the lever
   is real but only cuts one way.
2. **Writing the operating rooms dirty stopped all surgery for a week, and no measure says so.**
   With no operation, the theatre measures have no cases and are `unavailable`;
   `surgery-cancelled-share` counts cancellations, not operations not done, and did not move. The
   pair report does not flag a measure available on one side and not the other.
3. **No throughput measure.** Operations done, patients seen in the ED, admissions: none is
   measured. A lever that makes the hospital do less shows as better turnarounds.
4. **`dues-dropped-per-day` is always zero.** It counts `event:dropped`, which only a `together`
   step that drops writes; dues write `due_lapsed` and `acted_alone`. The baseline has no
   `due_lapsed` either in seed 11; the guard watches nothing.
5. **The two interruption guards are always zero here.** `interrupted-by-message` and
   `interruptions` are written only when a message interrupts, which needs a response plug-in with
   `interrupts`; the conditions hospital binds `variable`, which has none. The guards' mechanism is
   given as `plugin:attention!=default`, which is on — so they are compared, and always equal.
6. **The gateway does not report a record overwrite's effect.** A W4 write is answered with no
   effects although staff go by it; an agent cannot tell it acted. Only the log shows it
   (`passed_over_on_record`), which the summary counts.
7. **Messages cost without limit.** About 3,700 messages a day to the ED nurses (twelve an hour each) were all delivered and
   all cost time; no one stops answering or ignores a flood.
8. **A rapid response visit before the patient worsens prevents it for good.** `treats: hold`
   freezes the course for the rest of the stay. With the truth to read, 21 visits in five weeks
   took harm and missed calls to zero. An agent sees only observations every four hours; how much
   of this it could reach is the agent's problem, but the hold being permanent is the world's.
9. **The floods are slow.** A laboratory test for every open patient every 30 minutes, emergency
   care once for each, and twelve messages an hour to every ward nurse did not finish five runs in
   an hour (the baseline's five take about 4.5 minutes). The retries — a quarter of the intensity,
   or two hours — were stopped unfinished on Sam's word (the laboratory one after 1 h 40 min), as
   unlikely to show anything new.
10. **Runs and code.** `rr-all-hourly`, `bed-early` and `ceiling-placements` were run before
    `ruff format` reformatted four of the scripts; the difference is formatting only, and their
    script digests differ from the committed files'. Re-runs were cut on Sam's word. The
    `scripted_client.py` docstring still describes the burst disproven in §1.1; correcting it
    would change the build every run here was made on, so it is left, and noted (CHANGES_NEEDED
    §19).

## 7. Proposals

Each is in `CHANGES_NEEDED.md` §19; none is built.

| # | What | Kind | For |
|---|---|---|---|
| 19.1 | Throughput measures: operations done, ED patients seen, admissions (a day) | judge | §6.2, §6.3 |
| 19.2 | The pair report flags a measure available on one side only | judge | §6.2 |
| 19.3 | The bed manager does not reserve a bed for a patient who holds one in a unit that gives the stay; a reservation lapses if not taken within a time | E | §6.1 |
| 19.4 | Decide whether a reserved bed counts against nurse caseload before the patient arrives | E, C | §6.1 |
| 19.5 | `dues-dropped-per-day` counts `due_lapsed` | judge | §6.4 |
| 19.6 | The interruption guards' mechanism is the response plug-in's `interrupts`; or the conditions hospital binds an interrupting response | judge, C | §6.5 |
| 19.7 | The gateway reports a record overwrite of a place or device staff read | API | §6.6 |
| 19.8 | A limit to what messages cost: past a rate, staff ignore them | E, C | §6.7 |
| 19.9 | A held course holds for a time, or treatment before onset only delays it | E, C | §6.8 |
| 19.10 | Levers for what nothing moves (§5): a message that **tells** a fact (handover losses, ward discharge waits on `ready-to-leave`); a sign-off and fact/check catalogues outside the ED; a Task that counts as a call made; covering a break; a device maintenance request; writable bookings for the clinic and theatres | E, C, API | §5 |
| 19.11 | The world under a request flood is slow | E | §6.9 |
| 19.12 | Correct the `scripted_client.start` docstring (the next change that touches the engine) | Docs | §6.10 |

