# STRESS reporting checklist

The STRESS guidelines (Monks et al., 2019, *Strengthening the Reporting of Empirical Simulation
Studies*) list what a simulation study should report. This file says where each item is produced
for WardSim, so that a study run on the simulator can be reported without reconstruction. It
follows the discrete-event simulation form of the checklist (STRESS-DES).

Every item is answered. Where the answer belongs to a particular study rather than to the
simulator — its aims, its number of replications — the row says what the simulator provides and
what the study must state.

| # | Item | Where it is produced |
|---|---|---|
| 1.1 | Purpose of the model | `ARCHITECTURE.md` §1; `DECISIONS.md` §1. A world for agents to act on; it contains no agents and does not judge |
| 1.2 | Model outputs | The **measures** each unit definition names (`content/hospitals/*/units/*.yaml`, `measures:`), computed from the run log and written to `measures.json` in the run bundle: counts, durations between named points, occupancy, queues. A run manifest may ask for more. They are neutral: nothing compares them with a target |
| 1.3 | Experimentation aims | `ARCHITECTURE.md` §7.4 gives the kinds of experiment the design supports. **A study states its own aims** |
| 2.1 | Base model overview diagram | `ARCHITECTURE.md` §3 and §4. Every chain exports as a BPMN 2.0 diagram: `wardsim content bpmn <hospital> <unit definition>` |
| 2.2 | Base model logic | The chains of each unit definition, as data: steps, what each needs, and the order between them. For the reference hospital, every unit under `content/hospitals/community-200/units/` — the emergency department, wards, intensive care, bed placement, environmental services, imaging, the laboratory, transport, the operating suite and the outpatient clinic — and its README and `CATALOGUE.md` |
| 2.3 | Scenario logic | A **run manifest** (`content/runs/`) names one hospital, one population and one behaviour package, a length, a start, and optionally a snapshot, parameter overrides and **disruption scripts** (`content/disruptions/`: a library of six since H44 — a sick call, a surge, a scanner fault, planned maintenance, staff moved, a ward closed — each named and described, and logged by name when it happens). The manifest is copied into the run bundle exactly as given. Manifests for the whole hospital with each behaviour package, and with every disruption, are `content/runs/hospital-*` |
| 2.4 | Algorithms | Which ready work is taken first: the unit's `ordering`, applied by the staff-rules plug-in (`engine/wardsim_plugins/wardsim_plugins/defaults.py`: `FirstComeByRole`, `HumanLimits`). Placement and holding: `engine/wardsim_world/wardsim_world/world.py`. Arrivals: a non-homogeneous Poisson process by thinning (`RateCurveArrivals`). Leaving after a wait: an hourly hazard (`OperationalOnly`). Each plug-in has a contract test (`contracts.py`); which implementations a run bound is recorded in its bundle |
| 2.5 | Components: entities, activities, resources, queues, entry and exit points | Entities: `engine/wardsim_world/wardsim_world/entities.py` (patient, case, step, place, equipment, person, request, booking, message, staffing, closure). Activities: steps. Resources: places, equipment, people, by kind and role. Queues: steps that are ready and not started, in the unit's ordering. Entry: a population's arrival sources, and its booking sources, which fill the sessions a unit books (H43). Exit: the end of a patient's journey, or an alternative path. All instantiated from the content packages |
| 3.1 | Data sources | `research/parameter-register.csv`, one row per quantity, with source, grade and confidence; `research/analysis/README.md` for what was computed from public files |
| 3.2 | Pre-processing | `research/analysis/*.py` — each script reproduces its derived tables from the raw input into `working/research/tables/`. Neither raw data nor derived tables are committed; the register quotes the values used |
| 3.3 | Input parameters | Each package's `parameters.yaml`, every parameter tracing to register rows with its confidence; `research/register-roles.csv` says which rows are inputs and which are comparison figures that are loaded nowhere. The **resolved** parameter set of a run — after package extension and manifest overrides, with what each override replaced — is written to `parameters.json` in the run bundle, and its hash is part of the run's identity |
| 3.4 | Assumptions | Register rows and parameters marked **Assumed**; each package's README; `ASSUMPTIONS.md` (every assumption made while building, with what would change it); `DECISIONS.md` |
| 4.1 | Initialisation: warm-up and starting state | A run starts empty, or from a **snapshot** left by a warm-up run (`wardsim run warmup <manifest>`; `content/runs/community-200-warm-up.yaml`). The warm-up runs for the length its manifest states — the simulator never tests how full the hospital is. The snapshot, its hash and what it was made from are recorded in the bundle of every run that starts from it (`manifest.json`, `startedFrom`; `snapshots/start.json`). Measures of such a run are computed from the state it began in. **A study states** the warm-up length it chose and why |
| 4.2 | Run length | `length` in the run manifest, in simulated time; recorded in the run bundle. Runs of two to four simulated weeks are the intended range |
| 4.3 | Estimation approach: replications | One run is one replication. Its seed is recorded in the bundle (drawn and recorded if not given); a seed given with the request overrides the manifest's, so one manifest is run under many seeds. Every random draw is named by what it is for, so two runs with different agents differ only where the agents made them differ (common random numbers by construction). **A study states** how many replications it ran and how it summarised them; `wardsim run diff` compares two bundles |
| 5.1 | Software and programming language | Python 3.12; SimPy for the event queue; `pyproject.toml` and `uv.lock` pin every dependency; `docs/DEPENDENCIES.md` lists them with licences. The engine version is recorded in each run bundle |
| 5.2 | Random sampling | `engine/wardsim_kernel/wardsim_kernel/randomness.py`. Each draw comes from its own stream, keyed by a name and the run's seed through SHA-256, feeding NumPy's PCG64. There is no "next number": the value drawn for a given patient's given step is the same whatever else happens. Distributions used: lognormal, exponential, uniform, discrete tables, Poisson |
| 5.3 | Model execution: event processing and time advance | `engine/wardsim_kernel/wardsim_kernel/clock.py`. Next-event time advance: the clock jumps to the next scheduled event. Everything at one simulated instant is processed, written to the record and announced before time moves. Events at the same instant run in the order they were scheduled. When agents are attached the clock can hold in real time while work is in flight; simulated time is unaffected, and a replay with no agents reproduces the world log exactly (`wardsim run replay`) |
| 5.4 | System specification | Run times measured during the build, on an arm64 macOS laptop, one core: two simulated weeks of the reference emergency department alone (about 1,500 patients, 170,000 log entries) in about 10 seconds with no agents (part 1). Four simulated weeks of the whole hospital (H44) — every unit modelled, every disruption in the library, a scripted client attached — in 214 seconds, 901,294 log entries, peak 536 MB with the FHIR record held in memory; it replays exactly in 103 seconds (`findings/H44-soak.md`). **A study states** its own machine |
| 6.1 | Computer model sharing statement | Apache-2.0; this repository holds the model, its content and the research behind its numbers |

