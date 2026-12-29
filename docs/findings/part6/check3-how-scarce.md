# H99 check 3: how scarce are the response team and the ward's nurses

**Of the content before 0.12.0.** Decision 491 changed these set-ups' runs; today's figures are in `docs/guides/SCENARIO_1.md`.

Run on 28 December 2026, nothing attached; each a measured week. Scripts:
`scripts/settled_and_scarce.py`, `scripts/waits_for_a_bed.py`. Means over the seeds; six seeds for the settled set-ups, three for
the others.

**Result: at no set-up is the team, or a ward's nurse, scarce in the sense of anyone waiting for one. What
is scarce, above all in the demonstration, is a bed in intensive care.**

| | Calibrated, 3 days | **Calibrated, settled** | Demonstration, 3 days (0.10) | **Demonstration, settled** |
|---|---|---|---|---|
| Seeds | 3 | 6 | 3 | 6 |
| Patients per ward nurse on duty: mean (least and most by day) | 2.0 (1.0–2.8) | 3.0 (2.1–3.6) | 2.4 (1.4–3.3) | 3.0 (2.1–3.6) |
| Nurse-hours with five patients or more | 0% | 5% | 1% | 4% |
| Ward nurse's work, ready to begun: median, nine in ten | 1.0, 3.6 min | 1.0, 3.9 min | 1.1, 4.0 min | 1.1, 4.0 min |
| Patients admitted to a ward, a week | 154 | 151 | 181 | 151 |
| Response-team calls, a week | 9.0 | 8.8 | 21.3 | 10.5 |
| Calls per 1,000 patients admitted in the week | 59 | 59 | 118 | 70 |
| Calls begun within 30 min of another | 2 of 27 | 1 of 53 | 6 of 64 | 3 of 63 |
| Team with patients, of 168 h | 5.1 h | 5.1 h | 12.2 h | 6.0 h |
| An attendance, median | 35 min | 34 min | 34 min | 34 min |
| Calls that found both responders busy | 0 of 27 | 0 of 53 | 1 of 64 | 0 of 63 |
| Waits over 4 h for a ward bed | 30% | 30% | 38% | 24% |
| Intensive care: patients in its 12 beds, mean | 7.2 | 7.6 | 10.0 | 10.4 |
| Waits over 4 h for an intensive-care bed | 15 of 46 | 32 of 78 | 44 of 60 | 47 of 77 |

- **The team.** Two responders. On the calibrated settled week they are with patients about 5 of 168
  hours. In twelve calibrated weeks, at three warm-ups, no call found both busy.
- **Overlap.** The register's sourced share of calls beginning within 30 minutes of another is 6.3%
  (0.05–0.10). Here it is 1 of 53 calls and 3 of 63 at the settled set-ups, and 6 of 64 in the shipped
  demonstration: few calls, so these cannot be told apart from the sourced share.
- **Ward nurses.** A ward is staffed for five patients a nurse with every bed full, day and night
  alike. The settled wards are about 63% full (109 of 172 beds), so a nurse has about three, and five on
  about one nurse-hour in twenty. Work a ward's nurse does is begun a median of one minute after it
  is ready, nine in ten within four, and almost none after thirty. The register's sourced ratio is 5.9
  (3–9) and its sourced occupancy 75.3% (65–90%): the hospital sits at or below the low end of both.
- **Intensive care.** 12 beds. The calibrated settled week holds 7.6 patients in them on average, the shipped demonstration 10.0,
  the settled one 10.4. In the shipped demonstration 44 of 60 waits for one passed four hours, in the seeds' medians 13 to 42 hours. So a call that keeps a patient out of intensive
  care frees something others are waiting for.
- **What people do wait for is a ward bed**: about three in ten wait over four hours, with a third of the
  beds empty. Why was not traced.

## The calibrated set-up calls more often than the guide said

`SCENARIO_1.md` said the calibrated set-up has "about 30 response-team calls per 1,000 ward admissions".
That is the register's value (30, range 15–60). In the six settled weeks there were 53 calls and 905
patients admitted to a ward: **59 per 1,000 (95% interval 44 to 77, taking calls as independent)**, at
the top of the range. Part 5's own last calibration runs gave 99, 38 and 16, a mean of 51, so this is
not new. The judge's `team-calls` says 35 for the same weeks, because it divides by everyone on a ward
in the week, the hundred or so already there included. Nothing was tuned; `CHANGES_NEEDED.md` 35.2.

## What it means for the plan

- A trial that rations the team (§6, row c) rations something nobody is queueing for. That is a fair
  picture of the sources, which say a team is seldom short; it is not a hard problem.
- What a call costs has to come from what the responders and nurses leave undone, which no figure here
  shows: nothing waits long enough to be left. Stage B's H104 should find a sourced cost before
  building one, or say there is none.
- The scarcity that is there already is intensive care. A scenario that wants a real shortage could start
  from it, without inventing one.
