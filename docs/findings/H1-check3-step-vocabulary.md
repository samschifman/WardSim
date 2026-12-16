# H1 check 3 — the step vocabulary against an operating room

Phase H1, check 3 of `DEVELOPMENT_PLAN_PART1.md`. Written 9 December 2026. Nothing was built.

**The question.** `ARCHITECTURE.md` §16 lists as its first doubt whether the step vocabulary of §6.1
is rich enough to describe an operating room without pack code. An operating room is the hardest
unit we know of: several people, a room and a set of instruments needed at the same moment; a
booked schedule; and knock-on effects when one case runs late.

**The method.** Write a complete operating-room unit definition on paper, in the chain format
proposed for H8, using only the general vocabulary — steps, chains, demand sources, places,
equipment, bookings, documentation templates, measures, conversation entries. Wherever the
vocabulary cannot say something, name the gap. The sources are `docs/DOMAIN.md` §2–§7, the six-event
lifecycle in `builtin_handlers._build_lifecycle_events`, and the five v0.5 scenario packs, all of
which are retired in H22.

**The verdict.** **The vocabulary holds, with seven additions, and no pack code is needed.** Every
distinctive operating-room feature in `ARCHITECTURE.md` §7.1's left-hand column can be described.
But the §6.1 step table as written cannot express four things an operating room depends on, and
the booking and measure vocabularies are each missing one. All seven additions are general — a
ward, a laboratory and an emergency department each use at least three of them — so they belong in
the world layer, not in a pack. They become tasks in H8 (format) and H9–H12 (behaviour).

---

## 1. What v0.5 knows about an operating room, captured before it is deleted

`_build_lifecycle_events` is a hand-written chain of six timed events per case, all offsets fixed
from the booked start and end:

| Event | When | What it writes |
|---|---|---|
| Check-in | start − 30 min | Appointment → `arrived` |
| Wheels in | start | Encounter → `in-progress` |
| Incision | start + 10 min | Procedure → `in-progress` |
| Closure | end − 10 min (never less than 5 min after incision) | Procedure → `completed` |
| Wheels out | end + 5 min | a message only |
| Leaves recovery | end + 30 min | Encounter → `finished`, Appointment → `fulfilled` |

Three things are worth carrying over, and one is worth not carrying over:

- **The six points are the right named points** for an operating-room chain, and they match the
  milestone catalogue in `DOMAIN.md` §2. They are kept below as named points for measures.
- **The record mapping is right**: Appointment status for the booking, Encounter status for
  presence in the suite, Procedure status for the operation itself.
- **The handlers hold validation that explains itself** — room overlap (`_check_or_overlap`), a
  slot already taken, a surgical deadline. Decision 2 deliberately gives that up: the gateway now
  refuses only invalid FHIR, and the world's consequences are the agent's feedback.
- **What must not carry over: every time is an offset from the schedule.** Nothing waits for a
  person, a room or a tray. That is precisely the "delayed by N" style design rule 4 replaces.

The five scenario packs add these operating-room facts, each of which the definition below has to
be able to express:

| Pack | The operating-room fact it encodes |
|---|---|
| `knee_replacement` | A case needs a loaner instrument set that is on site and **sterile** at the start. Sterilising takes about 6.5 hours and cannot be rushed. If the set is not sterile at the booked start, the case is cancelled |
| `emergency_addon` | An urgent case arrives by request from the emergency department and needs a room that is already booked. An elective case is displaced. If the urgent case has not started by a clinical deadline, that is recorded |
| `perioperative`, `perioperative_short`, `perioperative_cascade` | A day's list of cases in several rooms; staff called in sick must be replaced by someone of the same role and specialty; a late case pushes back the cases after it |

---

## 2. The operating-room unit definition, on paper

The format is the one proposed for H8: our own, in YAML, close to BPMN's ideas (Choice 4). Names
prefixed `need:`, `service:` and `role:` come from the three shared vocabularies
(`ARCHITECTURE.md` §7.2). Parameters are named, never written as numbers. Lines marked
**`# GAP n`** use something §6.1 does not yet have; section 3 lists them.

