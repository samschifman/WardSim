# H99 check 2: does a set-up settle, and with what warm-up

**Of the content before 0.12.0.** Decision 491 changed these set-ups' runs; today's figures are in `docs/guides/SCENARIO_1.md`.

Run on 28 December 2026, nothing attached, seven days measured. The first six rows are 0.10.2's code and
content; the settled demonstration is this branch's new population on the same engine. Scripts:
`scripts/settled_and_scarce.py` (wards), `scripts/emergency_queue.py` (emergency department) and
`scripts/waits_for_a_bed.py` (intensive care).

**Result: the calibrated set-up settles with a fourteen-day warm-up. The demonstration does not settle at
any warm-up: its wards level off, but its emergency department's queue goes on growing.**

## The wards: patients at each midnight, mean of the seeds

| Set-up, warm-up | Seeds | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | Start to end |
|---|---|---|---|---|---|---|---|---|---|---|
| Calibrated, 3 days | 3 | 38 | 51 | 64 | 73 | 78 | 81 | 87 | 91 | +142% |
| Calibrated, 7 days | 3 | 73 | 78 | 95 | 103 | 103 | 101 | 101 | 98 | +34% |
| **Calibrated, 14 days (settled)** | 6 | 102 | 106 | 111 | 116 | 112 | 111 | 108 | 108 | +5% |
| Demonstration, 3 days (as shipped) | 3 | 47 | 61 | 77 | 87 | 98 | 103 | 105 | 102 | +116% |
| Demonstration, 7 days | 3 | 91 | 98 | 104 | 105 | 108 | 112 | 109 | 108 | +18% |
| Demonstration, 14 days | 2 | 106 | 112 | 107 | 112 | 114 | 128 | 134 | 127 | +20% |
| … calibrated arrivals, 14 days | 6 | 98 | 103 | 110 | 113 | 110 | 110 | 109 | 106 | +8% |
| **… and twice the episodes, 14 days (settled)** | 6 | 102 | 105 | 109 | 112 | 110 | 110 | 109 | 107 | +5% |

The clinical hospital has 172 ward beds. **With the shipped three days, the wards more than double during
the measured week, in both set-ups.** One seed alone is not level at any warm-up: calibrated, fourteen days,
the six seeds go 75 to 106, 113 to 102, 106 to 105, 95 to 110, 112 to 110 and 111 to 112. So "level" is
said, and tested, of the mean of several seeds.

## The emergency department: patients in it at each midnight

| Set-up, warm-up | Seeds | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|---|
| Calibrated, 3 days | 3 | 10 | 32 | 37 | 27 | 24 | 20 | 11 | 20 |
| Calibrated, 7 days | 3 | 12 | 31 | 28 | 18 | 21 | 15 | 15 | 15 |
| **Calibrated, 14 days (settled)** | 6 | 15 | 28 | 33 | 28 | 32 | 22 | 20 | 13 |
| Demonstration, 3 days (as shipped) | 3 | 26 | 61 | 69 | 46 | 48 | 58 | 38 | 38 |
| Demonstration, 7 days | 3 | 36 | 70 | 73 | 68 | 75 | 67 | 76 | 87 |
| Demonstration, 14 days | 2 | 68 | 100 | 121 | 118 | 143 | 144 | 148 | 152 |
| … calibrated arrivals, 14 days | 6 | 24 | 42 | 43 | 44 | 46 | 36 | 40 | 32 |
| **… and twice the episodes, 14 days (settled)** | 6 | 18 | 33 | 36 | 34 | 36 | 25 | 22 | 16 |

It has 24 treatment bays. The calibrated department is busy in the week and clears by its end. The
demonstration of 0.10 does not: seed 3 at fourteen days went from 74 patients to
199, 175 of them with no room yet. A third seed at fourteen days was stopped on its sixth day with 258 in
the department, so that row has two seeds; it had also slowed to about a tenth of the usual speed (`CHANGES_NEEDED.md` 35.5).

**Why: intensive care is full.** At three times the episodes its 12 beds hold 11.6 patients on average
over the week, and those who need one wait a median of about two and a half days in five seeds of six.
They wait in an emergency bay, 14 or 15 of the 24 at a time in seeds 1 and 2, so new patients have no
room. Dropping the extra arrivals, as the plan's question 6
foresaw, is not enough:

| Fourteen days, calibrated arrivals | In the emergency department, start and end, by seed | Intensive care, patients of 12 |
|---|---|---|
| Three times the episodes | 23 to 58; 59 to 37; 14 to 47; 17 to 14; 20 to 15; 14 to 23 | 11.6; 69 of 76 waited over 4 h |
| **Twice the episodes** | 18 to 19; 31 to 18; 13 to 20; 16 to 7; 16 to 15; 14 to 16 | 10.4; 47 of 77 waited over 4 h |

**The wards alone hid this.** Their census at seven and fourteen days looks nearly level, which was the
first reading here; the queue showed only when one run became slow.

## What was taken (decision 464)

- Calibrated: `hospital-week-clinical-settled`, the same packages, fourteen days' warm-up.
- Demonstration: a new population with the calibrated arrivals, as the plan named for this case, **and twice
  the calibrated chances of a serious episode, not three times**, which the plan did not;
  `hospital-week-clinical-demonstration-settled`. Two was the
  first value tried, and was judged by whether the hospital settles, not by what any arm gains.
  **It shows less in a week**: about 10 calls of the team, where the shipped one has 21, so a trial on it
  needs more seeds or a longer run. How many was not worked out. Intensive care is still busy, near full in three seeds of six.
- The test (`content/tests/test_level_week.py`) holds both the wards and the emergency department.

## What it means for work already done

- WardLab's kept week trials ran on the shipped demonstration: a hospital whose wards double and whose
  emergency queue peaks at about 40 to 60 patients without a room (seeds 1 to 3). Both arms had it, so pairs stand;
  absolute figures are of a filling hospital.
- **The plan's advice to try `run.warmUp: 14d` on 0.10.2 with the demonstration is withdrawn.**
- A three-day warm-up is short for the calibrated set-up too; the plan expected this of the
  demonstration only.
