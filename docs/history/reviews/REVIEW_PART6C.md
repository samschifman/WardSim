# Part 6, stage C — the right bed at the right time: hand-over for the review

Built 30 December 2026 on `part-6c-beds`, from `main` at 0.12.1 (`97a85b6`), in local commits. Not pushed, merged, tagged or released.
The plan is `plans/DEVELOPMENT_PLAN_PART6C.md`; each phase's acceptance is in `docs/PROGRESS.md`; decisions 496–511 (`DECISIONS.md`
§43); assumptions 342–350; findings in `docs/findings/part6/` and `docs/research/findings/N/`; what is open, `CHANGES_NEEDED.md` §39.

## 1. The five checks (H118)

On 0.12.1 as released, nothing attached, five settled weeks (`docs/findings/part6/beds-as-they-were.md`):

1. **Wards 69% held, intensive care 63%.** A ward bed is had in 21 minutes, which is the coordinator's own work. Only intensive care is waited
   for: half an hour at most in four weeks, 32 hours in the fifth.
2. **69% because too few patients come**, by an assumption about size. Admissions and stays meet their rows.
3. **At 75% nobody waits for a ward bed either.** At 89% one emergency patient in ten waits over four hours, and intensive care has jammed.
4. **A freed intensive-care bed always went to the ward's patient**, past an emergency patient waiting in 30 cases of 31. Nobody had decided that. In the new set-ups
   it is still so, now by the stated order, which `bed-first` can set aside for one patient.
5. **The record called a kept bed occupied, and a dirty one free.** Confirmed.

## 2. What the sources gave, and what is assumed (H119)

One table: `docs/research/findings/N/N0-summary.md`. **Sourced**: how full; how wrong an expected day of leaving is; nurses' work at a move; how often a
first bed is wrong; what waiting for intensive care does. **Weakly sourced**: the order beds are given out in (one textbook). **Assumed, for want of
any source**: how long a bed is kept (12 h); that a ward bed is given up for intensive care; where those leaving intensive care come in the order; the
coordinator's time over what an agent asks; how long a named bed, a hold or a move is waited for; what a move loses. **Left out**: isolation, operations called off for a
bed, any effect of the wrong ward on the stay.

## 3. What was built

- **Two set-ups**, `hospital-week-beds` and its demonstration, on new packages. **No shipped manifest's run moves**; all seven pinned digests hold.
- **One office for every bed**, with a kept bed that ends, an order, and another service's ward only when there is no other bed.
- **Four asks**: place, hold, put first, move. Each has a tested example, refusals in words, and its cost in `shared`.
- **The record** shows each search and its answer, a bed kept, a bed being cleaned, and an expected day as wrong as real ones.
- **The judge's `scenario-5`** (14 measures), and coordinators', porters' and cleaners' time in `shared`. A 0.12.1 record judged by this code gives the same measures, and a 0.12.1
  judgement loads.
- **The engine's part is off by default** and names no unit, service or scenario. One new plug-in, `place_choice`, with a contract test.

## 4. The hospital, the two fixed rules, and one day (H120, H127)

Five seeds, a settled week, nothing attached (`docs/findings/part6/scenario-5-model.md`, the guide):

| | Calibrated | Demonstration |
|---|---|---|
| Ward beds held; intensive care | **74%**, in the band of 73 to 78; 72% | 89%; 88% |
| A medical ward with no bed ready | never | 13 to 17% of hours |
| Emergency patients over 4 h for a ward bed | 0.1% | 7% |
| Placed on the wrong ward | 2.8% | 9.3% |

**The two fixed rules won nothing, in either set-up** (`scenario-5-levers.md`). Total wait for a bed: −2.5 h (±11.6) and +0.8 (±2.2) of 351 calibrated;
+9.3 (±16.1) and +3.2 (±21.0) of 1,096 in the demonstration. The one thing shown is a cost: 2.6 more coordinator-hours a week for *wrong ward at once* there.
In the calibrated week the hospital had answered 19 of 21 asks before it read them. **Holding a bed moved the wait**: in the two fullest weeks the emergency
department's patients waited 99 and 146 hours less, and others about as much more.

**There is little to win at sourced occupancy**, and the guide says so. What is short is intensive care, in some weeks.

**One day, two seeds** shows that a system runs, what it asks and what that costs, and a change of 20 hours or more in a wait of 67. It cannot show a patient
safer, nor a gain the size of the blunt scripts'. The same section is in all three guides.

**The trial runner** made a one-day trial on a stack of its own and judged it on scenarios 1, 2 and 5 with no hand step. Its arm asked for everybody to be first: 264
of 270 asks were refused, each took the coordinator's time, and the day's wait went from 8 hours to 41.

## 5. Decided otherwise than the plan, or where it left it open

| | Decision |
|---|---|
| The wards filled by hand, not by the calibrator | 509 |
| No operation called off for want of a bed, and no measure of it | 504 |
| Which free beds a patient cannot use: not modelled | 510 |
| Another service's ward at once, not after four hours, unless a bed is being cleaned | 500 |
| The order cannot put an emergency patient for intensive care ahead of one for a ward | 499 |

## 6. What to look at first

1. **Decision 499, the order.** It rests on one textbook, and it decides who waits for intensive care.
2. **Decision 501 and 503**, how long a bed is kept and when a ward bed is given up. A bed manager could settle both in five minutes.
3. **A fault found by reading who got each bed, not by any test**: the wards, and patients from home, were missing from the order and came last. Two sets of five-seed runs were thrown away. It is why
   there is now a test that every asking unit is ranked.
4. **One seed in five has a full intensive care all week**, and every mean of a wait for it is that week's.

## 7. What was not done or not checked

- **Nothing here is clinically reviewed**, and no bed manager has seen it.
- `bed-first` and `bed-move` were not tried as rules over a week. Each is tested through the record; the first was used by the trial.
- The trial had two days' warm-up, so it proves the machinery and not a figure.
- The one-day table for scenario 5 takes its spread from two scripts that work on other scenarios, because the bed rules did nothing in a day. A system that
  works on beds would spread it more.
- The demonstration's intensive care is full for whole weeks in two seeds of five, so its means are mostly those weeks'.
- The viewer was looked at for one thing: a bed to be cleaned reads "dirty" in the Truth and the Record lens alike. A kept bed was not looked for on a screen (39.8).
- Two sources were not read (39.11). The simulator's own reader still refuses a judgement made over one seed (39.10).

**Checks**: `make ci` green (1,375 Python and 154 UI tests); the slow tier passes (15).

## 8. What needs Sam's word

1. The release (0.13.0, by the plan's default). Nothing was pushed, merged or tagged, and the version number is as it was.
2. Whether a clinician or a bed manager should be asked about decisions 499, 501 and 503.
3. Whether the calibrator is worth its seven hours for these wards, now that they are at the sourced figure by hand.
