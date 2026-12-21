# The viewer: design

**Status: built (H45–H59, 11 December 2026).** Written 10 December 2026 and built to in part 2 of
the plan; `PROGRESS.md` has each phase. What was built differs from the proposal in these ways:

- **Keyframes every six simulated hours, not every hour** (§7.2): a key is the size of the
  hospital, and hourly keys would outweigh the log. A seek reads one key and up to six chunks —
  81 ms median on four weeks.
- **The index holds more than §7.2 lists**: the layout and the measures as they were, every
  disruption, each overview strip as the engine resolved it, and `behind` — places whose record
  says other than the truth — for the record-behind strip. A record write carries the patient it
  is about, so a chart is found through the lookups.
- **The table (§4.2) is six lists** — Patients, Staff, Equipment, Requests, Agents and Activity — with
  search, filters, sorting and pages, rather than one table with tabs.
- **Live trusts the stream only for the open hour** (§7.4): the observer stream drops entries at
  full speed (found in H56), so closed hours come from the partial index on disk.
- **A record graph past 40 nodes labels only the patient** (§4.7), with a key of types: labels on
  hundreds of nodes overlap however the layout is tuned.
- **Night on the timeline** is 20:00 to 06:00 by the run's clock, not the hospital's shifts, which
  the bundle does not carry.
- **Left as designed but not built:** frame-exact video capture (§9 says a later phase); slides of
  tokens between places (§4.1, "movement"); change highlights that fade (§4.1); heat colours at
  high speed (§4.1) — the board stays at counts and tokens at every speed.

**Since 0.10.1 (21 December 2026; decisions 433–442):**

