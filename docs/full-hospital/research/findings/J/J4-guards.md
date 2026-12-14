# J4 — What to guard, and how far a source can justify a limit (phase H65)

14 December 2026. For each guard of the part 3 plan (§4.3), whether a published figure can justify
a **limit** a calibration may use to put a candidate out (a disqualifier), or only a **direction**
(the guard must not get worse than the uncalibrated starting point, or than the candidate it is
compared with). A limit needs a figure that matches the simulator's measure field by field (rule
8); otherwise the figure can at most say which way is bad and how large harm is elsewhere.

**Result: no guard has a sourced figure that fits the contract, so neither standard holds a figure
with `role: guard`.** Every guard below is a direction. Two things stand in the way, and both are
general:

1. **Unit.** The judge counts the facts part 2.5 writes in the log as rates **per day** (`event:`
   rates, `judge/measures/community-200.yaml`). Published rates are per 1,000 patient-days, per
   patient, per call, per test or per handover. A per-day count depends on the hospital's size and
   volume, which the calibration itself moves. A unit per patient-day, or a share over the cases
   that could have suffered the fact, would let several of these become figures.
2. **Population and definition.** Most of the rates are from one or a few hospitals, often outside
   the United States, each with its own definition (what counts as a delay, an omission, a lost
   item).

Sources: K3 (`docs/full-hospital/research/findings/K/K3-verified.md`, opened 11 December 2026) for
part 2.5's rates; those not reopened in H65 are marked ‡ and are cited for the direction only.

| Guard (§4.3) | What the simulator logs (judge measure) | Best published figure | Limit or direction | Why |
|---|---|---|---|---|
| Dues lapsed, help not given | `dues-dropped-per-day`; falls (the M3 path) | Falls 3.56 per 1,000 patient-days, 26.1% injurious (Bouldin 2013, NDNQI, US adult units ‡); 65% of patients "always" got help when they called (HCAHPS, Oct 2025 ‡) | **Direction** | Per patient-day vs per day; HCAHPS is a perception survey. A per-patient-day unit would let the fall rate become a limit (a US adult, multi-hospital figure). |
| Responses late or not called, and what came of waiting | `calls-not-made-per-day`, `harm-after-waiting-per-day` | Calling criteria present in the 4 h before 17% of 5,568 calls (Tirkkonen 2020, Australia and Finland ‡); warning signs not acted on adequately in 56% (NCEPOD 2012, UK ‡); ward-to-ICU transfer delayed in 46%, median 5.4 h (Churpek 2016, US ‡) | **Direction** | Shares of calls or of deteriorating patients, not a daily count; non-US. A share over patients meeting the criteria would match Tirkkonen's definition. |
| Intentions left open, and for how long | `intentions-not-acted-per-day`, `intentions-open-mean` | Tests not followed up: inpatients 20.04-61.6%, ED 1.0-75% of tests (Callen 2011 systematic review †); 16% of pending tests named in discharge summaries (Were 2009 ‡); 34.8% of referrals completed (Patel 2018 ‡) | **Direction** | Ranges this wide justify no limit; denominators are tests or referrals, not days. |
| Facts lost when work changed hands | `facts-lost-at-handover-per-day` | 80% of verbal handoffs miss at least one key element without a structured tool (I-PASS, register ‡); the simulator's 35% is Assumed | **Direction** | Per handover vs per day; "key element" is not the simulator's "fact". |
| Work sent to someone away | (no judge measure yet; M6/B1 did not arise in M12) | 14% of messages to someone off duty (Wong 2009 ‡) | **Direction** | One hospital; a share of messages. |
| Message load | `interrupted-by-message-per-day` | Median 16 messages a clinician a day (JAMA Netw Open 2024 ‡) | **Direction** | Per clinician-day vs per hospital-day; a per-person-day unit would make it a figure. |
| Days placed outside the patient's service | `placed-outside-service-per-day` | 33% of medicine admissions bedspaced, 24-40% by hospital (Kohn 2020, Canada ‡) | **Direction** | Share of admissions, Canadian; Europe PMC did not serve the full text in H65. |
| Slots lost | `slots-lost-per-day`, `surgery-cancelled-share` | Day-of-surgery cancellation 1.23% (Olson 2015, one US centre ‡) to 5% (register) | **Direction** | Definitions differ; not reopened. |
| Steps out of step | `steps-out-of-step-per-day` | Awakening and breathing trials coordinated on 21% of eligible days (Olsen 2023, 15 US units ‡) | **Direction** | A share of eligible days, not a count. |
| Staff breaks | `breaks-missed-per-day` | A break free of patient care on 47% of shifts (register `nurse_break_pattern` ‡); California labour law on meal periods (not opened) | **Direction**; a **regional limit is possible** for California once the law is opened | A legal requirement is a limit by nature; it is per staff member and shift. |
| Staying late | (no judge measure yet) | One nurse in three works late (Ma & Stimpfel 2018 ‡) | **Direction** | Per nurse-shift. |
| Interruptions | `interruptions-per-day` | 5 an hour (ICU nurses), 9 an hour (ED physicians) (register ‡) — these are inputs of the simulator, not outcomes | **Direction** | Comparing the simulator's input with itself proves nothing. |
| Boarding | `ed-boarding-median` (decision to departed, admitted) | Hospital-month medians 2.0-3.4 h, 6.58 h above 85% occupancy; the article refers to a 4-hour standard for boarding (Janke 2022 †) | **Direction**, with a **threshold** a calibration may adopt: the share of admitted patients boarded 4 h or more (`at_least: 240`) | Janke's figures are of hospital-months, not patients; the 4-hour line is a recommendation, not a rate. The adult patient-level median is in the NHAMCS public-use file (wanted). |
| Beds nobody can staff | (none) | NHSN counts staffed beds only (J1) | **Direction** | — |
| Waits by acuity (quantiles) | `ed-arrival-to-first-seen-p90-urgent`, `-less-urgent` | None adult: NHAMCS publishes waits for all ages and not by triage level (J3 B1) | **Direction** | The public-use file gives adult waits by triage level (wanted); with it, the 90th centile for levels 1-2 could be a limit. |
| Device downtime | `devices-out-per-day` | Failure and repair rates (Iadanza 2019; CT downtime 50 h a year, CADTH) are inputs (register ‡) | **Direction** | Inputs, not outcomes. |
| State of the record | (record judged, assumption m) | Wrong and gap shares 5% are scenario settings (register) | **Direction** | No published rate of record error in this sense. |

## What a calibration's specification can take from this (H70)

- Every guard: **"no worse than the starting configuration"** on the same seeds (rule 14), with
  the guard's spread across seeds as the room allowed. That is a direction, and it needs no
  figure.
- **Boarding 4 hours**: a guard measure "share of admitted patients boarded 4 h or more" may be
  defined and held to "not above the starting point"; the 4-hour line is the source's, the limit
  on the share is not.
- When the per-patient-day unit or the public-use file arrives, the falls rate (3.56 per 1,000
  patient-days) and adult waits by triage level are the first two guards that could become
  sourced limits.
