# What a wait for a bed is made of, a hold that came too late, and a search of two hours

Measured on 30 December 2026, for 0.13.1. Everything but §6 is on **0.13.0 as released** (`92d3db1`, build `0.13.0+e187bcb7b6002640`), before anything was changed. Not clinically reviewed.

**The runs.** Two days of `hospital-week-beds-demonstration` (fourteen days' warm-up, seeds 1 and 2, nothing attached), and seed 2 again with the 61 asks WardLab's rule made, each at
its moment (`scripts/levers/s5_asks_from_a_list.py`). The two days' `simulationDigest`s are those stage C's runs have, so **stage C's own ten weeks, five of each set-up, are used
as they are**. The scripts: `scripts/what_a_bed_waits_for.py`, `scripts/how_right_the_dates_are.py`.

## 1. A hold accepted on a bed that had gone: as reported, to the minute

Seed 2, `emergency-arrivals/2003`, bed 23 of the surgical ward. Asked 13:00, with someone still in it; empty 13:05; clean 14:07; kept at 14:08 for `emergency-arrivals/1208`, whose move had been asked
for at 00:15; that patient in it 14:51. The coordinator came to the hold at 16:50 and agreed to it, for twelve hours. From then the search waited for a bed that would not come.

**Why.** The hold was refused only if the bed was *kept* for another. Once they lay in it, it looked like any bed in use whose patient might leave.

Of the 61 asks, 42 were refused, all because no search was open any more; 9 moves, 8 *put first* and 2 holds were done.

## 2. A search of two hours: the plan's reading was wrong

The plan took the search to be drawn from Shi 2016's time from request to assignment, mean 1.07 hours (register row `p6c_bed_search_time`), so that one search in eight would hold the coordinator for over two hours.
**It is not.** These set-ups draw the coordinator's *work*, median 10 minutes and sigma 0.8, from `p6_bed_assignment_work`, which is assumed (decision 487). The 1.07 hours is a figure to compare with and goes
into nothing.

Seed 1, `emergency-arrivals/2080`: asked 20:05, begun 20:06, done 22:05, 119 minutes: a draw from the far tail, with what interrupted it. How long searches took, breaks and more urgent calls included:

| | Searches | Mean | Median | 90th centile | Longest | Over 30 min | Over 60 min | 117 min or more |
|---|---|---|---|---|---|---|---|---|
| Calibrated, five weeks | 951 | 16 min | 12 min | 34 min | 150 min | 13% | 2.4% | 4 |
| Demonstration, five weeks | 1,082 | 16 min | 11 min | 34 min | 150 min | 12% | 2.1% | 3 |

Two more things the plan had otherwise:

- **The bed is chosen and kept as the search begins, not as it ends**, and the record's `Task` is `completed` then: patient 2080's bed was kept at 20:06:05. What the two hours delay is their setting off, and everybody behind them.
- **The two beds manifests' runs were not pinned** by any test.

So there was no time of waiting drawn as work to take out, and the fallback was taken (decision 540).

## 3. What `bed-wait` is made of

Hours in a mean week of five seeds. *A bed*: none that would do was ready. The rest is the office, with a bed standing ready.

| | Calibrated | Demonstration |
|---|---|---|
| The search for this patient | 47.7 (14%) | 53.4 (5%) |
| The coordinator at another patient's search | 41.7 (12%) | 99.2 (9%) |
| The coordinator free, not yet at it | 19.1 (5%) | 42.9 (4%) |
| The coordinator on a break | 5.5 (2%) | 10.2 (1%) |
| **A bed** | 236.6 (67%) | 890.2 (81%) |
| All | 350.5 | 1,095.9 |

- **Calibrated, the want of beds is nearly all one seed's (3).** In the other four weeks of 119, 93, 86 and 83 hours, a bed was short for 12.5, 5.3, 1.4 and 0.
- **Demonstration, by way** (search, rest of the office, a bed): into critical care 5, 56, 732; emergency department to a ward 31, 76, 145; from home 12, 16, 11; out of critical care 5, 4, 3.
- The coordinator is at a search for 30% of all hours calibrated and 33% in the demonstration, and for about half of them between ten and one.
- **The two days**: seed 1, 28.2 hours, of which 17.3 were behind other patients' searches and 0.4 for a bed; seed 2, 63.0, of which 50.8 for a bed. With the 61 asks, seed 2's was 95.6, and looking at them took the coordinator 6.5 hours.

## 4. How long an ask waits to be looked at

| | Asks | Median | Mean | 90th centile | Longest |
|---|---|---|---|---|---|
| Stage C's two rules, demonstration weeks | 171 | 0.43 h | 0.80 | 1.84 | 5.9 |
| 61 asks in one day | 50 | 1.31 h | 1.37 | 2.84 | 3.6 |

## 5. How right today's expected dates are

Of those who left a ward for home, or any other place, on a day; and of those that morning's dates said would.

| | Left | … with a date | … with that day's | Said today | … and left |
|---|---|---|---|---|---|
| The two days | 41 | 22 | 14 (64% of 22) | 53 | 14 (26%) |
| Calibrated, five weeks | 718 | 374 | 229 (61% of 374, 32% of 718) | 789 | 229 (29%) |
| Demonstration, five weeks | 773 | 415 | 268 (65% of 415, 35% of 773) | 984 | 268 (27%) |

Both of WardLab's counts are right, and are of different people.

**Why so many of the todays were wrong.** The date is a guess at when the care a patient came for will be done, not at when they get away. Of those said to leave today who did not:

| | Care done on an earlier day | Care due that day | Care not done yet |
|---|---|---|---|
| Calibrated, 560 | 235 (42%) | 181 (32%) | 144 (26%) |
| Demonstration, 716 | 345 (48%) | 204 (28%) | 167 (23%) |

So about three in four were of patients whose care was over or due and who were held up, some of them marked for today on several days.

**The source's 65% is of the second sort**: of 1,471 patients named at a morning huddle as leaving that day, 65% did (Barnes 2016, register row
`p6c_huddle_named_who_leave`). The content uses it for something else: the share right among patients whose care ends that day. **It is not the main cause, and 65% is not what to expect here.** On that short-stay unit about 39% of patients left on any day; here it is
14 to 15% of those with a date. Staff who named 51.3% of leavers and wrongly named 17.3% of the rest, as that huddle did, would be right of 33 to 35% on these wards. The record's dates are right of 27 to 29%. Left as it is (`CHANGES_NEEDED.md` 41.1).

## 6. After the changes

The same three runs on the branch.

- **Nothing attached**: every entry of the truth's log is the same, 62,954 for seed 1 and 71,392 for seed 2. Entries of the record are as many as before; those about attendances and searches say more.
  Two days from a cold start of each manifest have the digest 0.13.0 gives.
- **With the 61 asks, seed 2**: the hold on bed 23 is refused at 16:50, *That place has been given to another patient since it was asked for*, and in the same moment patient 2003 has a bed on a medical ward, no surgical
  one being free. They waited 4 hours and not 11. The day's `bed-wait` is 91.6 hours and not 95.6: one patient in one run, which shows that the fault is gone and nothing about how much holds help.
- **The judge**, on stage C's five demonstration weeks: no value of scenario 5's or scenario 2's measures, nor of the shared costs, differs from 0.13.0's judge. `usable-bed-idle` has 1,001 cases and `ward-bed-wait` 973, where they had none;
  scenario 5's judgement of five weeks grows from 7.5 to 11.6 MB.