- **One frame for every page** (§3's header): WardSim, Runs, Record, what the page is as a trail,
  and the clock. The viewer's header is that bar; View, Lens and Size are its second row, on one
  line at 1024 wide. Embedding draws none of it. A dead address and a run that is not there each
  lead to the run list.
- **The Record pages (`/ehr`) are in this design's look**, with its tokens, list table, pills and
  banner, no longer a second application. They read the record server now; the record view inside
  the viewer (§4.7) reads the run at the playhead. The panel links to the first only when the
  record server holds the run being watched.
- **A patient's clinical state is shown** (§4.4's patient panel; §4.1's tokens): the latest
  readings and score, episodes under the Truth lens, calls and reviews; a mark on the disc at or
  past the ward's review total. A score is shaded by the hospital's own rule from the run's layout
  — the one place colour says more than "selected" or "differs" (decision 436).
- **A patient's story** is the first section of the patient record view (§4.7): a timeline of
  their score, notes, Tasks with who wrote them, attendances and (Truth lens) episodes, with the
  same in words, so a clip and an embedded viewer read it.
- **The run list** says when each run was made, how long it is and how it ended; the operator's
  controls are two groups, the second only while a run is held.

Changes this design needs outside the UI — in the engine, the content and the API — are tracked
in [`CHANGES_NEEDED.md`](./CHANGES_NEEDED.md), with everything else found along the way.

The viewer is a screen for watching a run of the simulator: live, or afterwards like a video. This
document says what it should show, how, and why; what the research says about each choice; what
has to change outside the UI to make it possible; and what is still Sam's to decide (§12).

---

## 1. What it is for, and what it is not

**Three uses, in order of importance.**

1. **Checking the model.** When a new unit is written as content, watch it run and see whether it
   behaves like the thing it describes. Today that means reading measures and log entries.
2. **Showing what happened.** Run a simulation overnight; next day scroll through it, find the
   moments that matter, and record pieces for a demo.
3. **Watching a run live**, as an operator, in place of today's event list.

**What it is not.**

- **Not the agents' UI, and not the judge's.** Both stay external. The viewer shows what an agent
  *did to the world* — which the simulator already records — and offers a small contract so an
  external UI can stay in step with it (§8). It never shows what an agent was thinking.
- **Not a scoreboard.** It shows what happened and neutral measures. It compares nothing with a
  target.
- **Not something agents can use to see the truth.** The full view needs the observer role.
- **Not evidence.** An animation of one run is one run (§2.2).

---

## 2. What the research says

Three pieces of research were done for this proposal: how real hospitals display operational
state; how simulation and replay tools work; and how Rookery wraps WardSim's UI today. Sources
are listed in §14 with a note on how well each was verified. The findings that shaped the design:

### 2.1 Hospitals show state as tables, glanced at from a distance

- **Every emergency-department board studied is a matrix with one row per patient**: room, triage
  level as the dominant colour, assigned nurse and physician, test status, next destination,
  length of stay (Aronsky 2008; Hertzum & Simonsen 2015). Where a floor plan exists — Epic's
  "Floor View" — it is an alternate view of the same data, not the main one.
- **Patients present, patients expected and the waiting room are separate panels**, each with a
  count and an average wait in its header.
- **Boards are glanced at, not read.** Clinicians look in passing to see "whether everything was
  in hand or something was out of the ordinary", and get detail elsewhere.
- **A bed is a small state machine, not a yes-or-no**: occupied, dirty, cleaning, clean, blocked,
  held, closed.
- **Real location systems are accurate to the room or the zone, not the metre** (Okoniewska 2012:
  errors of two metres in a corridor two and a half metres wide). What they detect reliably is
  entering and leaving.
- **No study compares a map view with a list view.** The case for a schematic over a floor plan
  is inference from the above, not evidence.
- **The record being wrong is documented, and no real board can show it.** Electronic board
  entries were inaccurate 12–13% of the time at two sites (Patterson 2010). "The board says empty;
  the room is not ready" was held in the coordinating nurse's head (Hertzum & Simonsen 2015).
- **Displays do not improve flow by themselves.** The one controlled evaluation of a hospital
  command centre (Bradford; Mebrahtu 2023) found no meaningful improvement.

### 2.2 Simulation tools: animation persuades; it does not prove

- Every mature tool has **two clocks**: time in proportion to the wall clock ("N simulated minutes
  a second"), and one step per event.
- The literature is consistent that **animation builds credibility, which is not validity**. A
  model may convince because it looks right while its assumptions are wrong. The best-documented
  risk is a viewer drawing conclusions about the system from **one run**.
- The standard remedy is to put **statistics beside the animation** — the animation for
  communication and face validation, the numbers as the evidence — and to keep decoration out.
- For analysis, **animation is the least effective form**; static views of the same data — traces,
  small multiples — are faster and more accurate. Animation wins for presentation (Robertson 2008).
  It helps most when the viewer controls time: stop, step, change speed (Tversky 2002).

### 2.3 Replay tools all work the same way

- **Periodic snapshots plus the changes between them.** To seek, load the snapshot before the
  target and apply changes forward (rrweb, rr, game replays).
- **The same handful of controls recurs**: play and pause, discrete speeds, a scrub bar, step by
  one event, jump to a time, loop a range, follow one thing, pause at a marked moment.
- **A long timeline is summarised by an overview strip** — event density and key measures — which
  is brushed to drive the detail view, with marker lanes and next/previous search (Chrome's
  performance panel, Perfetto, Rerun).
- **Stretches where nothing happens are skipped**, and the cut is shown (Rerun, rrweb).
- **At high speed, tools stop drawing individual tokens** and show counts and heat instead.
- **Rerun offers more than one time axis** for the same recording — sequence number or timestamp.

### 2.4 Rookery's wrapping is thinner than "wraps the UI" suggests

Read from Rookery's code at `31d5b41`:

- It is **a plain iframe in a tab**, pointed at the WardSim UI's root address. The two UIs do not
  communicate at all. Its documents describe a side-by-side layout the code never delivered.
- **There is no shared simulated time and no shared run id.** Rookery's traces are stamped with
  wall-clock time only. Because its bridge changes the simulator's speed mid-run, wall time cannot
  be mapped back to simulated time afterwards.
- **There is no link from an agent's action to the simulator events it caused.** That gap produced
  a real defect: an agent's own reschedule came back to it as a new disruption.
- Everything it calls on WardSim — MCP, the command catalogue, scenarios — was retired in H22.

So the wrapping approach is sound, but for replay it needs things from the viewer that an iframe
alone does not give (§8).

---

## 3. Principles

1. **The picture is a pure function of the playhead.** Given a run and a moment, the screen is
   fully determined — no state that depends on how the viewer got there. This one rule gives
   scrubbing, rewinding, deep links to a moment, and frame-exact video export.
2. **Replay first; live is replay at the head.** One viewer, fed by a finished run's bundle or by
   a run still growing.
3. **The viewer names no kind of unit.** Like the engine, it knows steps, places, people, cases and
   requests. What a unit looks like comes from the hospital package.
4. **Schematic, at the resolution the model has.** The simulator knows which place someone is in,
   not a path. Tokens sit in places and move between them as events. Nothing is drawn at a
   precision the model does not have.
5. **Table and board are two views of one state.** The table is the proven form; the board is
   what makes a demo legible. Neither is primary.
6. **Numbers beside the picture, always.** And the run and its seed named on screen: this is one
   run.
7. **Design for the glance.** Anything out of the ordinary should be visible without reading.
   Detail is on demand.
8. **Show what only a simulator can: the record against the truth.**
9. **Agents and judges stay outside.** The viewer offers them a clock to follow and a place to
   pin their own moments, and stores nothing of theirs.

---

## 4. The screen

```
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ WardSim   run ed-two-weeks · seed 7 · ONE RUN        Tue 2 Mar 2027 14:05   ▶ 10 min/s    │
│           Lens: [ Truth | Record | Difference ]      View: [ Board | Table ]              │
├───────────────────────────────────────────────────────────────┬──────────────────────────┤
│ UNIT ed-1                           occupied 19/24 · waiting 7 │ INSPECTOR                │
│ ┌ waiting ───────────┐ ┌ places ─────────────────────────────┐ │ patient …/arrivals/412   │
│ │ for triage    ②③  │ │ triage-room   [③][ ]                │ │ acuity 3 · 2h 10m here   │
│ │ for a bay  ②③③④④ │ │ treatment-bay [②][③][③][④][ ][ ]…   │ │ ▁▁██▁▁▁███▁▁▁▁▁▁███     │
│ │ oldest 1h 42m      │ │               [③][②][①][③][③][ ]…   │ │ wait · work · wait …     │
│ └────────────────────┘ └─────────────────────────────────────┘ │ holding treatment-bay-7  │
│ ┌ staff ─────────────────────┐ ┌ asked of others ───────────┐  │ waiting on: imaging-ct   │
│ │ nurse ●●●●●○○○  physician ●●○│ │ imaging-ct 3 · oldest 48m │  │ record says: triaged ≠   │
│ └────────────────────────────┘ │ bed placement 4 · oldest 2h│  ├──────────────────────────┤
│                                 └────────────────────────────┘  │ ACTIVITY at the playhead │
│ (further units as further panels)                               │ 14:05 bay-7 freed        │
│                                                                 │ 14:04 agent-7 placed 412 │
├───────────────────────────────────────────────────────────────┴──────────────────────────┤
│ ⏮ ◀ ▶ ⏭   0.5× 1× 2× … ⏩     step ·  next ▸ [arrival ▾]   loop ⟲   ★ bookmark   ⏺ clip  │
│ arrivals   ▂▃▅▇▇▆▅▃▂▁▁▂▃▅▇▇▆▅▃▂▁▁▂▃▅▇▇▆▅▃▂                                                │
│ occupancy  ▃▄▆███▇▅▄▃▂▃▄▆███▇▅▄▃▂▃▄▆███▇▅▄                                                │
│ waiting    ▁▁▂▅▇▅▂▁▁▁▁▁▂▅▇▅▂▁▁▁▁▁▂▅▇▅▂▁▁▁                                                 │
│ record behind ·  ·· · ···  ·   ·  ··                                                     │
│ agents     ▏ ▏▏  ▏   ▏▏▏ ▏                         external markers  ◆   ◆      ◆         │
│ ├────────────────────────────█───────────────────────────────────────────────────────┤   │
│ Mon 1 Mar                    ▲ playhead                                       Sun 14 Mar │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

Four regions: a header that says what is being watched; the main view (board or table); a side
column for detail on demand; and the timeline, which is the control surface.

### 4.1 The board

One panel for each unit, laid out as content says (§6). Within a panel, four blocks — the same
four for any kind of unit:

| Block | Shows | Why |
|---|---|---|
| **Waiting** | Subjects whose next step is ready and not started, grouped by what they are waiting for (a named step, or a place of a kind). A count, and the age of the oldest | The hospital literature: a separate waiting panel with count and wait in the header |
| **Places** | One cell for each place, grouped by kind. Empty, or holding a token. A place with states shows its state | A bed is a state machine; cells are the "bed board" |
| **Staff** | One dot for each person on shift, by role: free, busy, absent. Off shift is not drawn | Who is available is the question the board answers at a glance |
| **Asked of others** | For each service this unit has asked for: how many requests are outstanding and the age of the oldest. Marked if the service is a stand-in | This is where boarding shows: "bed placement 4 · oldest 2h" |

**Size.** A place is a small fixed cell, not a share of the panel's width, and steps down in size
as a unit has more places or the screen holds more units. Four units fit on one screen in the
mock-up; a unit's panel grows downward, and the board scrolls, before cells get too small to read.

**Tokens.** A patient is a token carrying their acuity as a numeral *and* a colour (colour is never
the only signal). A token sits in the place its case holds; if it holds none, in the waiting block.
A small mark on a token shows it is waiting on something outside the unit.

**Movement.** When a token changes place it slides there — briefly, and only at slow speeds. The
slide is drawn from the event, not from a path the model does not have.

**Change that survives inattention.** A cell or token that has just changed is highlighted, and
the highlight fades over a few simulated minutes. After a jump along the timeline, everything
that differs from before the jump is highlighted once.

**At high speed** tokens are replaced by counts and a heat colour per block, and the header says
so. Individual tokens at four simulated hours a second are noise.

### 4.2 The table

The same state as one row per patient, the form every real board uses: place, acuity, stage (the
last named point reached), time in the unit, what they are waiting for, requests outstanding,
who is with them. Sortable and filterable. Rows that have just changed are highlighted as on the
board. A second table lists places; a third, staff.

### 4.3 The lens: truth, record, difference

The switch only a simulator can offer.

| Lens | The board and table are drawn from | Who may see it |
|---|---|---|
| **Truth** | What is true in the world | Operator, observer |
| **Record** | What the record says: `Location` status and state, each `Encounter`'s status and location, `PractitionerRole` | Anyone — it is what agents see |
| **Difference** | Truth, with every cell and token where the record says otherwise marked, and what the record says shown beside it | Operator, observer |

The timeline carries a strip, **record behind**, marking when and for how long the record lagged.
Under the Record lens, things the record does not hold — whether a member of staff is busy, what
a patient will need — are simply absent, which is the point.

**Every view, panel and record page under each lens (H53).** Decided before building, and built
to it. Under **Record**, nothing on screen is read from the truth: a test draws each view from a
state whose truth has been emptied and finds it unchanged. Whenever the lens is not Truth, a line
across the top of the stage says which lens is on.

| Thing | Truth | Record | Where they differ |
|---|---|---|---|
| **Board: places** | Each place's status, state and who holds it | Each `Location` under the unit: its kind (`type`), `operationalStatus` (O held, U free, C not staffed) and state extension; who is in it is the patient of the in-progress `Encounter` whose `location` names it | Truth, with each place marked where its `Location` says another status, and a count of them |
| **Board: waiting, held elsewhere** | Ready steps; reservations | Patients whose in-progress `Encounter` names the unit and no place in it. Held elsewhere is not in the record: absent | Truth |
| **Board: staff** | Each person on shift: free, busy, absent | Each `PractitionerRole` at the unit: active or not (absent). Busy is not in the record: every active role is drawn as free | Truth, with a mark on each person the record shows absent who is not, or the reverse |
| **Board: equipment** | Each device: status, where | Each `Device` owned by the unit (owning-unit): `status` active or inactive, `location` | Truth, with a mark where the `Device` says otherwise |
| **Board: requests** | Requests outstanding | `ServiceRequest` and `Task` in the record not completed | Truth |
| **Hospital line** | Counts from the truth | Patients with an open encounter; places U; roles not active | Truth |
| **Patients list** | Patients in the building | Open encounters: patient (name from `Patient`), status, location, class | Truth, with a column for where the record has them |
| **Staff list** | Everyone, from the truth | `PractitionerRole`s: code, location, active, available time | Truth |
| **Equipment list** | Devices from the truth | `Device`s: type, status, location | Truth |
| **Requests list** | Requests in memory | `ServiceRequest`s and `Task`s | Truth |
| **Activity list** | The log up to the playhead | Writes to the record, with the resource written | The log |
| **Agents list** | Agents' writes | The same: agents' writes are in the record | The same |
| **Detail panel** | The thing as it is, with what the record says of it | The thing's record resource, read as a resource; for a patient, their open encounter | As Truth; "the record says" is shown and marked where it differs |
| **Patient record page** | The record — the same under every lens | The same | The same |
| **Staff, device record pages** | Every section | Only "In the record" | Every section |
| **Unit record page** | Every section | Only its `Location` | Every section |
| **Timeline: record behind** | The strip | The strip | The strip |

The **record-behind strip** counts, every five minutes, the places whose `Location` says other
than the truth — late, wrong or not yet written — computed by the index builder, so it costs a
viewer nothing.

### 4.4 The detail panel

**One rule: the side column shows whatever is selected, of whatever kind, wherever it was
selected** — on the board, in a table, in the activity list, in a patient's record. It never
substitutes the patient for the thing that was clicked. From each kind there is a way on to the
people and places involved, so any selection can be followed to any other.

| Selected | The panel shows | Ways on |
|---|---|---|
| **A place** | Its unit; its state and for how long; what the record says of it and whether that differs; who is here, in brief; staff with them; equipment here; the place's whole run as a strip | The patient; their record; each member of staff |
| **A patient** | Triage level and why they came; stage; where they are; what they are waiting on; who is with them; their whole visit as a strip, waiting and work drawn differently (the LifeLines form, Plaisant 1996); what they need; **their activity up to the playhead** | The place; each member of staff; each event; their record |
| **A member of staff** | The present, briefly: their designator, role and unit; what they are doing now and with whom; their shift and when it ends or next begins; messages waiting; their run as a strip — off, free, busy, absent; their last few tasks | The patient they are with; **their record** (§4.7a), which holds everything else |
| **A shift, a task, a qualification** — selected in a staff record | The item: when, how long, how busy, with which patient | The person; the patient; the moment |
| **An event** | What happened, in words; when, and how far from the playhead; its kind and where it came from — the world, a member of staff answering, a write from outside; what came before and after for the same patient | The patient; the place; the person; **move the playhead to it** |
| **A resource in the record** | Its fields, readably; what it refers to and what refers to it; each time it was written and what changed; the JSON; the address an agent reads it at | Each resource it refers to; the moment of each write; the patient |
| **A request**, **a piece of equipment**, **a disruption** | Not in the mock-up. Who asked and who answered and how long it took; where an item has been; what a disruption changed | — |

**A trail across the top of the panel says how it got to what it shows**, and is the way back:
*ECG machine M1 › In use › Patient 14*. Following a link inside the panel adds a crumb. Selecting
a row on a record page starts the trail at that record's subject. Selecting anything on the
board or in a table starts again with no trail. Each crumb returns the panel to that thing. This
replaces a "details" button on each record page, which did nothing until something else had been
selected.

The clinical summary — counts of resources by type — is **not** here. It belongs to the record
view (§4.7), where the counts do work as filters. The panel's job is the thing selected.

**Staff have a designator.** A person is shown as their role and a short code — *Nurse D4*: the
fourth nurse of the day shift — on the board's tooltips, in every table and wherever they are
named. It is derived from what the engine has. Content could give people names instead; that is
a content change (`CHANGES_NEEDED.md` §1.7).

### 4.5 The activity view

A view of its own, beside Board, Patients and Staff, and reached by a button on the hospital's
status line that says how much has happened in the last hour.

It is a table: when, what kind, what happened, which patient. Everything up to the playhead,
newest first, with a search box, a filter by kind — arrival, move, departure, left unseen, staff
reply, agent action — and pages.

**Selecting a row selects the event and nothing else.** It does not move the playhead: in the
second mock-up it did, the list redrew under the pointer, and the panel showed the patient, not
the event — which was confusing on both counts. The event's detail offers "Move the playhead to
this moment" as a deliberate act. Where one thing caused another — the log records it — the
link belongs in the event's detail.

A patient's own activity is in the patient's detail; a person's is in theirs.

### 4.6 One unit at a time

Each unit's panel has an **Expand** control. Expanded, it is the only unit shown, and it is laid
out differently, because it has the room: it becomes **the unit's own tracking board** — the form
real units use (§2.1).

| Region | Shows |
|---|---|
| **A row for each place** | The place, its state, who is in it, what stage they are at, what they are waiting on, who is with them, and any equipment with them. One table for each kind of place |
| **Waiting** | Everyone waiting here, and everyone held elsewhere for a place here, with how long |
| **Staff, by name** | Every person on shift: free, busy with what and whom, absent and why, messages waiting for them. Any shortfall against the roster is stated |
| **Equipment** | Each kind: how many are in use, free, out of service |
| **What patients are waiting on** | Counts, by cause |
| **Asked of others, and asked of this unit** | Outstanding requests with the oldest |
| **Over the run** | The unit's places in use across the whole run, with the playhead on it |

**Show all units** returns. The timeline and the side column stay as they are, so the playhead
and the selection carry over. Selecting a row selects the patient; selecting a member of staff who
is with a patient selects that patient.

### 4.7 A patient's record

Opened from a patient with **Open their record**. It takes the whole stage and is laid out the way
clinical record systems lay out a chart, because that form is what people who read records
already know: a banner that identifies the patient and stays put; sections of the record, each
with a count; lists within a section; and one item in detail.

| Region | Shows |
|---|---|
| **Banner**, one line | The patient's token and number; why they came (under the Record lens: not in the record); the state of the encounter; the moment the record is shown at. No more than a line: the first mock-up spent a third of the view on a heading |
| **Sections**, as a row of counts | Resources about this patient, by type; resources referred to, by type; and the writes — every time anything was written. **Each count is a filter**: select one and the list shows that section and the graph dims the rest |
| **List** | One row for each resource: its type, what it says in a few words, when it was last written, how many times. Under "Writes": one row for each write, newest first, saying what changed. Searchable and paged, since a real record runs to hundreds of resources |
| **Graph** | The same resources as a graph, in the manner of the bundle explorer in Sam's SemantiCore project: each resource a node coloured by type, the patient a star in the middle, each reference an arrow, labelled when either end is selected. Shared resources — a place, a member of staff — are drawn as shared |
| **Detail panel** | The selected resource (§4.4) |

List and graph are two views of one selection: select in either and both mark it.

As the record grows, the sections should become the clinical ones a chart has — encounters,
problems, orders, results, medications, notes — each mapped from resource types by the hospital
package, not by the viewer. Today's record holds three types, so the sections are the types.

Two things differ from an explorer over a live server. **It follows the playhead**: the record is
as it stood at that moment, and grows as staff write. And it honours the lens: it is the record,
so it is the same under every lens — what an agent could read.

For the real viewer a graph library is the sensible choice. SemantiCore uses vis-network, which
is dual-licensed Apache-2.0 and MIT and so passes the open-source rule.

### 4.7a A member of staff's record

The same page, for a person. As with a patient, the detail panel is for the present and has room
for little: three or four shifts, not a month of them; and what a person is qualified to do
matters but is not something to read in a side column. So a member of staff has a record page,
opened from their detail, built from the same parts as the patient's.

| Region | Shows |
|---|---|
| **Banner**, one line | Designator; role; unit; what they are doing now; their shift; the moment shown |
| **Sections**, as counts that filter | **Schedule** — every shift, past, present and to come, with absences. **Work done** — every task, with the patient and how long it took. **Patients cared for** — each patient, what was done for them, first and last contact. **Replies to agents** — every message answered. **Qualifications** — registration, specialities, skills, roles they can act in, other units they can work in. **In the record** — what the record holds of them |
| **List** | The selected section: searchable and paged, as everywhere (§4e) |
| **Their days** | In the place the graph has for a patient: one row for each day, midnight to midnight, coloured off, free, busy and absent, with the playhead on it. Selecting a moment moves the playhead there. With many days the column scrolls; at a month it should offer a week at a time |
| **Detail panel** | The selected shift, task, reply, qualification or resource (§4.4) |

Qualifications are on this page and nowhere else, except as a filter: the Staff view should be
searchable by them ("who on shift can act as charge nurse?"), which is the question a person
moving staff between units is asking.

Under the Record lens the page shows only "In the record", which today is one resource saying
the person exists. That contrast — how much is true of a person, how little the record says — is
worth seeing.

The engine holds a person's roles, shift, status, current step and inbox. It does not hold
specialities, skills or where else they can work, and the run does not expose shifts to come
(`CHANGES_NEEDED.md` §1.8, §1.9). Qualifications in the mock-up are invented.

### 4.8 Measures

A panel of the unit's own measures (the ones its definition names) for the whole run, as numbers;
and the same over time as small multiples beside the timeline strips. Always with the run and seed
named. Later: two runs side by side (§10, phase 6).

---

## 4a. What a unit shows

Worked through after the first mock-up, which showed an emergency department well and everything
else thinly. **One anatomy serves every unit.** The viewer builds the same model for each —
places, people, equipment, requests — and draws whatever parts that unit has. It never asks what
kind of unit it is. The mock-up was rebuilt this way and shows five units from one function.

| Part | What it is | From what the engine already has |
|---|---|---|
| **Waiting here** | Subjects in the unit whose next step is ready and not started, grouped by the step. A unit with its own waiting room shows it here | Ready steps |
| **Held elsewhere for a place here** | Subjects in *another* unit whose next service is this unit's and who cannot move yet. On the unit that is full, this is the count that says so. On the unit holding them, their token carries a mark | An outstanding placement request for a service this unit offers, whose subject holds a place somewhere else |
| **Places** | Each place, by kind, with its state and whoever holds it. Each unit names its own kinds (§6) | Places |
| **Equipment** | §4c | Equipment |
| **Staff** | §4b | People |
| **What patients here are waiting on** | Counts by cause: a person of a role, a result, a place elsewhere, a clean bed, transport, to go home. The quickest answer to "why is this unit stuck?" | Each case's ready steps and outstanding requests |
| **Asked of others** | Requests this unit has outstanding, by service, with the oldest. A stand-in is marked | Requests |
| **Asked of this unit** | Requests outstanding *to* this unit. For a unit that holds no patients — imaging, the laboratory, transport — this queue is its work | Requests |

**Three sizes of the same unit.** With twenty units on a screen a panel is too much. So: a **tile**
(name, places in use as a bar, waiting, held elsewhere, staff short or not); the **panel**; and the
**expanded** board (§4.6). The mock-up has the second and third.

**Above the units, one line for the hospital**: in the building, arrived in the last hour, waiting
to move between units, places clean and free, staff absent. These are the input, throughput and
output of the standard crowding model (§2.1), as counts.

## 4b. Staff

Staff matter as much as patients here: most of what goes wrong in a hospital is someone not
being free, not being there, or not knowing.

**In a panel:** for each role, one dot for each person on shift — free, busy, absent — with the
number free. If fewer are here than the roster says, that is stated in words beside the dots,
with how many are absent. A neutral ratio (patients for each nurse) sits beside it; it is a
number, not a judgement.

**Expanded:** every person by name, what they are doing and with whom, and how many messages are
waiting for them.

**A Staff view** beside Board and Patients: everyone on shift across the hospital, one row each.

**In the inspector:** select a person to see their shift as a strip — busy, free, away — their
messages and replies, and what they know first-hand.

**On the timeline:** a strip for staff absent, and marks at each change of shift.

What needs showing, and whether the engine has it today:

| Situation | Shown as | Engine |
|---|---|---|
| Free, busy, and with whom | Dot; the expanded roster | Has it |
| Off shift | Not drawn | Has it |
| **Absent** — a sick call | Hatched dot; "5 of 6 rostered, 1 absent" | Has it, as a disruption. No reason is recorded: the viewer can say absent, not sick |
| **Short against the roster** | Stated in words | Derivable |
| **Staying past the end of a shift** | Ringed dot | Derivable: busy while off shift |
| **Messages waiting** for a person | A count | Has it |
| **Not noticed yet** — work ready that nobody has seen (human limits) | The wait itself, on the token | Has the wait; not who has seen what |
| On a break; lent to another unit; handing over | — | **Does not model these** |

## 4c. Equipment

**Every device is one thing, with a kind, an owner and a history** — the same footing as a
patient or a member of staff. The viewer knows no kind of device: a kind is a name from content,
with two properties, and everything below follows from those.

| A kind says | Meaning | Examples |
|---|---|---|
| **Fixed** | A patient goes to it. It has a queue. It is drawn in the unit that owns it and nowhere else | CT scanner, radiograph room, an operating table |
| **Mobile** | It goes to the patient, and may leave its unit. It has a location of its own | Infusion pump, patient monitor, ECG machine, ventilator, blood pressure monitor, portable ultrasound, mobile X-ray unit, bladder scanner, a hoist, a wheelchair |

**What a device can be doing** — again from content, but these five cover the cases: free; in
use; needs cleaning; out of service for a fault; out of service for maintenance. A fault is
found; maintenance is planned, so the viewer can show it before it happens.

**Where it shows:**

| Place | Shows |
|---|---|
| **A unit's panel** | An Equipment row: for each kind the unit owns, one small square a device, coloured by state, with how many are free and out of service. A device that is away at another unit is marked. Anything here that belongs to another unit has its own group |
| **A place** | A mark on the cell when any equipment is there; the place's detail names each device, as links |
| **Expanded unit** | The same groups in full, and a column in the place table naming the equipment at each bed |
| **Equipment view** | Beside Patients and Staff: every device, its kind, owner, state, where it is and who it is with. Search, and filters for free, in use, out of service, on loan, fixed |
| **Detail panel** | Selecting a device anywhere shows the device: state and for how long; where it is; on loan or not; what the record says and whether that differs; maintenance due; the patient it is with; its run as a strip; its last few uses and faults |
| **A device's record** | The same page as a patient's and a member of staff's (§4.7, §4.7a): a banner; sections with counts — **History**, **Uses**, **Faults and maintenance** (including maintenance planned), **Patients**, **Where it has been**, **In the record**; a searchable, paged list; and **its days**, one row a day |

**The record matters most here.** "The record says there is a free pump; there is not" is the
everyday form of a stale record. Today the record says of a device only its kind, its unit and
whether it is usable — not where it is or who has it — so it cannot yet be wrong in the way that
matters.

The engine has equipment — a kind, a state, the unit that owns it, the case that holds it — and
each item is an entity with an id, so its history is already in the run log. **No content uses
it**, and several things here it cannot yet express (`CHANGES_NEEDED.md` §2). All 76 devices in
the mock-up, of nine kinds, are invented.

## 4d. What else is missing

Things a viewer of a whole hospital needs that the design above did not have:

| Missing | Why it matters | Proposed |
|---|---|---|
| **Movement between units** | A full hospital is a chain. The picture has to show where the chain is blocked | The held-elsewhere counts (§4a), the mark on held tokens, and the hospital line. Later, a small matrix: from which unit, to which, how many waiting |
| **Patients in transit**, and porters | Between units a patient is nowhere on the board | A transit lane on the receiving unit: on the way, with how long |
| **A schedule** | Operating rooms and clinics run to a booking. The question there is planned against actual, which a board of the present cannot show | A schedule view for units with bookings: a strip for each place, booked slots against what happened. The engine has bookings |
| **Messages** | Agents talk to staff. A count is not enough to follow a conversation | A conversation in the inspector for a person or a patient: question, reply, how long it took, and whether the reply matched the record |
| **Disruptions** | A surge, a sick call, a scanner down: the scripted causes of trouble | Marks on the timeline and a line saying which are in force at the playhead |
| **Deadlines and time-critical steps** | A wait that may end badly is different from one that will not | Age shown on waiting tokens as a continuous shade — never a threshold colour, which would be a target |
| **Who left, and how** | A patient who left unseen vanishes from a board of the present | A "left in the last hour" lane, by how they left |
| **Finding one thing** | Sixty beds and four hundred patients | Search by patient, person or place; filter by triage level, by what they are waiting on |
| **Day and night** | Staffing and arrivals follow the clock | Shading on the timeline; shift changes marked |
| **Two runs side by side** | The point of the whole thing | Phase 6 |
| **The clock itself, live** | Whether it is holding for an agent | In the header, live; on the wall-clock axis in replay |

Not proposed: sound, three dimensions, a floor plan, alerts or thresholds of any kind.

## 4e. What scrolls, and how

A hospital has more of everything than a screen. Each region needs a decided answer, or the page
ends up scrolling as a whole and the timeline leaves the screen.

**Fixed, never scrolling:** the header, the timeline and its controls, and the hospital's status
line. The page itself does not scroll.

| Region | When it is too long | Why |
|---|---|---|
| **The board of units** | The stage scrolls vertically; units keep their size. Past about eight units, panels give way to tiles (§4a) | A spatial layout should not reflow as counts change |
| **A waiting lane in a panel** | Truncates: the first tokens, then "and 12 more". The count is always exact. The expanded unit shows all | A lane that grows pushes every unit below it down |
| **Places in a panel** | Wrap; cells shrink in two steps as a unit passes 26 and 60 places | Every place must stay visible: an empty bed is information |
| **An expanded unit** | Its two columns scroll separately — places on the left, everything else on the right — under the unit's heading | The roster must stay in view while reading down the beds |
| **Patients, Staff, Activity** | **Search, a filter, and pages** of 25, under a heading row that stays put. Not an endless scroll | The contents change as the playhead moves; a scroll position means nothing a minute later, a page and a sort order do. Search is how one patient in four hundred is found |
| **The detail panel** | Scrolls on its own. Lists inside it are capped — the latest eight or twelve — with the rest counted | It is the one region where reading down is the point |
| **A patient's record** | The list is searched, filtered by section and paged; the graph fits what the filter leaves and, in the real viewer, pans and zooms | A year's record is hundreds of resources |
| **The timeline** | Fits the whole run at first. For long runs it zooms: a window on the overview strips is dragged and stretched, and the detailed strip shows the window | Two weeks at five-minute resolution is 4,000 columns |
| **Tables wider than the stage** | Scroll sideways inside their frame; the first column stays put | Never the page |

Search and filters are text the viewer already has: a patient's number, a place, a stage, a
reason, a person's designator, a unit, a role. Paging and search state belong to the view, and
survive a move of the playhead.

## 5. Time

### 5.1 Three axes for one recording

| Axis | For |
|---|---|
| **Simulated time** | The default. Scrubbing, playback, the strips |
| **Sequence number** | Stepping one event at a time; exact addresses for links and for external systems |
| **Wall-clock time** | Seeing how long agents really took. In simulated time an agent's thinking has no width at all: the clock is held. On this axis the holds are visible |

The third matters for demos with agents. It is only meaningful for a run that had them.

### 5.2 Controls

- **Play, pause; speeds** from 1 simulated minute a second to several hours a second, in steps.
- **Scrub** by dragging the playhead; **zoom** the timeline; **brush** a range on the overview.
- **Step** one event forward or back.
- **Next / previous** of a chosen kind: an arrival, a patient leaving, an agent action, a moment
  the record fell behind, an external marker, a bookmark; or the next thing to happen to the
  selected subject.
- **Skip quiet stretches**: compress time in which nothing matching the current filter happens,
  and show the cut on the timeline.
- **Loop** a selected range.
- **Bookmarks**, named, kept with the viewer's own settings for that run — not in the run bundle.
- **Pause at**: stop when the playhead reaches a marked moment.

### 5.3 The overview strips

Computed once per run (§7): arrivals, places in use, subjects waiting, record behind, agent
actions, clock holds, disruptions, external markers. Each is a strip over the whole run. They are
how someone finds where to look before scrubbing there.

---

## 6. Where the layout comes from

**The hospital package gains a `layout.yaml`.** Content, not engine; nothing reads it but the
viewer.

```yaml
# content/hospitals/community-200/layout.yaml
board:
  - unit: ed-1
    at: {col: 1, row: 1, width: 2}
    label: Emergency department
    places:
      - kind: triage-room
        label: Triage rooms       # what this unit calls them, as a heading
        one: triage room          # and one of them, in a sentence
      - kind: treatment-bay
        label: Treatment bays
        one: bay
acuity: triage-level          # which need colours a patient's token
```

- **A unit names its own places.** The kind of a place is already content — a ward has beds, an
  operating suite has operating rooms, an emergency department has bays and triage rooms — and
  the layout gives each kind the words to show. A unit may have several kinds.
- **With no layout file the viewer still works**: one panel a unit, places in a grid by kind, in
  the order the hospital definition lists them.
- **Acuity colours** come from the vocabulary, which already lists a need's values most urgent
  first; the viewer assigns a ramp. No colour is named in content.
- **Stages** in the table are the named points a chain already declares.
- **A floor plan is not in this proposal.** If one is wanted later it is a second, optional kind
  of layout — coordinates instead of a grid — over the same state.

---

## 7. What makes replay possible

### 7.1 What a run already records

Checked against a fresh run: every change to the truth is logged with the whole entity before and
after; every write to the record; every agent read and write; every timer; every clock hold; each
with simulated time, wall time, a sequence number and, where known, its cause. The state at any
moment is the last version of each entity up to that moment. **No engine is needed to replay.**

Size: about 19,000 entries a simulated day — 15 MB of JSON, 1.9 MB of Parquet.

### 7.2 What is missing: an index

Replaying from the first entry to reach day 20 is too slow for a scrub bar. The run bundle gains a
`view/` folder, **built from the log by a pure function**, so it can always be rebuilt and adds
nothing the log does not hold:

| File | Holds |
|---|---|
| `view/chunks/<n>.json` | The log entries the viewer uses, for one simulated hour |
| `view/keys/<n>.json` | The state at the start of that hour: every place, person on shift, patient in the building, open case, outstanding request, and the record's view of the same. Finished cases and departed patients are left out, so it stays small |
| `view/series.json` | The overview strips, at five-minute resolution |
| `view/index.json` | The run's span in each axis; which hour holds which sequence numbers; the unit list; the layout as it was |
| `view/record/<n>.json` | Every version of every resource the run wrote, **stored once** by resource id. A key points into it by id and version and never repeats it, so the index grows in proportion to the run and not faster |
| `view/catalogue.json` | What exists for the whole run and does not move: units, places, people, devices, each with the reference of its FHIR resource; the roster for the whole run |
| `view/subjects/`, `view/people/`, `view/devices/`, `view/units/` | For each patient, member of staff, device and unit: where their entries are, so a panel or a record page can draw a whole history without scanning |

- **To seek:** fetch one key and one chunk — a few hundred kilobytes — and apply the chunk forward
  to the playhead. Short rewinds apply changes backwards, which the log allows because it holds
  the "before" as well.
- **Built** at the end of a run by the engine, and on demand by `wardsim run index <bundle>` for
  bundles that predate it.
- **Deterministic:** the same bundle gives the same index, byte for byte.

**As built (H45), format 1.** As the table above, with these settlements: a keyframe every six
simulated hours rather than every hour (a key is the size of the hospital, and hourly keys would
outweigh the log); a record write in a chunk carries its `address` and its body sits in
`record/<h>.json`, keyed by sequence number; the lookups are sharded by the first two hex digits
of the SHA-256 of an id; the series holds places held only (the layout's strips are drawn from
it and from the chunks). The format is fixed in `ARCHITECTURE.md` §11 and as JSON Schema
(`ViewIndex`, `ViewKey`, `ViewSeries`, `ViewCatalogue`); a small bundle with its index is
committed at `engine/wardsim_kernel/tests/fixtures/view-bundle/` for both reducers to be tested
against.

### 7.3 Serving it

A read-only **playback** group on the observer face: the list of runs, a run's index, a key, a
chunk, the series, a subject. Files, served as files. Two consequences:

- The API service needs to read run bundles. Today only the engine can. The simplest change is to
  mount the working volume into the API service read-only.
- A bundle with its `view/` folder is **self-contained**: it can be copied to another machine and
  watched there, with the viewer and no engine, HAPI or NATS.

### 7.4 Live

The same shapes. A key "as of now", then the observer's log as a stream. That stream does not
exist yet: `/api/stream` carries only what agents may observe. The observer face gains its own,
closed to agents. In live mode the playhead follows the head; scrubbing back detaches it, and a
"live" button reattaches.

---

## 8. Agents, judges, and staying external

### 8.1 What the viewer shows of agents by itself

Everything an agent does to the world is already in the run log, with the identity that did it:

- every read and write through the FHIR gateway, with the resource before and after;
- what each write caused in the world — a message delivered, a request made, a place assigned;
- every message to a person and the reply;
- every clock hold, and how long it lasted in wall-clock time;
- every timer.

So the viewer has an **agents** strip on the timeline, marks agent-caused changes on the board
(a token placed by an agent is marked as such), and shows each action in the inspector. This
needs nothing from the agent system and makes no assumption about it. **It is the floor: if an
agent system offers nothing else, a replay still shows what its agents did and what came of it.**

### 8.2 What the viewer offers an external UI

Rookery's approach — the agent system's UI wraps the simulator's — is kept, and given what it
lacked. The viewer is embeddable, and speaks a small protocol by `postMessage`, modelled on the
vocabulary of a web video element so it is familiar and assumes nothing about the other side.

**From the viewer**, after a `ready` message that says what it supports:

| Event | When |
|---|---|
| `ready` | Once: run id, span of the run in each axis, whether it is live |
| `play`, `pause`, `ratechange`, `seeking`, `seeked`, `ended` | As a video element would |
| `timeupdate` | About five times a second while playing |
| `durationchange` | A live run has grown |
| `selectionchange` | The viewer's user selected something |

Every event carries the same small state: `{runId, simTime, seq, wallTime, rate, paused, live}`.
A follower can extrapolate between updates instead of being flooded.

**To the viewer**, all optional:

| Method | Does |
|---|---|
| `seek {simTime \| seq}`, `play`, `pause`, `setRate` | Drive the playhead |
| `select {ref}` | Select a patient, place, person or request |
| `setMarkers [{id, simTime, simTimeEnd?, kind, label, href?}]` | Put the external system's own moments on a strip of the timeline. The viewer draws them and understands nothing about them. Clicking one tells the wrapper |

Origins are checked against an allow-list in configuration.

**Addresses.** A moment is a link: `…/viewer/<runId>#t=<simTime>` or `#seq=<n>`, with the lens and
selection. An **embed mode** hides the header and the operator's controls.

### 8.3 What an agent system must do to line up in a replay

Nothing in WardSim can reconstruct what an agent was thinking, and it should not try. To replay
its own activity beside the simulator's, an agent system must **keep its own record keyed to the
simulator's clock**. The simulator's part is to make that easy:

| WardSim gives | So the agent system can |
|---|---|
| The **run id**, in the state, on every event, and in the viewer's address | Tag everything it records with the run |
| **Simulated time and sequence number on every answer** to an agent — headers on gateway responses, as well as on every event | Stamp its own traces with simulated time when they happen, instead of reconstructing it from wall time |
| The agent's own **trace id recorded with each of its actions** (the gateway already records `traceparent`) | Jump from an action in the viewer to that trace in its own tool |
| A **link template** in the viewer's configuration: `https://traces.example/{traceId}` | The same, with no code |
| The **cause on events**: an event produced by an agent's write names that write | Tell its own echo from a new disruption — the defect Rookery hit |

With those, a wrapper holds two panes on one cursor: the viewer says where the playhead is; the
wrapper shows its agents' activity at that simulated time; either can drive.

### 8.4 The judge

The same contract. A judge reads the run bundle — that is what it is for — and can pin its
findings to the timeline through `setMarkers`. The viewer draws them on the external strip,
labelled as external. **Nothing of the judge's is stored in the bundle or computed by WardSim.**

### 8.5 A harder question: where do external markers live between sessions?

`setMarkers` holds them in the wrapper, which works while the wrapper is running. For "I ran it
overnight and want to record a demo tomorrow" the agent system must have kept its timeline
somewhere. Two options, and a recommendation in §12:

- **(a) The agent system keeps it**, in whatever it has. The viewer stays ignorant.
- **(b) A sidecar file convention**: a file of markers, in a documented format, that the viewer
  can be pointed at — `…/viewer/<runId>?markers=<url>`, or dropped onto the page. It sits beside
  the bundle but is not part of it, is never read by the engine, and can come from any system.

---

## 9. Clips and demos

- **A clip is data**: `{runId, from, to, rate, lens, view, selection, layout}`. The same object is
  a bookmark, a link someone can open, and the input to an export.
- **Quick capture:** record the browser tab while it plays. Real time; good enough for most
  demos.
- **Exact capture:** because the picture is a pure function of the playhead (§3.1), a clip can be
  rendered frame by frame at any quality — step the playhead, draw, capture, encode. A later
  phase; the principle is what has to be right from the start.
- **The simulated clock and the speed are drawn into the picture**, so a clip is never mistaken
  for real time. So are the run and the seed.

---

## 10. What changes outside the UI

| Change | Where | Size |
|---|---|---|
| The `view/` index: built at run end, and `wardsim run index` | `engine/wardsim_kernel` (bundle), engine service | M |
| Playback endpoints on the observer face; the API can read bundles | API service; compose and Helm (one read-only mount) | S–M |
| An observer event stream, closed to agents | API service, engine service | S |
| `layout.yaml` in the hospital package: schema, loader, check, a default | `engine/wardsim_content`, `content/` | S |
| Simulated time and sequence number on gateway and control responses | API service | S |
| The cause on observable events | engine service (events), contracts | S — and a decision (§12) |
| Embedding: no frame-blocking headers, an allow-list of origins | UI container, API | S |
| The viewer itself | `ui/` | L |

None of it touches the world, the plug-ins or the clock. The index and layout are additions; the
log format does not change.

**Phases**, each usable when it lands:

| # | Delivers | Depends on |
|---|---|---|
| 1 | **The player.** The index, playback endpoints, timeline with scrub, speeds and step, the board under the Truth lens, the activity list. On a finished run | — |
| 2 | **Seeing more.** The table view, the inspector with a patient's whole visit, the overview strips, next/previous, skip-quiet, bookmarks, links to a moment | 1 |
| 3 | **Record against truth.** The Record and Difference lenses and the record-behind strip | 1 |
| 4 | **Live.** The observer stream; the viewer replaces the dashboard's event list; the operator's controls sit with it | 1 |
| 5 | **Outside.** Embed mode, the `postMessage` contract, markers, the agents strip and marks, trace links, simulated time on responses | 2 |
| 6 | **Clips**, and **two runs side by side** — the same seed with and without agents, patient for patient, which named random draws make exact | 2, 5 |

---

## 11. Risks

| Risk | What the design does about it |
|---|---|
| **A persuasive picture of one run is taken as a result** | Run and seed always on screen; measures beside the picture; two-run comparison planned; this document says so |
| **The board implies precision the model lacks** | Tokens in places, not at coordinates; movement drawn from events; no floor plan |
| **The viewer leaks the truth to agents** | Truth and Difference need the observer role; the Record lens is built only from what agents can already read; the observer stream is closed to them |
| **The viewer learns a kind of unit** | The neutrality test is extended to `ui/src/viewer`; layout and labels come from content |
| **Scrubbing is slow on long runs** | Hourly keys and chunks; a seek is one key and one chunk whatever the length of the run |
| **Memory in the browser** | Only the current hour's chunk and a few neighbours are held; departed patients are not in the keys |
| **An ED alone makes a thin picture** | True until a second unit exists. The viewer is what makes the second unit quicker to get right |
| **The contract assumes too much about agent systems** | It assumes only that they can read a clock and an id. Everything else is optional, and with none of it the replay still shows agents' actions |
| **Scope** | Six phases, each useful alone. Phase 1 is the smallest thing that is a player |

---

## 12. Decisions for Sam

**All eight decided on 10 December 2026: each as recommended.** Recorded in `DECISIONS.md` §20,
items 141–148. The plan that builds on them is `DEVELOPMENT_PLAN_PART2.md`.

| # | Question | My recommendation |
|---|---|---|
| 1 | **Board and table, or board only?** | Both, switching between them. The table is the proven form and cheap once the state exists |
| 2 | **Schematic only, or leave room for a floor plan?** | Schematic only, with the layout file shaped so coordinates could be added later |
| 3 | **Does the index live in the run bundle?** | Yes, as a rebuildable `view/` folder. It makes a bundle a self-contained recording |
| 4 | **Should observable events name the agent write that caused them?** It would fix the echo problem, and it tells every subscriber that *an* agent write caused a change | Yes. The record already carries its author; this adds a request id, not the truth |
| 5 | **External markers between sessions (§8.5):** the agent system keeps them, or a sidecar file the viewer can be pointed at? | The sidecar convention as well as `setMarkers`. It costs little, stores nothing in WardSim, and makes next-day replay work for a system with no UI of its own |
| 6 | **The wall-clock axis:** worth having in the first version that shows agents? | Yes, in phase 5. Without it an agent's thinking is invisible in a replay |
| 7 | **Does the viewer replace the current dashboard?** | Yes, in phase 4. Until then it is a new page beside it |
| 8 | **Which first after phase 1:** seeing more (2), the record lens (3), or live (4)? | 2, then 3. Live last of the three: replay is the use that does not exist at all today |

---

## 12a. What the mock-up showed

Found by building the mock-up from a real run (10 December 2026):

- **The record holds very little that is clinical.** A `Patient` in the record is an id and
  whether they are active. An `Encounter` has a class, a status, a triage level, a location and a
  clinician — and **no reason for the visit**. So an agent cannot see why anyone came. This is a
  gap in the content's record templates, not in the viewer: the fix is for the hospital package to
  write a reason (and, for the seven modelled conditions, a `Condition`), with codes verified on a
  terminology server.
- **Most patients have no diagnosis even in the truth.** The seven researched conditions cover
  about 8% of visits. The rest are "everyone else, by triage level": a triage level, whether they
  need tests, where they will go — and nothing more. A drill-in can only show what the model has.
- **Difference labels do not fit in a cell.** At a readable size a bay has room for a token and
  nothing else. The mock-up marks the cell and says what the record claims in a line under the
  unit, and in the cell's tooltip.
- **Wards add a second kind of place state** — needs cleaning, being cleaned — which the board
  handles as cell fills. The three wards in the mock-up are invented; the simulator has none.
- **A panel built for an emergency department says little about anything else.** The second
  mock-up rebuilt every unit from one model (§4a) and added what other units need: who is held
  elsewhere for a place here, what patients are waiting on, staff by name with absences (§4b),
  equipment (§4c), and a unit — imaging — whose work is a queue and whose places are machines.
- **Expanded, a unit should become its own tracking board**, not a larger panel (§4.6).
- In the mock-up the emergency department, its staff and what each is doing, and the imaging queue
  are from the real run. The wards, the machines, the pumps and the sick call are invented.
- **The detail panel has to follow the selection, whatever it is** (§4.4). In the third mock-up a
  click on a member of staff or an event showed a patient, and nothing showed a patient's own
  activity. The fourth has a panel for each of place, patient, staff, event and resource, each
  linking to the others.
- **A patient's record reads better as a chart than as a graph alone** (§4.7): a one-line banner,
  counts that filter, a list beside the graph, and every write with what it changed.
- **Lists need search and pages, and selecting in a list must not move time** (§4.5, §4e).
- **Equipment needs the same footing as patients and staff** (§4c): each device selectable, with
  a detail panel, a record page and a view of its own, for any kind — not a count of pumps.
- **Staff need a record page as patients do** (§4.7a): a schedule over many days and a list of
  qualifications do not fit a side column. The fifth mock-up has one, on the same layout.

## 12b. Review of the sixth mock-up

A walk through every view, panel and record page on 10 December 2026, at 1440 by 900 and at
1100 by 760. **The seventh mock-up acts on it**; §12c says what was done and what is left. The
findings are kept as written.

### Wording

| Where | Now | Problem | Better |
|---|---|---|---|
| Header | "Show: One unit / Five units" | A mock-up control named for the mock-up | Drop it; the board shows the hospital |
| Header | "Lens: Difference" | Does not say between what | "Truth / Record / Where they differ" |
| Header | "one run" | Unexplained unless hovered | "One run of this scenario" |
| Controls | "Step on" | Not idiom | "Step forward" |
| Controls | "Jump to the next … Go" | "moment every bay is full" names one unit's places | Built from the layout: "moment a unit is full" |
| Unit panel | "Asked of others", "Asked of this unit" | Reads oddly; nobody says it | "Requests sent", "Requests received" |
| Unit panel | "Patients waiting on" | Reads as waiting on patients | "What patients are waiting for" |
| Ward panel | "Held in emergency for a bed here" | "emergency" is a unit kind, hard-coded | "Waiting elsewhere for a bed here", with the unit named per patient |
| Ward panel | "Here, no clean bed yet" | Terse | "Arrived, waiting for a clean bed" |
| Equipment row | "CT scanner 0 free" | A count for one machine | For a single device, its state: "in use" |
| Staff row | "nurse", "physician" | Lower case beside "Nurse D4" | Capitalise roles |
| Staff panel | Absent nurse: "On until Tue 19:00" | They are not on | "Rostered until" |
| Patient panel | "Bay: given by an agent" | Which agent | "Bay given by agent-7", linking to the event |
| Patient panel | "Decided" as a stage | Decided what | "Decision made: admit" |
| Patient panel | "No modelled condition" | The model's word, not the hospital's | "No diagnosis in the model" until content gives one (`CHANGES_NEEDED.md` §4.2) |
| Event panel | "From the playhead: 20 h 00 after" | Awkward | "20 h after the playhead" |
| Tooltips | "bay 1", "triage room 2" | Lower case | Capitalise |
| Legend | "free" twice; fifteen entries | Staff and equipment share a word; too long to scan | Group by patients, places, staff, equipment; show a group only when it is on screen |
| Footer | The mock-up note | Takes a line of the timeline's height | Behind an "About this mock-up" control |

### Navigation

- **A record page does not say it is open.** The header still marks Board, Patients or whichever
  view was behind it, and Back returns there. A record page should show as a place of its own —
  "Patients › Patient 149" in the stage's heading — and Back should say where it goes.
- **A click on a patient in a bay selects the bay; on a patient in a waiting lane, the patient.**
  Principled, since a cell is a place, but it surprises. The place panel leads with the patient,
  which softens it; a tooltip should say which will be selected.
- **Nothing can be reached by keyboard except tokens.** Cells, table rows, equipment squares in
  tables and timeline marks need focus and Enter. Required before this is the real viewer.
- **No address for a moment.** Run, playhead, view, selection and open record should be in the
  URL, so a moment can be sent to someone and the browser's Back works. For demos this matters
  more than anything else here.
- **A selection the playhead has left behind stays in the panel** — an event not yet happened, a
  resource not yet written. The panel says so; it should also offer to move the playhead there,
  and the Activity list should show such an event greyed rather than omit it.
- **Selecting a ward's place and then narrowing to one unit** leaves a panel that says the place
  is not shown. Goes away with the "Show" control.
- **Off-shift staff cannot be found.** The Staff view lists who is on shift; search does not reach
  the rest. It needs "everyone", as Patients has.
- **Units, requests and agents cannot be selected at all** (below).

### Volume

- **The timeline takes a third of a small screen**: 260 of 760 pixels, leaving a record page's
  list 118. The strips need to collapse to one, and the stage to be able to take the height.
- **No column can be sorted.** Paged tables must sort by any column, or page 40 of 80 means nothing.
- **Dots and squares, one a person or device, stop working past about forty.** A unit with sixty
  nurses or two hundred monitors needs a bar with counts, and the list a click away.
- **The board has no tile size** (§4a), so twenty units cannot be seen at once.
- **The record graph lays every resource on one ring.** Past about twenty, labels collide. It
  should draw only what the section filter leaves, and group the rest by type as one node each.
- **A resource's fields are listed in full in the panel.** A large resource is a hundred lines;
  show the first dozen and the rest on request.
- **"Their days" and "Its days" are a row a day.** Fine to a month; a year needs weeks or months.
- **Pages shift under the reader while time plays.** A list should hold still while playing, or
  say that it has changed.
- **The trail keeps four steps** and drops the oldest silently; it should show that it has.

### Consistency under the lens

The Record lens is honoured on the board and almost nowhere else. Under it, a patient's panel
still shows the true stage, place and who is with them; Patients and Activity show the truth;
the legend lists marks that are not drawn; and equipment vanishes from the board when the record
does list devices. Every view and panel needs a decided answer for each lens, and one visible
statement of which is on.

### Kinds of information not yet accounted for

| Missing | Why it matters |
|---|---|
| **A unit as a thing** | Units cannot be selected. A unit needs a panel and a record page as people and devices have: occupancy over the run, roster against who came, what it sent and received, its disruptions |
| **Requests** | "Laboratory test 8, oldest 1 h 26" cannot be opened. Each request is a thing: who asked, for whom, when, who answered, how long, whether a stand-in answered. They need a view and a panel. This is most of what flows between units |
| **Conversations** | Only staff replies are shown, not what was asked or by whom. An exchange between an agent and a person should read as one |
| **Agents as actors** | There is no view of who is acting from outside: each identity, what it has read, written and asked. The design has it (§8.1); the mock-up does not |
| **Disruptions** | A sick call, a fault, a surge: none is marked on the timeline or listed |
| **Measures** | §4.8, not in the mock-up |
| **Patients across the hospital** | The Patients view covers one unit. A patient admitted from it shows as "Left" while lying in a ward bed. It must be one list with a unit column, and a patient's visit strip must run across units |
| **Who a patient is** | No age, sex or anything else: the model draws none (`CHANGES_NEEDED.md` §4.8) |
| **Clinical content** | Observations, results, medicines, notes. None exists to show; when it does, the chart's sections are where it goes |
| **A fixed machine's patient** | The CT scanner is "in use" with nobody named |
| **Places that are closed** | A bed there but unstaffed, blocked or out of use (`CHANGES_NEEDED.md` §1.2) has no appearance yet |
| **Transit, bookings, shift changes, day and night** | Listed in §4d; still not drawn |

## 12c. What the seventh mock-up changed

**Identity comes from the record.** A patient's name, birth date with age, and medical record
number are on the patient panel, the record banner, the Patients view and every patient card.
They are read from the `Patient` resource at the playhead and from nowhere else; until that
resource is written the patient shows as not yet registered. Sam's rule — the FHIR record is the
one place for descriptive data — is `CHANGES_NEEDED.md` §0. The values are invented.

**Three more kinds of thing can be selected**, each with a panel:

| Kind | Reached from | Shows |
|---|---|---|
| **A unit** | Its name on the board or a tile; any link naming it | Places in use by kind; waiting here and elsewhere; staff against the roster; requests sent and received, each opening the Requests view; equipment; disruptions in force; places in use over the run |
| **A request** | A new **Requests** view; the counts on a unit's panel | What was asked, for whom, by which unit, of which; when; outstanding or answered and how long; whether the record holds it; the patient |
| **An agent** | A new **Agents** view; any event it caused | What it wrote; what staff told it; when it was last active. Not what it read or why it acted: that is the agent system's to show (§8) |

Disruptions are a strip on the timeline and a count on the hospital line; selecting one shows it.

**Navigation.** A record page is labelled as one, and its Back says where it goes; while it is
open no view is marked in the header. Run, playhead, view, selection and open record are in the
address, so a moment can be sent to someone and the browser's Back and Forward work. Cells and
table rows take keyboard focus and Enter. The Staff view can list everyone, on shift or off. The
trail says when earlier steps have dropped off. A selection the playhead has left behind says
so and offers to move the playhead to it.

**The lens.** A line across the top of the stage says which lens is on whenever it is not Truth.
Under the Record lens: a patient's panel is the encounter as recorded; Patients lists open
encounters; Activity lists writes to the record with what each changed; Requests lists only
those the record holds; equipment is drawn as the record has it; the legend lists only what is
drawn.

**Volume.** Every column sorts. The timeline collapses to one strip. The board has a tile size.
Past forty, a row of dots or squares becomes a bar with counts. A resource's fields beyond the
first twelve are folded away. Table cells are built only for the page shown.

**Wording.** Every item in §12b's table, except that "Jump to the next" still acts on one unit.

**Left undone:**

- A unit has a panel and no record page.
- A conversation still shows the reply and not the question: the run log the mock-up was cut
  from does not carry the question's text.
- Measures (§4.8); patients in transit; bookings; shift-change and day-and-night marks.
- The record graph still lays every resource on one ring.
- A list still moves under the reader while time plays.
- The Staff and Equipment views under the Record lens say what the record lacks; they do not
  list what it has.
- Requests for tests and imaging are placed between real times, not taken from the run.

## 13. What this proposal does not cover

- Final visual design. There is a **mock-up**, [`mockups/viewer-mockup.html`](./history/viewer/mockups/viewer-mockup.html):
  one page, drawn from two simulated days of a real run reduced to five-minute frames, with the
  board, the table, the three lenses, the inspector and the timeline working. Open it in a
  browser. It is a sketch of the structure, not the viewer, and its "from outside" markers are
  invented.
- Accessibility beyond the rule that colour is never the only signal.
- Authentication for the viewer beyond the existing roles.
- Retiring finished cases from the engine's memory, which the soak showed is needed for long
  runs and is independent of this.
- Any change to Rookery. This says what a wrapper would be given; adopting it is that project's.

---

## 14. Sources

Marked **read** (the source itself was read), **abstract** (abstract or summary only), or
**recalled** (background knowledge, not checked for this proposal — verify before citing).

**Hospital displays**

- Hertzum & Simonsen 2015, *Visual overview, oral detail: the use of an emergency-department
  whiteboard*, Int J Human-Computer Studies 82. **read**
- Aronsky et al. 2008, *Supporting patient care in the emergency department with a computerized
  whiteboard system*, JAMIA 15(2). **read**
- Patterson et al. 2010, comparison of manual and electronic ED whiteboards, Int J Med Inform
  79(12). **abstract**
- Bisantz et al. 2010, *Emergency department status boards*, J Cognitive Engineering and Decision
  Making. **abstract**
- Okoniewska et al. 2012, evaluation of a real-time location system on a hospital ward, JAMIA
  19(4). **read**
- Mebrahtu et al. 2023, effect of a hospital command centre on patient flow, Int J Quality in
  Health Care 35(4). **read**
- Alberta Health Services training material on the ED status board and Floor View. **read**
  (vendor-site training, not peer-reviewed)
- Asplin et al. 2003, *A conceptual model of emergency department crowding*, Ann Emerg Med 42(2).
  **abstract**
- Plaisant et al. 1996, *LifeLines*. **recalled**
- Not found: any controlled comparison of map and list views; any clinical guideline on showing
  staleness.

**Simulation and replay**

- AnyLogic documentation, model time and execution modes. **read**
- salabim manual, animation. **read**
- rrweb documentation, recording and replay. **read**
- rr project documentation. **read**
- Chrome DevTools performance panel reference. **read**
- Rerun viewer, timeline documentation. **read**
- Microsoft Power Automate Process Mining, animation elements. **read**
- Law, *How to build valid and credible simulation models* (WSC tutorial); Sargent, *Verification
  and validation of simulation models*. **abstract**
- Robertson et al. 2008, *Effectiveness of animation in trend visualization*, IEEE TVCG 14(6).
  **abstract**
- Tversky, Morrison & Betrancourt 2002, *Animation: can it facilitate?*, IJHCS 57(4). **abstract**
- Heer & Robertson 2007, *Animated transitions in statistical data graphics*. **abstract**
- Shneiderman 1996, *The eyes have it*; Rensink et al. 1997 on change blindness; WCAG 2.2 success
  criteria 1.4.1 and 1.4.11. **recalled**

**Embedding and synchronising**

- MDN, `HTMLMediaElement`. **read**
- Embedly `player.js` specification. **read**
- W3C Timing Object, final community group report, 2024. **read**
- W3C Media Fragments URI 1.0. **read**
- Grafana HTTP API, annotations; dashboard settings. **read**
- W3C Trace Context. **recalled**

**Rookery**

- `github.com/samschifman/Rookery` at `31d5b41`: `examples/perioperative-demo/ui/app.py`,
  `ui/templates/dashboard.html`, `src/event_bridge.py`, and the example's `docs/ARCHITECTURE.md`.
  **read**