```yaml
unit_definition: operating_suite          # content, not engine: the engine never sees this name
offers:
  - service: operative_procedure

places:
  - kind: operating_room
    states: [clean, in_use, dirty]                      # GAP 2: places with a state
    bookable: true
    staffed_hours: param:or_staffed_hours               # e.g. weekdays 07:00-17:00
  - kind: preop_bay
  - kind: suite                                         # where "on the unit" staff are

roles:
  - role: surgeon
  - role: anaesthesia_provider
  - role: circulating_nurse
  - role: scrub_person
  - role: charge_nurse
  - role: room_cleaner

equipment:
  - kind: instrument_set
    states: [sterile, in_use, used, in_reprocessing]    # GAP 2: equipment with a state
    keyed_by: need:procedure                            # which set a procedure calls for

demand:
  - source: booking            # planned cases
    books:                     # GAP 3: a booking reserves named people as well as a place
      place: operating_room
      people: [surgeon]
      duration: param:case_booked_duration             # keyed by need:procedure
    slot_ownership:            # GAP 5: slots belong to a surgeon or service, and are released
      owner: surgeon
      release_before_start: param:block_release_lead
  - source: request            # urgent cases asked for by another unit's chain
    service: operative_procedure

ordering:
  rule: urgency_then_schedule_order   # a name from the behaviour vocabulary; staff rules supply it

chains:
  - chain: surgical_case
    for: patient
    points: [checked_in, in_room, incision, closure, out_of_room]   # named points for measures

    steps:
      - step: check_in
        who: [circulating_nurse]
        where: preop_bay
        how_long: param:preop_checkin_time
        documents_as: appointment_arrived
        branches_on:                                    # the population drew this, not the chain
          need:attends:
            "no": {path: did_not_attend}
        time_limit:
          deadline: {anchor: booked_start, offset: param:late_arrival_grace}   # GAP 4
          otherwise: {path: not_ready_cancel}

      - step: instruments_ready
        with_what: [{kind: instrument_set, state: sterile}]          # GAP 2
        after: []
        how_long: zero                                  # a readiness condition, not work
        time_limit:
          deadline: {anchor: booked_start, offset: zero}             # GAP 4
          otherwise: {path: not_ready_cancel}

      - step: room_setup
        who: [scrub_person, circulating_nurse]
        where: {kind: operating_room, state: clean}                  # GAP 2
        with_what: [{kind: instrument_set, state: sterile}]
        after: [instruments_ready]
        how_long: param:room_setup_time                 # keyed by need:procedure
        holds:                                          # GAP 1: kept until released, across steps
          acquire: [place:operating_room, equipment:instrument_set,
                    role:scrub_person, role:circulating_nurse]
        sets: [{place: operating_room, state: in_use}, {equipment: instrument_set, state: in_use}]
        time_limit:
          # the room is still occupied by an earlier case: wait, but not past the staffed day
          deadline: {anchor: place_staffed_hours_end, offset: zero}  # GAP 4
          otherwise: {path: no_room_time_cancel}

      - step: wheels_in
        who: [circulating_nurse]
        after: [check_in, room_setup]
        how_long: param:transfer_to_room_time
        documents_as: encounter_in_progress
        point: in_room

      - step: sign_in_and_induction
        who: [anaesthesia_provider, circulating_nurse]
        after: [wheels_in]
        how_long: param:induction_time                  # keyed by need:procedure
        interruptible: false
        holds: {acquire: [role:anaesthesia_provider]}   # GAP 1

      - step: time_out_and_operation
        who: [surgeon, anaesthesia_provider, scrub_person, circulating_nurse]   # all at once
        who_binding: {surgeon: booked}                  # GAP 3: this surgeon, not any surgeon
        after: [sign_in_and_induction]
        how_long: param:operative_time                  # keyed by need:procedure
        interruptible: false
        documents_as: procedure_in_progress_then_completed
        points: {start: incision, finish: closure}

      - step: emergence_and_sign_out
        who: [anaesthesia_provider, circulating_nurse]
        after: [time_out_and_operation]
        how_long: param:emergence_time
        interruptible: false
        asks_for: {service: post_anaesthesia_recovery, need: placement}   # a place to recover in

      - step: wheels_out
        who: [anaesthesia_provider, circulating_nurse]
        after: [emergence_and_sign_out]
        waits_for: {placement: post_anaesthesia_recovery}     # the room stays held until a bay exists
        how_long: param:transfer_to_recovery_time
        documents_as: encounter_finished_in_suite
        point: out_of_room
        holds:
          release: [place:operating_room, equipment:instrument_set,
                    role:scrub_person, role:circulating_nurse, role:anaesthesia_provider]
        sets: [{place: operating_room, state: dirty}, {equipment: instrument_set, state: used}]
        asks_for:
          - {service: room_turnover}                 # starts the turnover chain below
          - {service: instrument_reprocessing}       # starts a chain in another unit

    paths:
      did_not_attend:
        documents_as: appointment_noshow
        releases_booking: true
      not_ready_cancel:
        documents_as: appointment_cancelled
        releases_booking: true
        asks_for: {service: operative_procedure, as: rebooking}   # the case is booked again
      no_room_time_cancel:
        documents_as: appointment_cancelled
        releases_booking: true
        asks_for: {service: operative_procedure, as: rebooking}

  - chain: room_turnover
    for: place                                        # GAP 6: a chain running for a place
    offers: {service: room_turnover}
    steps:
      - step: clean_room
        who: [room_cleaner]
        where: {kind: operating_room, state: dirty}
        how_long: param:room_clean_time               # longer when need:isolation is set
        sets: [{place: operating_room, state: clean}]

measures:
  - count: {point: checked_in}
  - count: {path: not_ready_cancel}
  - count: {path: no_room_time_cancel}
  - duration: {from: in_room, to: out_of_room}
  - duration: {from: booked_start, to: in_room}                       # needs a booked time as a point
  - duration: {from: booked_start, to: in_room, where: first_of_day_in_place}   # GAP 7
  - gap_between_uses: {place: operating_room, from: out_of_room, to: in_room}   # GAP 7: turnover
  - occupancy: {place: operating_room}
  - count_by_hour: {point: in_room}

conversation:
  - ask: availability
    of: [surgeon, anaesthesia_provider, circulating_nurse, scrub_person]
  - ask: fact
    about: {equipment: instrument_set, field: state}        # "is the set sterile?"
  - ask: fact
    about: {place: operating_room, field: state}            # "is the room clean?"
  - ask: sign_off
    of: charge_nurse
    for: release_booking                                    # "can this slot be released?"
  - ask: check
    of: charge_nurse
    for: case_readiness
```

