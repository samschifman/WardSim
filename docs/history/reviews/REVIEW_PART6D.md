# Part 6, stage D — nothing falls through the cracks: hand-over for the review

Built 30 December 2026 on `part-6d-results`, from `main` at 0.13.0 (`92d3db1`), in local commits. **Not merged, tagged or pushed; the version is unchanged.**
The plan is `plans/DEVELOPMENT_PLAN_PART6D.md`; each phase's acceptance is in `docs/PROGRESS.md`; decisions 512–529 (`DECISIONS.md`
§44); assumptions 351–361; findings in `docs/findings/part6/` and `docs/research/findings/N/`; what is open, `CHANGES_NEEDED.md` §40.

## 1. The six checks (H129)

On 0.13.0 as released, nothing attached, five settled weeks (`docs/findings/part6/results-as-they-were.md`):

1. **The night doctor is not idle.** The plan thought so. The medical wards' doctors are busy 88% of the night (95% in the demonstration), nearly all of it taking up new patients at an assumed 90 minutes each.
2. **`ward-review` from outside works**, but its `Task` said `completed` and nothing else, and asked twice it was done twice.
3. **Nothing in the patient's course was a trouble a blood test shows.** What the warning score missed was nearly all sudden collapse, which nothing shows.
4. **No doctor is named in the record** for a median of 2.0 hours after a patient reaches a ward.
5. **A ward move lost nothing**, the round begins at 10:00, and a team's doctor cannot decline: two guides said otherwise.
6. **A flood of reviews stops the hospital**: its own reviews wait 66 hours by night instead of 1.1.

## 2. What the sources gave, and what is assumed (H130)

`docs/research/findings/N/N4` to `N7`; 105 register rows. **Sourced**: how often blood is taken; critical limits; how the laboratory telephones and how soon (5 minutes); how soon a doctor answers a page (3);
how many patients a night doctor covers (25 to 75); pages a patient-night (0.8); how often a major bleed arises. **Assumed, for want of any source**: how long the nurse takes to reach the doctor (10 minutes);
what goes first on a doctor's list; how often a result leads to an order (9 in 10, half, 1 in 20); how long the blood leads the vital signs; how often failing kidneys arise; what a sign-out loses (1 in 5); how often a doctor
answers a review without coming (half, when nothing is new). **Left out**: past what rate a doctor stops reading; results telephoned to the wrong ward; imaging; microbiology; a second doctor going up the line.

## 3. What was built

- **Two set-ups**, `hospital-week-results` and its demonstration, on new packages. **No shipped manifest's run moves**; the pinned digests hold.
- **Ward blood tests** that read the patient's hidden state, two troubles that show there first, and what happens to a result: telephoned, looked at, missed, passed on or lost.
- **A doctor's list with an order.** Two new plug-ins, `work_order` and `following_up`, each with a contract test and a default that changes nothing.
- **Asks**: tell, review, have the nurse speak, withdraw. Each has a tested example and refusals in words.
- **The record** shows each result, whether a doctor has seen it, sign-outs, and what a review decided. It never says what is going wrong.
- **The judge's `scenario-4`** (15 measures). A 0.13.0 record judged by this code gives the same measures to the last digit, and a 0.13.0 judgement loads.
- **A blood test reads the same in every arm**: of some 5,000 tests taken in both the plain weeks and those with the first rule, all but about 14 read the same, and those were taken at another time or after other treatment. A slow test holds it.

## 4. The hospital, the three fixed rules, and one day (H138 to H140)

`docs/findings/part6/scenario-4-levers.md`; the guide has the short form. Five seeds, a week each.

- **The hospital's own week** (calibrated, then demonstration): 904 and 994 results, 4.2 and 10 of them showing a trouble. `action-wait` is 38 and 172 hours, most of it from the one and the four troubles a week that wait over 8 hours.
- **Paging criticals** (3 or 4 a week): 3 to 4 minutes of doctors' time a week, and nothing shown to be better.
- **Paging everything flagged, hourly** (13,500 and 16,900 a week, over 99% needless): 225 and 281 hours of doctors' time, 71 and 89 fewer discharges, more flagged results unseen, longer urgent waits at night.
- **Reviewing whatever is an hour old** (861 and 863 a week, 98% or more needless): 349 hours, 106 fewer discharges. More flagged results seen; more troubles acted on, which is not shown.
- **No rule is shown to shorten `action-wait`.** Nothing was adjusted after any result was seen.
- **One day, two seeds**: shows what a system asks and costs, not that a trouble was acted on sooner. The disruption's night starts at 19:00, so a day has five of its hours; two days have it all.
- **A trial naming all four scenarios** ran on a stack of its own and was judged on each (findings, §6). Its first try failed for a fault in the record that no test had seen.
- **Beside stage C's set-ups**: patients go home later and urgent reviews wait less. Each difference is explained in the findings, §4.