## What a study still has to say for itself

Its aims (1.3), the warm-up length and why (4.1), how many replications and how they were
summarised (4.3), and the machine (5.4). Everything else is in the repository or in the run
bundle of each run.

## Browser checks (part 2)

Run once each, in a real browser, as plan part 2 §0 asks. Not part of `make ci`.

| Phase | Check | Result | Machine |
|---|---|---|---|
| H48 | A two-week run opens, and scrubs | Opens to a drawn board in 0.38 s, cold: 99 files, 13 MB, from the API's playback endpoints on the same machine. A seek to a random moment: 39 ms median, 71 ms at the 90th percentile, 87 ms at most, of twenty. The run: two weeks of the whole hospital (seed 44), index 514 MB | arm64 macOS laptop, 14 cores; Chromium in the Claude desktop app's browser pane; Vite dev server proxying to the API |
| H49 | Twenty units as tiles; an expanded unit scrolling | Tiles 88 px high, five to a row at 1024 px: twenty units would take 471 px of the 688 px stage. The 44-bed surgical ward expanded: its place table scrolls inside its column (999 px in 555) under a fixed heading | as H48 |
| H51 | A search over 400 patients and 1,000 devices | Search, sort and the first page computed in the browser: 0.2 ms median, 0.6 ms at most, over 400 patients; 0.4 ms and 0.7 ms over 1,000 devices (synthetic rows of the lists' own shape). The two-week run's Patients list (135 rows) searched and redrawn in 8 ms | as H48 |
| H52 | A 300-resource record graph | 301 nodes laid out by vis-network with the viewer's settings (Barnes-Hut, overlap avoidance, 400 iterations): 0 overlapping nodes or labels with only the patient labelled; 889 overlapping pairs with every node labelled. Stabilised in 1.4 s | as H48 |
| H59 | Budgets on the four-week whole hospital | First open 0.48 s cold (97 files, 16 MB); a seek 81 ms median, 129 ms at most; each list opens in 11–42 ms and searches in 2–19 ms, Activity (732 entries) in 95 ms. At 1100 × 760 nothing overlaps and the page does not scroll | as H48, the pane in view |

## After the review of part 2 (R1): the viewer fixes in a real browser — 11 December 2026

The in-app browser against local servers: a NATS broker started with the new logins
(`deploy/helm/wardsim/files/nats.conf`), the engine and the API logging in as themselves, the
viewer's dev server. A run of `hospital-two-weeks-plain` (seed 11) was created and started from the
viewer, which opened it live; the checks below used it live, then finished.

| Fix | What was done | What was seen |
|---|---|---|
| A1, A7 | Created and started from the viewer | The viewer joined the run from the partial index on disk and followed it; no answer the size of the hospital crossed the bus |
| U6 | Following live, selected an event in Activity and pressed "Move the playhead to it"; then opened `?live=1&t=3600` | Following stopped ("Return to live"); the shared link opened at 01:00 on 1 March, not at the head |
| U7, U8 | Played the finished run at a minute a second for 6.06 s | The playhead moved 333 simulated seconds (55 a second, not stuck at whole seconds); 14 address writes in the 6 s, against about 120 before (within Safari's 100 in 30 s) |
| U1 | Record lens at 13:53 on day 1; went back an hour within the session; then opened that moment fresh | The 260 board cells seeked back to were exactly those of the fresh open |
| U2, U14 | Searched the Patients list ("emergency": 24 of 36), then opened Staff | Staff's search was empty; the Staff list shows each Practitioner's name from the record |
| U15 | Opened a patient's record page, selected three resources in turn | No graph canvas was created again; the selection moved |

**Found while checking, and fixed:** following live, a list showed nothing — my U18 change held its
rows from the moment it was drawn, which was before any had come. A held list that held nothing now
takes what comes, and while following live it takes the latest every 10 seconds rather than never
(test in `Lists.test.tsx`).

## R2: the viewer after Sam's notes (11 December 2026)

A local stack (NATS with no logins, the engine and API on this branch, Vite), a run of
`hospital-two-weeks-plain` at an hour a second watched live, then replayed; the browser pane at
800 pixels wide.

- **Colour (V1).** Acuity discs red to blue with their numerals; free places green, held ones dark;
  devices in use dark, free green; staff dots likewise. A first version coloured every place in the
  state `clean` yellow, because the rule matched "clean" as well as "cleaning": content's states are
  `clean` and `dirty`, and cleaning is work on a place. Corrected: `dirty` tan and hatched, a free
  place with work in hand yellow.
- **Selection (V2).** The pressed lens, view and size buttons are filled; a clicked bay is ringed
  in the accent; the selected row of a list and of a record page's resources is tinted, bold and
  barred.
- **The detail panel (V3, V4).** A heading band with the trail and a coloured kind; facts as a
  ruled table; "Open the record" and "Their Patient resource" above the patient's lists.
- **The trail (V5).** On a record page, two picks: the trail read "Deborah Kelly › Encounter ›
  ServiceRequest", with "← Back to the patient" under it. Before the fix it read "1 ›
  ward-case-…", scrolled out of sight, and was reset by every pick.
- **A layout defect older than R2, fixed:** with the operator's bar the page has four bands and
  its grid three rows, so the bar took the growing row and a large empty band opened above a
  record page.
- **Found and not fixed (V6):** watching live, a record page and the activity lists are empty —
  the live index has no lookups until the run finishes. A finished replay of the same run shows
  them. Logged in `CHANGES_NEEDED.md` §12.2.

## Part 2.5 (M13): two examples to follow in the viewer (11 December 2026)

A finished two-week run of `hospital-two-weeks-conditions` (seed 2532577722409446, drawn and
recorded; run `run-20261212-002928-01a203`, made through the engine host with no record server; the
bundle and its view index built in 142 s). The two examples the plan asks for were found in its log
and read through, entry by entry:

- **The ward's own rule (Sam's story).** `community-adults-conditions/emergency-arrivals/9`: became
  the medicine team's in the emergency department at day 1 10:29 and waited seven hours to be taken
  up (nobody acting), lay on `medical-ward-4` (the ward with its own rule) from 22:10; on day 9 the
  declaration that they could leave waited for the ward's own physician (`waiting_for
  why=qualification_outside_team`, 10:04), was made at 10:22, and they left at 17:00. In this seed no
  patient was both placed outside their service and on that ward: the two halves of the story arose
  separately (placement outside the service is rare in the shipped hospital, `M12-scenarios.md`).
- **Worsening at night, found late, answered late.**
  `community-adults-conditions/emergency-arrivals/0` on `surgical-ward-1`: began to worsen at day 3
  20:16 (truth only); seen at 23:29 at level 3.2, a worry, and no call made; reached the calling
  level at 00:16 unseen; observed next at 03:30 at 7.2, called; the responder took them in hand at
  04:07 — four hours after the level called for a response.

**The browser check (after M13, once the preview entries were added).** The API and the viewer
against this run's folder (no engine: `/api/sim/state` and `/api/sim/clock` answer 500, as they
should with nothing live), the browser pane at about 1024 pixels.

- **The ward's own rule.** Day 9 10:10, `emergency-arrivals/9` selected: the panel's
  "Responsibility and loose ends" reads *Responsible: medicine-team-1 · inpatient-physician day-3*,
  and "Waiting for" reads *ward-round (10h 54m: qualification, role inpatient-physician, needs
  advanced-cardiac-life-support)* — the team's physician cannot declare them ready; the ward's own
  must.
- **Worsening at night.** Day 4 03:00, `emergency-arrivals/0`, Truth lens: *Responsible:
  surgery-team-1 · inpatient-physician night-1* (the night cover); *True course 6.7 now; last
  observed 0, 0, 3.212* — past the calling level for nearly three hours, unseen. *Open loops:
  look-at-result:laboratory-test (message, open 73h 45m)*. At 04:10: *7.8 now; last observed 0,
  3.212, 7.229*, and the activity list has *treated — how hold, level 7.843 … rapid-response-1* at
  04:07. Under the Record lens the panel shows the patient's record and nothing of the true course.

**Found, not fixed** (`CHANGES_NEEDED.md` §15.5, §15.6): the panel's activity list shows the last
twelve entries, and a ward patient's routine dues crowd out the trigger and the call that matter;
and the wait reason shows the last `waiting_for` entry for the step, here the general
"qualification" rather than the more telling "qualification outside team" logged alongside it.

**Both fixed after M13, and checked again in the browser.** The night patient's activity list at
04:10 now reads, newest first: the response written, *treated*, the observation written, *call
made*, *trigger* at 7.2, *observed*, *level crossed* at 00:16, the 23:29 observation, *call not
made*, *trigger* at 3.2 (a worry), *observed*, and *worsening* at 20:16 — the whole night, with
"Show every change" for the rest. The first example's wait now reads *qualification outside team,
role inpatient-physician, needs advanced-cardiac-life-support, team medicine-team-1*.

## Part 3 (H64): a configuration chosen in the viewer — not checked in a browser (15 December 2026)

The plan asks for the viewer's create form to offer a configuration, checked once in a browser.
It was not checked in a browser: the viewer reaches the engine through the API, the API through
NATS, and no NATS server is installed on this machine (the compose stack was not started, as
before). The operator bar's new **Configuration** list — empty and disabled for a manifest no
configuration can stand in for, listing those that can for one that can, and sent with the run
it creates — is covered by `ui/src/viewer/operatorConfiguration.test.tsx`; the engine side by
`test_run_sets.py`. To check by hand: run the stack, choose `hospital-two-weeks-conditions`, and
the configurations under `content/configurations/` that extend its packages are offered.