Instrument reprocessing is **another unit** — a sterile-processing department, with staff and
queues and no beds — whose chain runs for a piece of equipment: receive, decontaminate, sterilise
(a long, uninterruptible step whose duration is a parameter of about 6.5 hours), release. A loaner
set that arrives late simply enters that chain late. Delivery by the vendor is a **stand-in**
declared by the hospital package, with a drawn time, marked not addressable. Nothing about either
needs new vocabulary beyond gaps 2 and 6.

---

## 3. The gaps, and the addition proposed for each

| # | What an operating room needs | Why §6.1 as written cannot say it | Addition | Who else uses it |
|---|---|---|---|---|
| 1 | The room, the instrument set and the team stay with the patient from set-up to wheels-out, across eight steps | A step lists what it needs for itself. Between two steps everything is released, so another case could take the surgeon after the incision | **Holds.** A step may *acquire* places, equipment and people into a hold that later steps use, and a later step *releases* them. In BPMN terms, a sub-process with a resource scope | A ward bed held for a whole stay; an emergency bay; a porter with one patient for a whole transfer |
| 2 | A room must be clean and a set must be sterile; using them makes them dirty and used | Places have a kind and a capacity; equipment has a kind and a true state, but a step cannot require a state or change one | **State on places and equipment**: a step may require a state ("where: operating room, clean") and may set one when it finishes | "Is this bed clean?" — the example the architecture itself gives; a pump that needs cleaning between patients |
| 3 | A booked case needs *its* surgeon, not any surgeon | "Who" names a role | **Booking-bound people.** A booking may reserve named people; a step tied to the booking may say a role is filled by the booked person | A clinic appointment with a named clinician; a named consultant's sign-off |
| 4 | "Not sterile by the booked start: cancel." "Room still busy: wait, but not past the end of the staffed day." | A time limit is "a deadline", with no statement of what it is measured from | **Deadline anchors**: from when the step became ready (the default), from the booking's start, from a time of day, or from the end of a place's staffed hours — each plus an offset parameter | Discharge cut-off (a time of day); leaving without being seen (from ready); a slot missed (from booked start) |
| 5 | Blocks of room time belong to a surgeon or service and are released for others at a set lead time | Booking is "places and people can have bookable time" | **Slot ownership and release** in the booking capability: a slot may have an owner, and a time before which only the owner may book it | Clinic sessions held for a specialty; reserved beds |
| 6 | Cleaning a room is work done *to a room*, started by a case finishing | A case is "one chain running for one patient or one piece of equipment" | **A chain may run for a place** as well | Bed cleaning after discharge — the last step of the architecture's own discharge illustration |
| 7 | Turnover is the gap between one case leaving a room and the next entering it. On-time starts concern only the first case of the day in each room | The five measure forms are all about one case or one place at a time, with no filter | **Two measure additions**: the gap between successive uses of a place; and a filter on a measure (first of the day in a place; by a patient need) | Bed turnaround; time between appointments in a clinic room; any measure split by acuity |

