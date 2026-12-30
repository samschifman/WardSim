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

<!-- RULES --> *To be written when the runs of H127 are in.*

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

<!-- NOT --> *To be written when the runs of H127 are in.*

## 8. What needs Sam's word

1. The release (0.13.0, by the plan's default). Nothing was pushed, merged or tagged, and the version number is as it was.
2. Whether a clinician or a bed manager should be asked about decisions 499, 501 and 503.
3. Whether the calibrator is worth its seven hours for these wards, now that they are at the sourced figure by hand.
