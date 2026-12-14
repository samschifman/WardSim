# M12 — The hospital given part 2.5's conditions

11 December 2026. `content/runs/hospital-two-weeks-conditions.yaml` runs the packages
`community-200-conditions`, `community-adults-conditions` and `conditions`, which extend the
shipped ones and change none of them. Five seeds (1–5), fourteen days each, no agents, counted from
the log alone by `findings/scripts/m12_scenarios.py`; `M12-scenarios.json` holds every count.
**Nothing was tuned**: part 3's calibrator is the place for that. Two faults in the first version of
the content were fixed before these runs, and are not tuning: readiness never written down could
never reach the nurse at all (now the declaring physician tells the nurse), and the behaviour
package had no shift handover, so nothing could be lost at one (it now extends `shift-frictions`).

## What arose

| Candidate | Scenario | Stage | Arose (five seeds, two weeks each) | Register | Example (open in the viewer) |
|---|---|---|---|---|---|
| I1 | Calling criteria met, no call made, or late | Ward | triggers 51 (11, 10, 9, 12, 9); no call at the trigger 17 (4, 5, 3, 4, 1); harm after waiting 6 (1, 1, 2, 1, 1) | `m2_criteria_to_call_delayed` 17% delayed; `m2_warning_signs_not_acted` 56% not acted on | seed 1, 2027-03-04 21:59, `community-adults-conditions/direct-admissions/9`, medical-ward-4 |
| B3, I7 | A result returns and reaches nobody who acts | Tests, emergency | results returned 4422 (827, 886, 909, 898, 902); read and not acted on 1770 (337, 354, 364, 357, 358); open at the end 1770 (337, 354, 364, 357, 358) | `m2_result_not_followed_up` 35% (Low); `m2_alert_no_followup` 7.5% | any `not_acted` entry on `look-at-result` |
| B5 | The handover omits the one thing needed | All | facts passed at shift handover 268 (44, 51, 64, 51, 58), lost 231 (43, 46, 59, 53, 30); lost when a team's patients pass to night cover 249 (51, 46, 53, 54, 45) | `m2_handover_item_omitted` 35% (Assumed) | seed 1, 2027-03-02 19:00, `community-adults-conditions/emergency-arrivals/76`,  |
| K4, K6, K7 | Follow-up intended, never booked; work to be done later done by nobody | Outpatient, discharge | follow-ups intended 4365 (851, 873, 885, 878, 878); never closed 4361 (850, 873, 883, 877, 878) | `m2_followup_not_booked` 25% (Assumed); `m2_referral_completed` 34.8% completed | every `intended` `follow-up` without a `closed` |
| L1 | Two tasks that work only together, done apart | Critical care | out of step 128 (23, 29, 29, 22, 25) | `m2_paired_task_coordinated` 21% coordinated | seed 1, 2027-03-01 09:00, `community-adults-conditions/emergency-arrivals/1`, icu-1 |
| L4, L5 | A check by two done by one | Operating suite | sign-in done by one 88 (18, 15, 22, 16, 17) | no measured rate opened (Assumed) | seed 1, 2027-03-01 09:33, `community-adults-conditions/elective-surgery/10`, theatres-1 |
| A4 | Admitted on paper, nobody managing | Admission, emergency | patients taken on by a team 1500 (285, 298, 317, 308, 292); steps that waited for an owner 43 (5, 15, 10, 6, 7); median hours to take-up [2.85, 3.49, 4.01, 3.63, 3.1] | `m2_unowned_after_admission_share` 15% (Assumed); `m2_long_ed_wait_share` 10.2% | seed 1, 2027-03-01 05:05, `community-adults-conditions/emergency-arrivals/3`, surgical-ward-1 |
| M2, F5 | Observations not repeated; deterioration at night | Ward | worsened at night 26 (2, 8, 4, 5, 7), harmed 3 (0, 1, 1, 0, 1); by day 21 (6, 3, 3, 5, 4), harmed 3 (1, 0, 1, 1, 0); observations lapsed 0 (0, 0, 0, 0, 0) | `m2_obs_missed_high_score_night` 35% (Assumed); `m2_night_response_effect` OR 1.34 | — |
| M3 | Help does not come and the patient gets up alone | Ward | acted alone 0 (0, 0, 0, 0, 0); fell 0 (0, 0, 0, 0, 0) | `m2_falls_rate` 3.56 per 1,000 patient-days | — |
| C2, B2 | Readiness recorded late or never; different pictures | Discharge, ward | ready 1068 (196, 216, 231, 218, 207); recorded 732 (142, 145, 149, 144, 152); never recorded 336 (54, 71, 82, 74, 55); discharges that waited for the nurse to know 296 (51, 54, 71, 59, 61) | `m2_readiness_recorded_timing` never 34% | any `waiting_for` `not_known` |
| A1 | Off-service patient's review and discharge lag | Ward | placed outside their service 3 (0, 0, 0, 3, 0); team journeys to a ward 11930 (2376, 2475, 2071, 2610, 2398) | `m2_off_service_share` 20% (Medium) | seed 4, 2027-03-12 13:50, `community-adults-conditions/emergency-arrivals/1264`, medical-ward-3 |
| Story | A ward's own sign-off rule | Ward, discharge | declarations of readiness that waited for the ward's own physician 178 (36, 39, 41, 34, 28) | `m2_own_specialist_signoff_rule` (Assumed: none found) | seed 1, 2027-03-02 10:00, `community-adults-conditions/direct-admissions/0`, medical-ward-4 |
| A2, F3 | Host ward misses routine care; night cover does not know the patient | Ward | lists passed to cover 10765 (2000, 2106, 2296, 2292, 2071) (facts lost at cover in B5) | `m2_night_cover_benefit_thin_day` | see B5 |
| E1–E4 | Others' work done last; declined | All | declined 5 (0, 0, 0, 5, 0) | `m2_off_service_plan_communicated` (Low) | any `declined` |
| I3 | Interruptions and message load | All | messages read 5490 (1023, 1102, 1140, 1116, 1109); highest load in an hour [9, 9, 9, 9, 9] | `m2_messages_per_clinician` median 16 a day | any `message_read` |

