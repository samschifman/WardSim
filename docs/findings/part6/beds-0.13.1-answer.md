# Answers to the questions about scenario 5, for 0.13.1

To WardLab, whose ten trials of fixed rules on 0.13.0 raised them. Each is **a fault**, **meant**, or **a gap in the guides**, with what was done. The figures are in [`beds-0.13.1.md`](./beds-0.13.1.md). 0.13.1 was
released on 30 December 2026; what it changes of a run is at the top of its section in [`CHANGELOG.md`](../../../CHANGELOG.md).

## A. The two that mattered most

**A1. A hold on a bed that had gone to someone new. A fault, corrected.** We made your run again and it is as you say, to the minute.

- *Should the hold be refused?* Yes, and it now is: `rejected`, "That place has been given to another patient since it was asked for." It is so when, at the moment the coordinator looks, the bed is kept for or used by somebody who was not in it when you
  asked. A bed that is only empty, or being cleaned, can still be held. A hold already in force falls at once if its bed is taken or its ward closes, and any bed that would do is looked for.
- *May the patient be given another bed while one is held?* No, as before: that bed is what was asked for. It lasts until its time is up, the bed is kept for them, or it can no longer be met.
- In your case the patient now has a bed at 16:50, after 4 hours. **Before, they waited 11, and your rule was charged with it.**
- A hold is now in the record: `Appointment`, id `held-…`, `pending`, then `fulfilled` or `cancelled` with why.

**A2. A search of two hours with beds ready. Meant; nothing changed; now in the guide.** How long placing one patient takes the coordinator is drawn once a patient: half take about 11 minutes, one in eight over 30, one in 45 over an hour, about one in 300 two
hours. It is the same patient in both your arms because the draw is the patient's own. The others wait behind it: in your seed 1, 17 of the day's 28 hours of `bed-wait` were that. **How long the work takes is assumed**, and
whether such a tail is wanted is a question we have left open (`CHANGES_NEEDED.md` 41.2).

Know also that the record says a bed was found (`Task` `completed`, `kept-…` `booked`) as the coordinator *begins*. The patient sets off when they are done.

## B. The guide

**3. "Today's are right for 65%". A gap, filled; the dates are left as they are.** Of patients who left *having a date*, 61 to 65% had that day's. Of patients *said to leave today*, 27 to 29% did. Your 14 of 22 and 14 of 53 are both right. The guide now gives
both. The date is a guess at when a patient's care will be done, not at when they get away: about three in four of the wrong todays were of patients whose care was over or due and who were held up, and such a patient may be marked for today day after day. **Take a date of today as a little over one
chance in four, and look at what still stands in the patient's way.** (The published 65% is of patients named for the day on a unit where far more leave each day; staff as accurate as those would be right of about a third here.) Whether a patient held up should be given a later date is open (41.1).

**4. The service's values. A gap, filled.** `medical` and `surgical`.

**5. Asks that come too late. Meant; now in the guide.** With few asks half are looked at within 26 minutes; with 60 in a day, 1.3 hours. Most searches are over sooner. A look costs 5 minutes whatever the answer.
*May a system cancel its own Task?* Not in 0.13.1: the change is stored, the coordinator still looks, and no time is saved. It is built with part 6's stage D, which is not yet released: there, an ask nobody has begun can be withdrawn and saves all of the look.

## C. The record

**6. A ward's service. A gap, filled.** `HealthcareService.specialty` of a ward's `inpatient-stay` is `medical` or `surgical`, in `http://wardsim.dev/fhir/CodeSystem/inpatient-service`: the word a bed request uses.

**7. `requester` as a reference. Not to be done as asked; done another way.** FHIR R4 lets a Task's `requester` be a person, an organisation, a device or a patient, and never a place. The Task's `input` "Where the patient waits" now refers to the `Location`. The `display` stays.
A patient at home has neither.

## D. The judge

**8. The bed, and where they waited. A gap, filled.** `ended.reference` is the bed; `troubleBegan.reference` the unit they waited in; `recordHeld` has `bed-left`, when a patient last left that bed.

**9. Cases for `usable-bed-idle` and `ward-bed-wait`. A gap, filled.** The first has one for each patient who waited while a bed that would do stood ready: for how long, how many beds, and the first three by name. One bed two people waited for is in both cases and counted once in the measure. The second has one for each
wait its median is of. **No measure's value changes.**

## Still open in your list

- **What `at` counts from.** Simulated seconds from the start of the *warm-up*. Take away the bundle identity's `measuredFrom`, 1,209,600 for fourteen days.
- **Whose time `team-busy` adds.** That of every nurse who attends, each by themselves. In these set-ups the response team is intensive care's own six nurses a shift, and not two response nurses, so a day may hold up to 144 hours. Your 85.7 and 115.4 are possible, and mean
  that intensive care's nurses did little else.
- **An attendance or a stay in intensive care.** An attendance now has `Encounter.type.text` "Response team attendance". On 0.13.0 and in the older set-ups: its id begins `response-`, and it is `finished` from the start.
- **Where a nurse's words are.** `DocumentReference.content[0].attachment.data`, plain text in base64.
- **The connection closed with no response** on `POST /api/sim/work/start`: noted (41.4) and not looked into. If it comes again, the API's log from that minute would help.