Two further things were examined and need **no** addition:

- **An urgent case displacing a booked one.** It does not need pre-emption. The urgent case enters
  the room's queue by request; the ordering rule puts it ahead; the displaced case waits, and if the
  staffed day ends first its own time limit cancels and rebooks it. Who decides is a staff rule for
  the charge nurse, and an agent can decide instead by changing the booking. The v0.5 "surgical
  deadline" becomes a recorded time on the urgent case, compared with nothing.
- **One anaesthesiologist directing several rooms.** Model the provider in the room as the person
  each step needs, and the directing anaesthesiologist as a role needed only at induction and
  emergence. People stay one-task-at-a-time.

One thing is **left open and logged as an assumption**: what happens to a person held in a case when
their shift ends. The answer taken is the simplest: the hold keeps them until it is released, and
the overrun past the end of the shift is recorded. Relief by another person of the same role at a
step boundary is a later refinement of holds, not a new mechanism.

---

## 4. The seven distinctive features, checked off

From `ARCHITECTURE.md` §7.1's left-hand column:

| What makes a unit distinctive | Expressed for the operating room by | Needs an addition? |
|---|---|---|
| How work arrives | `demand`: booking and request | Gap 5 for block ownership |
| What the work is | The `surgical_case` chain | No |
| What a step needs all at once | `time_out_and_operation`: four roles, the room and the set together | Gaps 1, 2, 3 |
| Who goes first | `ordering: urgency_then_schedule_order` | No |
| What happens when the wait is too long | Three time limits with three alternative paths | Gap 4 |
| Where patients stay | `places`, and the wait for a recovery bay before wheels-out | Gap 1 |
| What gets written down | `documents_as` on each step and path | No |
| What is counted | `measures` | Gap 7 |
| What staff can be asked | `conversation` | No |

## 5. What this changes downstream

- **H8** — the chain format includes holds, state requirements and state changes, booking-bound
  people, deadline anchors, chains for places, slot ownership, and the two measure additions.
- **H9** — the work module implements holds and deadline anchors; the step state machine is
  unchanged.
- **H10** — places and equipment carry a state as well as a kind.
- **H12** — booking carries reserved people and slot ownership.
- **H16** — measures gain the gap-between-uses form and filters.
- **`ARCHITECTURE.md` §6.1, §6.2, §6.6 and §12** are updated to describe these when they are built.
- **Nothing is named as pack code.**