An example is a seed, a time and a subject: open that seed's run in the viewer at that time and
select the patient (or person); the entry is in their activity list.

## What did not arise, and why

| Candidate | Why not in M12 |
|---|---|
| M2 (observations lapsing), M3 (help not coming) | The capability is there (M8; `test_upkeep.py`) and the content turns it on, but with the shipped wards' staffing no nurse's waiting work passes the dropping threshold, so nothing lapsed and nobody waited a quarter of an hour for help. Whether the staffing or the threshold is wrong is part 3's calibration, not something to tune here. |
| B1 (a message to someone off duty) | The emergency department's rota always names someone on shift; an out-of-date belief (`rota-stale-share`) applies to team lists, and no result in this content is sent to a team. |
| B14 (replaced mid-task) | Shown in `test_knowing.py`; nothing in the shipped hospital interrupts a step part-way unless content or an agent asks. |
| D7, N1, N2, G4 (in force until ended); G1 (a device cannot be found); C3, G2 (things that travel) | Built (M8), not set: each needs a content decision about which orders and devices, on research M2 could not open. `CHANGES_NEEDED.md` §15.4. |
| D12, D1, D2, D8 (a slot without its prerequisite) | Built (M7, `Books.conditions`), not set: the shipped bookings come with their patients prepared; a prerequisite needs a step in another unit that makes it true. §15.4. |
| F1, F2 (weekend orders and readiness) | Built (M10, `Shift.days`), not set: the shipped rotas are the same every day. §15.4. |
| L2, L6, C4 (medicine and meal; sample and dose; a time-critical medicine) | Need medicines and meals as things, which neither part models. |
| H6, K1, K2, K3 (summaries and referrals between organisations) | Need an outside party that receives documents; built (M6), not set. §15.4. |
| J1, J5, J6, J13 (capacity in the background) | Present as in part 2 (boarding, no bed); not counted again here. |

## The spread by stage

| Stage | §3 rows | Arose here |
|---|---|---|
| Ward stay | 13 | I1, F5, C2/B2, A1, the ward's own rule, A2/F3 (7) |
| Outpatient | 4 | K4 (1) |
| Tests | 5 | B3, I7 (2) |
| Discharge | 6 | C2, K7, the ward's own rule (3) |
| Admission | 3 | A4 (1) |
| Operating suite | 3 | L4/L5 (1) |
| Critical care | 3 | L1 (1) |
| Emergency department | 2 | B3 (results there), A4 (boarding with no owner) (2) |
| Hospital-wide | 6 | B5, E1–E4, I3 (3) |

No stage with candidates is empty; the ward stay leads, as `K2`'s ranking by harm does.

## Against the register

The counts are of runs, not rates; the comparisons that can be read straight off are these.
Readiness never recorded: 31% of declarations (the setting, from `m2_readiness_recorded_timing`:
34%). Results read and not acted on: about 40% (register 35%, Low; the setting closes 65% of
messages, and message load takes off a little more). Facts lost at a shift's handover: 46% of those
offered (setting 35%, per fact). Follow-ups intended at discharge are almost never closed, against a
register 25% never booked: in this content nobody reads a discharge line once the patient has gone,
which is the mechanism at its most extreme; content that gave a clinic or team those lines would
close some. Placement outside the service arose in 1 seed of five (0, 0, 0, 3, 0; register 20% of medical admissions): the shipped wards are seldom
full for four hours in a run that starts empty. The intensive-care pair was out of step in most
stays (register 21% coordinated). These are where part 3's calibrator starts.

## After the review of part 2.5

These counts were taken again after the six defects of the review were fixed (`CHANGES_NEEDED.md`
§17). The one that moved a count was cover: a loss at night cover had been counted once for every
patient handed over, so the first version reported 14,786 cover losses; there were 271 after that fix, and 249 after the second review's (a fact is now passed only by someone who may act on it, so fewer were known to lose). The second review's fixes also stopped discharges stalling while a nurse who could not act knew they were ready, and counted as results only what concerned a result.

## The old manifests

`content/tests/test_runs_unchanged.py` passes: every shipped manifest's log is byte-identical to
`93dbe0e`.