## 5. Decided otherwise than the plan, or where it left it open

| | Decision |
|---|---|
| Two troubles a blood test shows, taken out of sudden collapse's share | 514 |
| Results only flagged go among the ordinary work, not last | 516 |
| A page does not interrupt | 517 |
| The share told the wrong doctor is not a number: whoever is responsible is told | 518 |
| The responsible nurse is not in the record | 526 |
| Critical results left rarer than a US hospital's | 527 |
| The demonstration made less full, after its first version jammed | 529 |

## 6. What to look at first

1. **Decision 516 and assumption: 90 minutes to take up a patient.** Between them they decide how long anything urgent waits, and what an agent's asking costs. A ward doctor could settle both in five minutes.
2. **Decision 514.** The two new troubles are the scenario. Their rate is half sourced (bleeds) and half assumed (kidneys), and their lead over the vital signs is assumed.
3. **Decision 527.** The calibrated week has about five critical results where a US hospital this size would have many more. A trial about critical results needs many weeks or the demonstration.
4. **Four faults found only by reading cases by hand**, not by any test (`docs/PROGRESS.md`, H132–H137), and one found by a figure that was exactly nought: what a page costs its reader was in the run but not in the judge's `doctor-time-asked`.

## 7. What was not done or not checked

- **No clinician has seen any of it.** What is assumed for want of a source is in §2, and marked in content and the guide.
- **Flagged results wait 5 hours for a doctor where the one paper found gives 3**, and critical results are too few (decision 527). Both left as they came out.
- **Only the first rule is a fair picture of an attached system.** The other two are the extremes, and were not tuned. No intelligent system has been tried, so whether `action-wait` can be shortened is not known.
- **The runs behind §4 have a fault in their record** corrected since: the report of a test taken after a treatment named a white-cell result that was not there. A real record server refuses it, and the first trial of this set-up failed for it.
  No rule or measure reads that reference. The runs were not made again; the trial was, on the corrected content.
- **Nothing was watched in the viewer.** It shows the new steps, results and asks by what it already does; whether that reads well was not looked at.
- `CHANGES_NEEDED.md` §40 has the rest.

## 8. What needs Sam's word

1. The merge and the release.
2. Whether a ward doctor should be asked about decisions 514, 516 and 519 and the 90 minutes.
3. Whether scenario 3 should bring glucose, platelets, clotting and blood gases to the wards (40.5).

## 9. The outside project's open items, answered in words

The numbers are its own list's, not `CHANGES_NEEDED.md`'s.

| Asked | Answer |
|---|---|
| 23 (a write refused with 409) and 24 (an interval of `null`) | Answered in 0.13.0; nothing more here |
| 28.1, what a case's `at` counts from | Simulated seconds from the beginning of the **warm-up**: the record's time is the run's start, plus `at`, less `measuredFrom` (`JUDGE.md`) |
| 28.3, whose time `team-busy` is | The attendance's length, once, for the one nurse who goes. `team-time` adds up everyone's (`JUDGE.md`) |
| 29.2, an admission order never ends | Still so |
| 29.5, `ward-bed-wait` has no cases | So by design: it is a median. The long ones are the cases of `ward-bed-wait-long`, and every wait is in `scenario-5` (`JUDGE.md`) |
| 29.6, how an intensive-care bed search looks | As any other search, since 0.13.0 |
| 29.7, how to know the response team's attendance | `Encounter` with an id beginning `response-`: `finished`, with a start, no type and no end (`SCENARIO_1.md`). Intensive care's own stay has no type either |
| 29.8, a nurse's words | `DocumentReference`, type LOINC `34746-8` (`SCENARIO_1.md`) |
| A treatment limit read as "watch less" | It says what not to do if the heart stops, and nothing about watching (`SCENARIO_1.md`) |
