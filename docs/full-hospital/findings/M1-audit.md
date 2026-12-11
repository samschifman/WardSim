# M1 — The audit: what the engine does today for each capability of part 2.5

Written 11 December 2026 at `93dbe0e` (part 2 and R1–R3 built). For each capability G1–G15 of
`DEVELOPMENT_PLAN_PART2_5.md` §4: what the engine and the loader do, with file and line, and what
is missing. Line numbers are of `engine/wardsim_world/wardsim_world/world.py` unless another file
is named. Where the audit says something exists, a test in
`engine/wardsim_world/tests/test_audit_m1.py` or an older test shows it working on an invented
hospital; where it says something is missing, it was tried there first.

**Summary.** Part 2 reaches further than the stories suggest in five places (two people at once,
a qualification on a step, a wait on another service, steps allowed on given days, a message that
waits for someone off shift). Nothing exists for G8 (intentions), G10 (recurring dues), G12 (a
changing condition) or G13 (a called-for response). Everything else is partly there.

| # | Today | Missing | Phase |
|---|---|---|---|
| G1 | Partly | Responsibility by service across units; a stretch with no acting owner; placement off service | M3 |
| G2 | **Yes**, within one unit | Satisfying a rule by someone from outside the unit (the patient's team) | M3 |
| G3 | Partly | Ownership, source and "waited on" as things an ordering can see; put off or declined | M4 |
| G4 | Partly | A fact with three moments; per-person knowledge of a patient fact; a step waiting on it | M5 |
| G5 | Partly | Outside parties with hours; documents as things; several services in one wait | M6 |
| G6 | Partly | Out-of-date belief about who is responsible; loss at handover; sent to two | M5 |
| G7 | Partly | Conditions on a slot checked when it comes; a slot lost for a cause | M7 |
| G8 | No | All of it | M6 |
| G9 | Partly | Timetables; windows relative to another event; what happens when two are not both free | M7 |
| G10 | No | All of it | M8 |
| G11 | Partly | Holding until reviewed; a record of location that is wrong; things that travel | M8 |
| G12 | No | All of it | M9 |
| G13 | No | All of it | M9 |
| G14 | Partly | Shifts and opening hours by weekday; a reduced day; cover that does not know the patients | M10 |
| G15 | Partly | Reading cost; load; read and not acted on; direct contact | M11 |

---

## G1 — Responsibility apart from location

**Exists.**
- Caseloads (H31): a unit's `caseload` names a role, a limit and the kinds of place whose
  occupants need someone (`schema.py` `Caseload`). `_restaff` (2583) asks the `shortfall`
  plug-in who is responsible for whom, and `Case.carers` records it; `_may_do` (2507) lets only
  the responsible person fill that role for the case.
- Moving staff (H32): `move_staff` (2692) moves a person to another unit with travel time,
  `may_work_in` limits where; the person's `unit` is changed, so they work only there.
- Wards take only their own service: a `Demand.only_if` on a need (`_takes`, 1673).
- Travel times between units (`_travel`, 1698).

**Missing.**
- A person belongs to exactly one unit at a time (`Person.unit`), and `_start_attended` (772)
  looks only at ready steps of that unit. Nobody can hold patients in several units, travel to
  them and do "their" steps there.
- A case's carers are only ever people of the case's own unit (`_restaff` assigns from
  `_carers_available(unit, …)`, 2456).
- No notion of a patient's *responsible service* apart from the unit they lie in, and so no
  "placed off service". Placement goes to the less busy of the units that take the patient
  (`_choose_unit`, 1681); a patient for whom none takes them waits.
- No stretch "admitted, nobody yet managing": responsibility starts when a caseload place is
  taken.

## G2 — A unit's own rule about who may do a step

**Exists.** `Step.requires` (role → qualifications, H31): `_may_do` (2507) refuses a person who
lacks them; `_person_for` (1021) and `_note_unqualified` (2546) log
`waiting_for why=qualification` with the role and what is needed. Qualifications are held per
person from `role_qualifications` and `UnitInstance.qualified` (`build`, 354–374).
`needs_sign_off` (H39) holds a step until someone the unit's conversation catalogue names has said
yes (`_try_start`, 910). Tests: `test_caseload.py` (qualifications).

**Missing.** Only staff of the case's unit are considered (`_person_for`, 1036). A rule "the
patient's own team may satisfy this" or "only the host unit's clinicians may" cannot be said,
because the patient's team (G1) does not exist.

## G3 — Whose work comes first

**Exists.** An ordering rule per unit or per step (`UnitDefinition.ordering`, `Step.ordering`),
supplied by the `staff_rules` plug-in: `first_come`, `urgency_first`, `schedule_order`,
`urgency_then_schedule_order` (`defaults.py` `FirstComeByRole.choose`). `ReadyStep` carries
`ready_since`, `urgency`, `booked_start`, `record_ready` (`interfaces.py`). Service units answer
requests through their chains and the same ordering.

**Missing.** `ReadyStep` says nothing of whose patient the work is for relative to the chooser,
where the request came from, or whether anyone waits on the step. No rule may put work off or
decline it with a reason sent back. A service unit's queue cannot prefer one source over another.

## G4 — What is so, what is recorded, who knows

**Exists.** The truth and the record are separate (ARCHITECTURE §5). The documentation plug-in
may write late, wrongly or never (H24, H38; `defaults.py` `WrittenLate`, `ImperfectRecord`).
`record_says` (226) lets `heeds_record` staff pass over work the record does not show as ready,
logged `passed_over_on_record` (842). `noticed` (2858) logs the first look at ready work.
`Person.knowledge` holds first-hand facts for the conversation plug-in (`conversation_view`,
2127).

**Missing.** A *fact about a patient* (readiness, a result, a finding) as a thing that becomes
true at one moment, is recorded at another, and is known by each person separately. No step can
wait until a named role knows something. Per-person knowledge of patient facts does not exist
(`Person.knowledge` is about places and devices of the person's unit, read from the truth).

## G5 — Several things needed to finish; outside parties; documents

**Exists.** `Step.after` (several earlier steps); `asks_for` (several services);
`waits_for` (one service: every request of it for the subject must be done, `_placement_answered`,
2198). A step can therefore wait for several services by chaining steps, one `waits_for` each.
Stand-ins answer a service after a drawn time with nothing behind them (`request_service`, 1633).
Tested: `test_audit_m1.py::test_g5_…`.

**Missing.** One step waiting for several services at once (`waits_for` takes one). Outside
parties with their own hours: a stand-in answers at any hour after its delay. A document as a
thing that is started, completed by a role, and received or not.

## G6 — Work addressed to someone not there; work passed on

**Exists.** Agent messages go to a named person's inbox (`deliver_message`, 1973); someone off
shift gets to it when they are back (`_schedule_reply`, 2025; `_on_shift`, 456). Tested:
`test_audit_m1.py::test_g6_…`. Handover at a change of shift takes time per patient
(`_on_handover`, 2912) and passes responsibility when it ends.

**Missing.** The world never addresses work to a person: requests go to units. No belief about
who is responsible that can be out of date. Handover passes everything: nothing can be lost, and
no handover happens when a patient moves units or a step changes hands. Work sent to several
people does not exist.

## G7 — A booked slot with conditions

**Exists.** Bookings (H43): sessions filled a day ahead, punctuality, no-shows and cancellations
drawn from shares at booking time (`_book_one`, 3429); a step may not start before its booking
(`not_before`, `_allowed_now`, 713); slot ownership and release.

**Missing.** Nothing is checked when a slot comes: a booking is never lost because something it
needed was not ready. Cancellation is drawn, not caused.

## G8 — A loop opened and perhaps never closed

**Missing, all of it.** Every request made is answered and worked (`request_service`, 1599).
Nothing can be intended without being asked, and nothing can be open with no owner.

## G9 — Two things in step

**Exists.** `who` with several roles: the step starts only when a person of every role is free
at the same moment (`_try_start`, 914–920). Tested: `test_audit_m1.py::test_g9_…`.
`when_allowed` limits a step to stated days and hours (`_allowed_now`, 713).

**Missing.** Named recurring times (rounds, deliveries) as things; a window relative to another
event or step; what happens when the second person does not come within a time (today the step
waits for ever).

## G10 — Dues that lapse

**Missing, all of it.** Steps are one-off. Time limits and consequences exist for a wait
(`_arm_deadline`, 593; `_on_wait`, 655) but nothing recurs on a patient, and nothing lapses
without an event.

## G11 — In force until ended; not where recorded; things that travel

**Exists.** `holds` keeps a place, device or person across steps until a step releases it
(`_on_finish`, 1318–1346). Device location (H34): `Equipment.location`; lending and fetch time
(`_borrow`, 1101); `finds` makes a need known only when a step is done (H27).

**Missing.** A hold ends at a step the chain names, with no one deciding: nothing stays in force
until a role reviews it. A device's recorded location is always the true one. Nothing travels
with a patient between units.

## G12 — A condition that changes

**Missing, all of it.** Acuity is drawn at arrival and fixed (`admit`, 2252); the consequences
plug-in may change needs only at level B, which no default does (`_on_wait`, 686).

## G13 — A signal that may not be answered

**Missing, all of it.** A step's `asks_for` always asks.

## G14 — Hours and cover by day and night

**Exists.** Demand has weekday and hour curves; `when_allowed` and booking sessions take days of
the week (`Value.days`; tested: `test_audit_m1.py::test_g14_…`); `staffed_hours` on a place kind.

**Missing.** A shift has a start and an end, the same every day (`schema.py` `Shift`). No reduced
day; no cover that holds patients it does not know.

## G15 — A message costs the one who gets it

**Exists.** A message may interrupt the step in hand (`_maybe_interrupt`, 2008, with the
`interrupting` response plug-in). `human_limits` stretches interruptible steps by a background
rate of interruptions (`defaults.py` `HumanLimits.time_taken`).

**Missing.** Reading takes no time; there is no per-person load; a message is always acted on;
there is no direct contact distinct from a message; the world's own requests are not messages.

---

## What the plan's §4 "Today" column gets wrong

- **G2**: says the rule "needs staff who are not the patient's team". True, but the qualification
  rule itself works today and logs what it waits for; only the team is missing.
- **G5**: a wait on another service exists (`waits_for`), for one service per step.
- **G9**: `who` with several roles already waits for both at once.
- **G14**: steps and booking sessions already take days of the week; only shifts and units do not.

The column has been corrected in the plan.

## Infrastructure M1 added for the phases that follow

- `quiet` fields (`wardsim_kernel/truth.py`): a field added to an entity is not written while it
  holds its default, so a run that does not use a new capability serialises as before.
- `content/tests/test_runs_unchanged.py`: digests of eight shipped runs (two days each), taken at
  `93dbe0e`; a phase that moves one fails.
- The harness (`wardsim_world/harness.py`): `trial`, `occurrences`, `gaps`, `unclosed`.
- The neutrality scan (`engine/wardsim_content/tests/test_content.py`) also refuses the words of
  the stories (`SCENARIO_WORDS`).
