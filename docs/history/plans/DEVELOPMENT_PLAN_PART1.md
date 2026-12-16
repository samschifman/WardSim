# WardSim Full Hospital — Development Plan

Companion to [`ARCHITECTURE.md`](../../ARCHITECTURE.md) in this folder. It says in what order the
simulator described there gets built, and what happens to the v0.5 code on the way. The
architecture document deliberately says neither ([`DECISIONS.md`](../../DECISIONS.md) §7).

Written 8 December 2026, after reading the handoff, the architecture draft, the decisions and
plan notes, the research register and tables, and the v0.5 code.

**Style.** The phases are the **build order and the unit of a checkpoint commit. They are not units
of review** — there is one review, after H26 (§0). Each has a one-line **Goal**, a **Tasks**
checklist, **Acceptance** (how to prove it is done), the **risk it retires**, an explicit
**Depends on**, and a rough **Size** — `S` ≈ a day-equivalent or less, `M` ≈ a few, `L` ≈ a
week-equivalent. Same conventions as the v0.5 `docs/DEVELOPMENT_PLAN.md` (v0.5; at the tag `v0.5.0`),
whose phases 0–14 are complete.

**Numbering.** Phases are `H0`–`H26` (H for hospital) so they never collide with the v0.5
phases 0–14 in commit messages or history. **The whole plan is built on one
branch, `full-hospital-expansion`,** with a local checkpoint commit per phase; it merges to `main`
with `--no-ff` once, after Sam's review (§0). The house convention of a branch per phase is set
aside for this plan: 27 merges would be 27 approvals.

**Status marks** are carried from `DECISIONS.md`: **[D]** decided by Sam, **[P]** proposed,
**[A]** working assumption, **[O]** open. Where a phase rests on something not fully decided,
the mark is shown. Decisions taken while writing this plan are in §2 below and recorded in
`DECISIONS.md`.

> **Before starting work, read §0.** The phases are a build order, not a schedule of review gates:
> build H0 to H26 straight through, commit locally at each phase, never push or merge, log
> assumptions rather than stopping to ask, and hand Sam **one** change set at the end.

> **Implementers:** the shapes, mechanisms and choices are pinned in `ARCHITECTURE.md` — §5
> kernel, §6 world, §7 content, §8 plug-ins, §9 truth/record/FHIR, §10 interfaces, §11 a run,
> §15 testing, §16 the seven choices. Do not invent alternatives. **All FHIR work follows
> [`FHIR_COVERAGE.md`](../../FHIR_COVERAGE.md) and the existing FHIR Guide (`docs/FHIR.md`; v0.5; at the tag `v0.5.0`) — no code
> is used until it has been verified against a terminology server.** **All numbers come from
> `research/parameter-register.csv`,** each carrying its confidence; nothing is hard-coded.

---

## 0. How this plan is worked

Sam set these out on 8 December 2026 and sharpened them on 9 December. They override the habits a
session would otherwise default to, and `CLAUDE.md` has been rewritten to match. They are recorded
in `DECISIONS.md` §14.9–§14.11 and §17. In his words: "I have had problems in the past where the
model builds a small amount of code, then asks for a review, and then builds another small amount
of code. … I want the model to make as much progress as possible and then let me review the larger
change sets at the end."

### 0.1 One review, at the end

**Build H0 to H26 without stopping, then hand Sam one change set.** There is no review after a
phase, after a Part, or at a milestone. The only planned stop in this whole plan is the hand-over
in §0.6, after H26's work is done and before anything is pushed, merged or tagged.

- A phase's **Acceptance** list is a **self-check**. Run it, write the result in `PROGRESS.md`
  (§0.5), commit, start the next phase.
- **Never ask "shall I continue?"**, never ask Sam to look at something before going on, and never
  end a session by offering a choice of what to do next. The next thing is the next phase.
- Milestones (§7) are progress markers for the record. Nothing waits at one.
- The **[P]** and **[A]** lines the plan rests on (§9) are built on as they stand. They are listed
  for the review, not raised before it.

### 0.2 Commits: local checkpoints, nothing leaves the machine

- **One branch for the whole plan: `full-hospital-expansion`.** Never work on `main`.
- **Commit locally after each phase passes its self-checks** — one checkpoint per phase, more if a
  phase is large. Message prefix `H<N>:`; end with the `Co-Authored-By` line from `CLAUDE.md`. Run
  `make ci` first and keep it green. The first checkpoint, in H0, commits `docs/`
  itself, which until then exists only in the working tree.
- **Never push. Never merge to `main`. Never tag. Never rewrite or delete history.** Each of those
  needs Sam's explicit approval, and none is asked for before the review.
- Local commits are what make a long unattended run safe: there is history to review phase by
  phase, a damaged working tree loses at most one phase, and Sam can still discard the whole branch.

### 0.3 When a question comes up: assume, log, continue

Pick the most defensible answer. Append it to `DECISIONS.md` with an **[A]** mark, the date, the
reasoning, and what would change if it is wrong. Add a row to `docs/ASSUMPTIONS.md`
(created in H0). Carry on. The full list is presented at the review, so Sam can see exactly what
was decided on his behalf.

**Where an assumption would be expensive to unwind,** put it behind a plug-in interface or a
setting, so the other answer stays a configuration change rather than a rewrite. The plug-in
mechanism (H7) exists partly for this.

### 0.4 When something goes wrong: take the fallback, log, continue

None of these is a reason to stop.

| What happens | What to do |
|---|---|
| **An early check (H1, H4) finds against a recorded decision** | Take the fallback the phase names in advance. Keep the original behind a seam or a setting. Record the finding and the fallback in `DECISIONS.md` as **[A]**, flagged **"contradicts a decision"**, and put it at the top of the review. Update `ARCHITECTURE.md` to describe what was built |
| **A phase's acceptance cannot be fully met** | Record exactly what passes and what does not in `PROGRESS.md`, with the reason. Go on with everything that does not depend on the failing part. Come back to it if a later phase makes it tractable |
| **Something needs Sam** — a credential, a token scope, an agreement, a decision only he can make | Build up to that point, leave a clearly marked stub or setting, log it under "needs Sam" in `PROGRESS.md`, and continue with the rest |
| **Scope Sam has deferred** — the depth of access control (decision 4), the dataset applications (decision 6) | It is not in this plan. Do not build it and do not ask about it. Leave the seam the phase describes |
| **A tool, a container or a test environment fails** | Diagnose it and work around it. Infrastructure trouble is ordinary work |

**The only reasons to stop before the end:**

1. **Something unsafe, outward-facing or irreversible** would be needed to go on: anything leaving
   this machine, or destroying data that cannot be reproduced.
2. **No workable path exists** — an early check fails, its fallback fails too, and nothing later in
   the plan can be built without it. Before stopping, finish every phase that does not depend on
   the blocked one.

If a stop is forced, say what is blocked, what was tried, and what has been built around it — and
ask one question, not a list.

### 0.45 Assume it works; do not stop to measure

Sam, 9 December, mid-build: assume infrastructure performs acceptably and get on with development.

- **No live measurements and no stand-up-a-server experiments** unless something actually fails.
  Where a phase asks for a measurement (a soak, a throughput figure, a benchmark), build the thing,
  note the figure as not measured in `PROGRESS.md`, and move on.
- **Unit tests and `make ci` stay.** They are quick, and they are how an unattended run checks
  itself. Run `make ci` once per phase before the checkpoint commit, not after every edit.
- Tests that need a running server (marked `integration` or `nats`) are written but need not be
  run during the build.

### 0.5 Keeping the run going across sessions

A run this long will span many sessions. A new session must be able to pick up without asking Sam
anything.

- **`docs/history/PROGRESS.md`** (created in H0) is the running record: one section per
  phase with its status, the result of each acceptance check, the checkpoint commit, fallbacks
  taken, and anything left under "needs Sam". Update it before each checkpoint commit.
- **A session that starts mid-plan** reads `PROGRESS.md`, `ASSUMPTIONS.md` and `git log`, finds the
  first phase not marked done, and continues from there. It does not ask where to begin, and it
  does not re-ask a question an earlier session already assumed an answer to.

### 0.6 The hand-over

When H26's work is done — everything except pushing, merging and tagging — write
`docs/history/reviews/REVIEW_PART1.md` and stop. It holds:

- what was built, phase by phase, with each acceptance result and its checkpoint commit;
- **every finding that contradicts a recorded decision**, and the fallback taken — first;
- the full assumptions list;
- anything not done, or stubbed, and why; and everything under "needs Sam";
- how to run it: one command to bring the stack up and one to start a run;
- what is waiting for his word: the push, the merge to `main` with `--no-ff`, and the `0.6.0` tag.

---

## 1. Sequencing principle

1. **Settle the four risks first.** Each of the early checks in `PLAN_NOTES.md` §3 is scheduled
   before anything depends on its answer (H1, H4).
2. **Build downward-outward:** kernel (knows nothing about hospitals) → the vocabulary a hospital
   is described in → the world (hospitals in general) → the record → the three interfaces.
3. **Then describe one hospital as content,** with an emergency department as the first unit and a
   stand-in behind every other service.
4. **Retire the v0.5 engine only once the new path carries a real run** (H22).
5. **Depth last.** Consequences, human limits and hidden truth each need a working run before they
   can be seen or tuned, so they come after the loop is closed.

Two rules from Sam shape this order and are worth stating plainly:

- **No unit's specifics may affect the core build.** Anything that matters only once a particular
  unit is modelled waits for that unit — including the restricted-dataset applications.
- **The simulator holds no notion of what good looks like.** Parameters are best-guess inputs;
  comparing a run with national figures is the external judge's work, not this repository's.

## 2. Decisions taken while planning (Sam, 8 December 2026)

| # | Question | Decision |
|---|---|---|
| 1 | How the new engine lands relative to v0.5 | **Parallel build, then one retirement phase.** New packages alongside `wardsim_sim`; `make ci` stays green throughout; H22 deletes the old path in one go |
| 2 | What the gateway refuses on an agent write | **FHIR validity only.** Malformed writes are refused; anything structurally valid is stored. The world's consequences are the only feedback. No domain validation in the simulator |
| 3 | The existing UI | **Not a priority.** Keep what is cheap to keep (run controls, clock, event timeline, FHIR browser); let the OR-specific views go dormant rather than fixing them. New views are not in this plan |
| 4 | EHR-style access control depth (open item 2) | **Deferred.** Everything before it assumes only that a caller presents an identity and that it is recorded. The depth is decided when the world model is real; not in this plan |
| 5 | What of the research comes into the repository | **Analysis scripts only.** They write their output to `working/`, which is already gitignored. No raw data files — the NIS, PhysioNet and MOVER agreements forbid redistribution |
| 6 | The dataset applications (open item 3) | **Deferred to the operating-room work.** To be raised again then. Surgery, recovery and transport stay labelled assumptions until it matters |
| 7 | Starting from a full hospital (`DECISIONS.md` §10 [P]) | **Its own phase, warm-up run producing a snapshot** (H19) |
| 8 | Calibration against the register | **External, with the judge.** This plan makes a best guess at parameters from the register and emits neutral measures. No calibration command, no register comparison, and no idea of a national figure inside the simulator |

Decision 8 means two edits to the architecture draft, recommended in H0: drop the "Calibration
check" row from §15, and rewrite §12's calibration paragraphs so calibration is named as external.

## 3. What happens to today's code

`PLAN_NOTES.md` §4 was written from a skim. Below is the same table corrected against the code,
with the rows that change marked **(corrected)**. Everything else in that table holds.

| Today | Fate | What the code says |
|---|---|---|
| `shared/wardsim_fhir` | Kept, **extended** (corrected) | Client, bundle builder, `terminology.py` (480 lines, still the rule), seed loader and wipe all survive. But `transaction()` is POST-style create via `urn:uuid`; the record batch needs **PUT-upsert with engine-assigned IDs**, and the gateway needs PATCH and DELETE forwarding. There is no `$validate` wrapper; the implementation guide phase needs one |
| `wardsim_contracts`: run state | Kept, **plus two additions** (corrected) | `IDLE → SEEDING → RUNNING ⇄ PAUSED → COMPLETED\|STOPPED` survives unchanged. "The clock is holding" is **not** a run state — it is a condition inside `RUNNING` and needs exposing separately on the control face. Loading a starting snapshot also needs a home in the lifecycle |
| `wardsim_contracts`: events | Replaced | `Event` is consumed by `persistence.py`, `nats_adapter.py`, the API stream router and `ui/src/types.ts` (a hand-maintained duplicate of the enum). CloudEvents ripples into all four |
| `wardsim_contracts`: commands | Retired | 6 command names, 6 body models, `COMMAND_BODY_MODELS`, `parse_command_body` |
| `wardsim_contracts`: scenario manifest | Becomes the disruption script format | `ScenarioManifest`/`TimelineEntry`/`EffectSpec`/`BranchSpec`. The `branches` idea goes with the commands |
| `wardsim_contracts`: metrics and scorecard | Measures kept **in idea only; the code is a rewrite** (corrected) | Most of `metrics_computer.py` (417 lines) is OR-specific — `_ORTracker`, turnover, utilization, first-case-on-time. The rest is scoring, which rule 1 forbids. Removing scores also deletes `RunScorecard`, `RunScorecardRow`, the `run_scorecards` table, `query_scorecards`, `/api/sim/scorecards`, and the UI's `RunComparison` and `CaseOutcomeDetail` |
| Engine: `clock.py` | Reworked into the kernel clock — **less work than feared** (corrected) | **There are no SimPy generator processes anywhere in the engine** (verified: no `env.process`, no `yield`). `schedule(delay, callback)` is already the house style, so Choice 1 costs nothing to adopt. Two real changes: the run loop takes **one event at a time** via `env.step()`, so "all events at this instant, then settle" needs a drain loop; and the wall-clock pacing machinery (`factor`, `pace_deadline`, `_wake`) demotes from the default to the optional quiet speed. The threading model — clock on its own thread, `RLock` around the env, `schedule()` safe from any thread — survives, and is what lets the gateway inject at the current instant |
| Engine: run lifecycle and state machine | Kept, **minus the recorder's share** (corrected) | `SimEngine` is also the event emitter and DB writer; those move to the kernel recorder. `recover()` restores only clock and state — `main.py` already warns a recovered run cannot continue. Snapshots make recovery real |
| Engine: timeline player and scenario runner | **Mostly retired; `timeline.py` is what survives** (corrected) | Of `scenario_runner.py`'s 723 lines, about 80 are timeline firing and guard conditions. The rest — command dispatch, apply-time result waiting, label refs, metrics, scorecards, seeding — retires with the commands. The piece that carries into disruption scripts is **`timeline.py`**: the `T-Nd` / `T-{param}h` offset grammar and resolver |
| Engine: effect verbs | **The protocol survives; the verbs do not** (corrected) | The 12 verbs are wired to the `EffectVerb` enum, `event_mapping.py` and the metrics computer, and they write **one resource per HTTP call** (`update()` even does a read-modify-write round trip). The new write path is engine-assigned IDs in one transaction per instant — a different thing, not a refactor. What is worth keeping is the **`FHIRBackend` protocol and `DryRunFHIRBackend`**: a clean seam for running the whole engine without HAPI |
| Engine: built-in command handlers | Removed; **and a feedback channel goes with them** (corrected) | `builtin_handlers.py` also holds validation with explanatory rejections — `_check_or_overlap`, slot-busy, surgical deadline. Under decision 2 that is deliberately gone, not overlooked. `_build_lifecycle_events` is a hand-rolled chain of OR steps and is the best existing sketch of what an OR chain contains; H1 captures it on paper before the file dies |
| Engine: metrics computer | Becomes general measures (rewrite, see above) | |
| Engine: persistence | Run list stays in Postgres; the log moves to the bundle — **with one knock-on** (corrected) | `query_events` feeds `wardsim.query.*` → `/api/sim/events` → the UI timeline. If the log moves to files, that live read path needs a source: the recorder keeps an in-memory tail for live consumers, and the bundle is the durable record |
| API: control, stream, health | Kept and extended | |
| API: read-only FHIR proxy | Becomes the gateway — **a build, not an edit** (corrected) | 51 lines, GET only, and it creates a **new `httpx.AsyncClient` per request** (no pooling — it matters for a write-heavy gateway). No POST/PUT/PATCH/DELETE, no conditional writes, no transaction bundle posted to the base, no identity |
| API: command endpoints, MCP server | Retired — **watch the routing** (corrected) | `mcp_server.py` is 998 lines and is mounted at the **root**: `app.mount("/", mcp_server.McpMount(app))`. Removing it changes route resolution and 404 behaviour, so H22 needs a routing test |
| UI | **Kept compiling, not kept working** (corrected, decision 3) | Content-agnostic and worth keeping: run controls, clock, event timeline, the FHIR browser pages. Going dormant: `OrTimeline`, `OrBoard`, `UtilizationHeatmap`, `CareTeamPanel`, `MetricsBar`/`MetricsCharts`, `RunComparison`, `CaseOutcomeDetail`, `ScenarioPicker` |
| Five scenario packs | Retired as packs | `scenarios/*/seed/*.py` is ~4,400 lines of hand-built FHIR and is a useful measure of how much FHIR one unit needs. `emergency_addon` already contains an ED-arrival sketch |
| Compose and Helm | Kept, **plus JetStream** (corrected) | JetStream is not enabled today (`command: ["--http_port", "8222"]`), and the event stream decision needs it |
| `docs/FHIR.md` | Becomes implementation guide source | |
| `docs/DOMAIN.md` | Kept and extended unit by unit | |
| Scenario authoring CLI and skill | Candidates for authoring unit definitions | `cli.py` is 333 lines: `scenario list\|new\|validate\|dry-run`. The `validate` and `dry-run` shapes carry over well to content |

**Tests.** 413 Python tests and 8 UI test files today. H22 removes on the order of 140 of them —
`test_metrics_computer` (32), `test_pack_loader` (16), `test_scenario_runner` (16), `test_effects`
(15), `test_event_mapping` (15), `test_mcp` (13), `test_builtin_handlers` (12), `test_headless_e2e`
(10), `test_perioperative_e2e` (9), `test_commands` (4) — and `test_timeline` survives in part.
Every phase from H0 keeps `make ci` green.

## 4. What is not in this plan

The agent system and the judge (separate work). Clinical consequences of delay, level B.
MCP. A paced clock between holds. The depth of access control (decision 4). The order of units
after the emergency department (`DECISIONS.md` §5 [D]: does not need deciding yet). New UI views.
Each is listed in §10 as something the design must not block.

---

## 5. Content packages and what defines a run

A hospital is a collection of wards and services with given amounts of resource; the patients who
come through it are a separate thing; how realistically the people in it work is a third. Sam put
it on 9 December 2026 as: point the simulator at a hospital package and a patient population
package, give it a random number generator with or without a seed, and let it play out.

That is the right factorisation, and the architecture already leans towards it —
`ARCHITECTURE.md` §11 described a run as a set of separable inputs, and the decided rule that **journeys ask for
services, not units** is precisely what lets a population run against a hospital it was not written
for. But a hospital package, a population package and a seed do not cover everything. **Four things
do**, three of them packages and the fourth the thing you actually point the simulator at.

> **Revised 9 December after an independent review of this section.** The three-package shape
> stands. What changed: three shared vocabularies rather than one; model parameters separated from
> register rows; the behaviour package narrowed; stand-ins explicit; snapshot compatibility
> loosened for population and behaviour; the archive format dropped. Every change is **[P]** and is
> recorded in `DECISIONS.md` §16. `ARCHITECTURE.md` is at draft 5 to match.

```mermaid
flowchart LR
  SV[/Shared vocabularies<br/>services, patient needs, roles/]
  HP[Hospital package<br/>what the building is]
  PP[Population package<br/>who comes through the door]
  BP[Behaviour package<br/>how staff work and document]
  RM{{Run manifest<br/>+ seed, length, start date,<br/>disruptions, snapshot, overrides}}
  RUN((Run))
  SV -.->|offers, reads needs, staffs roles| HP
  SV -.->|requires, draws needs| PP
  SV -.->|keys by role| BP
  HP --> RM
  PP --> RM
  BP --> RM
  RM --> RUN
  RUN --> RB[Run bundle<br/>manifest copy, resolved parameters,<br/>log, measures]
```

| Package | What it answers | Holds |
|---|---|---|
| **Hospital** | What is this building, and what does it have? | The services it offers; unit definitions (kinds of place and capacity, roles, chains, ordering rule, time limits, documentation templates, measure definitions, conversation entries); the hospital definition (how many of each unit, how large, how staffed, travel times); equipment counts; roster patterns and the staffing establishment; the stand-ins it **explicitly declares**, each with its drawn time; and any pack code. Its parameters are step durations, stand-in times, and failure and absence rates |
| **Population** | Who comes through the door, and what do they need? | Journeys as sequences of services with their branch shares; arrival curves **and absolute volumes**; acuity shares; clinical-course distributions as the **medically necessary** time; background patients; the booked-demand shape; and how patients themselves behave — not attending, and the curve by which the chance of leaving rises with the wait |
| **Behaviour** | How realistically do the staff work and document? | Which implementation is bound to each staff-facing plug-in (staff rules, response, conversation, documentation, charting), the consequence level, and their parameters keyed by role — response times, interruption rates, alert override, handoff omission, workarounds, documentation divergence, charting frequency |
| **Run manifest** | Which of the above, with what luck, for how long? | The three packages by **id and content hash** (a version is a human label; the hash is the identity); the seed, or an instruction to draw and record one; the run length; the **start date**; which disruption scripts to apply; which starting snapshot, or a warm-up **of a stated length**; clock settings (tail, maximum hold, quiet speed) and access settings; any parameter overrides; and any measures wanted beyond those the unit definitions already name |

### 5.1 Behaviour is its own package, for one reason

It is the most interesting experimental axis there is: same hospital, same patients, but a record
that lags and staff who look at the board every fifteen minutes rather than noticing work at once.
If that is not separately addressable, the experiment is an edit instead of a selection.

The earlier argument that the human-factors numbers are "about people in general" does not survive
the register: its rows are ICU nurses, emergency physicians, and handoffs "without a structured
tool". So a behaviour package is **not** hospital-independent. It declares the role vocabulary it is
written against, and loading checks the hospital staffs those roles.

The boundary against content, restated so it will hold:

- **Any package may contribute implementations** to the plug-in registry. `ARCHITECTURE.md` §7.3's
  own example is a hospital's pack code carrying an unusual ordering rule.
- A unit definition **names** a behaviour from a vocabulary ("sickest first"). The behaviour package
  **binds** each name to an implementation and sets the human-factor parameters. A name only pack
  code implements, and the behaviour package does not bind, resolves to that implementation.
- Of the ten plug-ins, the behaviour package binds five and the consequence level. **Arrivals** and
  **clinical course** are bound by the population package, whose parameters they take. **Clock
  pacing** and **access** are run-manifest settings.

### 5.2 Three shared vocabularies, owned by no package

Two packages cannot agree on a vocabulary that one of them owns. Each of these is a **shared,
versioned** artifact under `content/vocabulary/` — in practice a code system that the
implementation guide documents for free.

| Vocabulary | Who uses it | Why it cannot be left out |
|---|---|---|
| **Services** | Population requires; hospital offers | Already in the design. Reaches the record as HealthcareService |
| **Patient needs** | Population draws; the hospital's chains read | `ed_admission_rate` is drawn by the population, but the disposition step is a gateway in the hospital's chain. "Sickest first" is named by the hospital and reads an acuity scale the population owns. Case duration is keyed by a procedure the population names. Without a shared name, the first such gateway puts a field named for one unit into the engine — the failure this rebuild exists to avoid |
| **Roles** | Hospital staffs; behaviour keys parameters by | A behaviour package that says "nurse" is otherwise silently written for one hospital |

Loading checks all three and **refuses** a gap. **It does not invent a stand-in:** an invented
stand-in needs a drawn time that no package owns, and that number would end up in the vocabulary or
the engine. Stand-ins are declared by the hospital package.

Measures that must mean the same thing in two hospitals are defined between **named points** carried
by services and journeys in these vocabularies, not between steps private to one unit definition
(`ARCHITECTURE.md` §12).

### 5.3 Model parameters are not register rows

The first version of this section said a parameter may be set by exactly one package, and that a
register row fitting no package is an outcome. Assigning all 82 rows showed both are aimed at the
wrong thing. A register row is a **measured quantity**; a model parameter is something the engine
**draws from**. They map many-to-many.

- Every model parameter has a **kind** — step duration, stand-in time, rate curve, volume, share,
  response delay, divergence rate. General kinds; none names a unit.
- **The kind fixes which package may carry it**, so two packages cannot set the same parameter and
  no precedence rule between packages is needed.
- Every model parameter records the register rows it **traces to**.
- Every register row has one **role**. The assignment below is the starting point for
  `research/register-roles.csv` (H0); it is a research-side file and never loaded by the engine.

| Role | Rows | Count |
|---|---|---|
| **Input — population** | `arrivals_by_hour`, `arrivals_by_weekday`, `seasonal_variation`, `triage_level_shares`, `ed_admission_rate`, `discharge_disposition_shares`, `postop_icu_rate`, `elective_emergency_mix`, `add_on_case_rate`, `no_show_rate`, `clinic_direct_admission_rate` | 11 |
| **Input — population, to be split first** | `journey_g1_branches` … `journey_g9_branches`. Each mixes branch shares (input), step timings (comparison figures) and, in G1, UK performance targets, which must not be loaded at all | 9 |
| **Input — hospital** | `nurse_patient_ratio_ed`, `nurse_patient_ratio_ward` (authoring-time inputs for sizing a roster), `pumps_per_bed`, `maintenance_interval`, `equipment_failure_rate`, `visit_length` | 6 |
| **Input — behaviour** | `page_response_time`, `message_response_time`, `alert_override_rate`, `workaround_rate`, `handoff_omission_rate` | 5 |
| **Stand-in input — hospital**, becoming a comparison figure once the unit is modelled | `boarding_time`, `bed_turnaround_time`, `turnover_time`, `transport_response_time`, `imaging_turnaround_ed`, `imaging_turnaround_inpatient`, `lab_turnaround_time`, `pharmacy_verification_time`, `pharmacy_delivery_time`, `discharge_delay_frequency`, `delay_duration` | 11 |
| **Comparison figure** — a run produces it; never loaded | `ed_los_discharged`, `ed_los_admitted`, `boarding_vs_occupancy`, `lwbs_rate`, `bed_occupancy_rate`, `discharge_hour_distribution`, `discharge_before_noon_rate`, `first_case_on_time_rate`, `day_of_surgery_cancellation_rate`, `pacu_hold_rate`, `pacu_hold_duration`, `pump_utilisation`, `referral_to_appointment_wait`, `followup_within_7d`, `followup_within_14d`, `transport_requests_per_bed_day`, `nurse_time_by_task_category`, `ehr_time_per_day`, `physician_patients_per_hour`, `cases_per_room_day`, `visits_per_clinician_day`, `equipment_search_time`, `discharge_delay_causes`, `cancellation_reasons` | 24 |
| **Contested — a ruling is needed per row** | `los_by_service`, `los_distribution_shape`, `pacu_los`, `case_duration_by_procedure`, `duration_distribution` (population, as the medically necessary time keyed by need); `intrahospital_transfer_rate` (population for clinically needed moves; capacity moves are produced); `unplanned_absence_rate` (hospital); `interruptions_per_hour_nurse`, `interruptions_per_hour_physician` (behaviour, as a background rate only — messages and pages produce the rest) | 9 |
| **Not modelled, or no home** | `readmission_30d_by_condition` (no run produces it; a population input if return visits are ever modelled), `recall_frequency` (a random outside event; disruption scripts are timed), `alerts_per_clinician_day`, `after_hours_ehr_time`, `complacency_effect_size`, `verification_rate_change`, `rule_review_time` | 7 |

Three rules follow.

1. **An elapsed total is not an input where part of it must emerge.** `los_by_service` is measured
   from admission to discharge, which includes the discharge delay that design rule 4 says the chain
   produces. Loading it and then adding the emergent delay counts the delay twice. The input is the
   medically necessary time; the row is a comparison figure for the sum.
2. **A stand-in input changes role when its unit is built.** The phase that replaces a stand-in
   moves the row to "comparison figure" and adds the step durations that replace it.
3. **A register row is needed for the curve of leaving against the wait.** H21 relies on it and the
   register does not have it. `lwbs_rate` is its comparison figure, not its input.

### 5.4 Volume, variants and overrides

**Volume belongs to the population.** The register holds arrival *shares* and no absolute level. The
population states it (arrivals a day, booked cases a week) and says what size of catchment it is
written for. A hospital of a different size then faces the same demand, which is the experiment.

**Variants.** A package may **extend** another and state only what differs, so "this hospital with
two more operating rooms" is a few lines, and "differs in exactly one thing" can be checked rather
than asserted.

**Overrides.** A run manifest may override any parameter; the override is recorded with the value it
replaced. Sensitivity sweeps — which the register itself asks for on `seasonal_variation` — are
done this way.

**The resolved parameter set** — every parameter after extension and override — is written to the
run bundle with its own hash. That hash and the seed are the identity of a run.

### 5.5 What the factorisation buys

Each of the project's natural experiments becomes one line of a run manifest rather than an edit to
a blob:

| Experiment | Changed |
|---|---|
| Does the agent system improve things? | The agent system only — hospital, population, behaviour and seed held fixed |
| How does this hospital cope with a different case mix? | The population package, from the same starting snapshot |
| How does it cope with a surge on day three? | A disruption script |
| Does a hospital with two more operating rooms do better? | The hospital package |
| Does a hospital whose record lags need agents more? | The behaviour package |

Each patient draws from their own stream keyed by a stable identity, and **each draw within it is
named** (H5): the clinical course, the duration of this step. So the same population delivers the
same patients with the same luck to every hospital it is run against, and to a baseline run and an
agent run alike, even when the order of a patient's steps differs. Sequential draws from a
per-patient stream would not give that.

**The factorisation is the experiment matrix**, and it also gives a stronger test of design rule 9
than a string search: running one population against two hospital packages that **divide the work
differently** proves the engine knows no particular hospital. A larger copy of the same hospital
proves much less.

### 5.6 Seed, format and snapshots

**The seed.** "With or without a seed" is honoured as: an unseeded run **draws one and records it in
the manifest copy written to the run bundle**, so every run is replayable after the fact.
Determinism is a property of the recorded manifest, never of whether the operator typed a number.

**Packaging format.** Directories, hashed, with the hash recorded in the run bundle. **No archive
format and no `pack`/`unpack` commands:** the repository is the distribution, and an archive of
someone else's package is mainly a way to run their code. A package may carry code, so loading one
is running its code.

**What a snapshot may be loaded under.**

| Changed since the snapshot was taken | Loading | Why |
|---|---|---|
| Hospital package, or a vocabulary version | **Refused** | Every entity in the snapshot refers to that structure |
| Population package | **Allowed, recorded** | A population governs who arrives next. Patients already in the building carry their whole drawn course in the snapshot. A new case mix arriving at a normally busy hospital is the experiment; warming up under the new population gives a different one |
| Behaviour package | **Allowed, recorded** | State saved by a plug-in whose implementation changed is dropped, and the record says so |

The warm-up runs for a length the manifest states. The engine never tests for a level of occupancy —
that would be a target inside the simulator.

### 5.7 What it costs

The first version of this section called the factorisation almost free. It is not.

- **Calibration is joint.** Rows marked Assumed are tuned on a particular triple. A population tuned
  against one hospital is uncalibrated against another: packages are separable mechanically, not for
  validity. The bundle records the triple; whether it was ever tuned is the judge's knowledge.
- **The vocabularies become the central coupling.** Each new unit changes them, and every package
  written against them must be revalidated.
- **Adding a unit is more than "writing a description".** It is coordinated edits to the
  vocabularies, the hospital package, the population package and usually the behaviour package. The
  claim that holds is narrower: none of it touches the engine.
- **H8 fixes the package and parameter schema before H9–H12 know what parameters exist.** So H8
  builds only what makes the rule-9 test possible — the directory split, the manifests, the three
  vocabularies and their checks, parameter kinds, hashes — and **extension and overrides wait for
  H18**, when real content exists to shape them.

In phases: H0 gains the vocabulary directory and the register-roles file; H5 gains named draws; H6
the resolved-parameter hash; H8 changes shape but stays `L`; H12, H16, H18, H19 and H21 each change
a few lines. No new phase, and no change to the build order.

---

# Part A — Groundwork and the early checks

## Phase H0 — Branch, layout, tooling, and the research scripts
`Size: S–M` · `Depends on: —`
**Goal:** the new tree exists, empty but wired into CI, and the research that feeds it is in the
repository on terms that respect the data agreements.

**Tasks:**
- Work on `full-hospital-expansion` (§0.2). Bump the workspace, `wardsim_contracts.__version__` and
  `ui/package.json` to `0.6.0` as the development line.
- Create the new layout, each package empty but importable, SPDX-headed and type-clean:
  - `engine/wardsim_kernel/` — clock, randomness, truth store, recorder.
  - `engine/wardsim_world/` — facility, people, patients, work, demand, placement, disruptions.
  - `engine/wardsim_plugins/` — plug-in interfaces, registry, defaults, contract tests.
  - `engine/wardsim_content/` — content schemas, loader, validation. Knows no hospital.
  - `content/` — **package-oriented, per §5 above**: `content/vocabulary/` (the three shared
    vocabularies: services, patient needs, roles), `content/hospitals/<id>/`, `content/populations/<id>/`, `content/behaviours/<id>/`
    and `content/disruptions/<id>/`, each package a directory with its own manifest. A `runs/`
    directory holds run manifests.
- Add the four `engine/*` packages to `[tool.uv.workspace] members`, to `mypy shared services`
  (becoming `engine shared services`), to `[tool.pytest.ini_options] testpaths`, and to the ruff
  `src` list. Extend `scripts/check_license_headers.py` coverage to `engine/` and `content/`.
- **Wire the new packages into the container build**, not only into CI: the engine image's
  Dockerfile and the compose build context must copy `engine/` and `content/`, or nothing built
  from H2 on can run in the stack.
- Toolchain note: CI pins Python 3.12 and Node 20. This machine has Node 26 and no system
  `python3.12`; `uv` supplies Python. If the UI toolchain misbehaves on Node 26, record it and pin
  with the project's own tooling rather than stopping.
- Import the analysis scripts from the Agentic-Healthcare folder into
  `docs/research/analysis/`, with SPDX headers, ruff- and mypy-clean. Each script
  takes its raw input from a path given on the command line and writes **only** to `working/`.
  **No raw data files are committed** (decision 5). Add a `README.md` naming, per derived table,
  which source it came from, the licence or agreement, and how to re-download it.
- Write `docs/research/register-roles.csv` from the table in §5.3: one line per
  register row giving its **role** (input, stand-in input, comparison figure, not modelled), the
  package kind that may carry it, and a note where a ruling was needed. Split each journey row into
  its branch shares, its step timings and anything that is a target. Add the missing row for the
  curve of leaving against the wait, marked Assumed until researched. Research-side only; the engine
  never reads it.
- Create `docs/ASSUMPTIONS.md`: the running list §0 requires, one row per
  assumption made while building — date, phase, the question, the answer taken, the reasoning, and
  what would change if it is wrong. Every **[A]** appended to `DECISIONS.md` gets a row here too.
- Create `docs/history/PROGRESS.md`: the running record §0.5 requires, one section per phase.
- **First checkpoint commit** (§0.2): `docs/`, the `CLAUDE.md` change and this
  phase's work. Local only.
- Start `docs/guides/STRESS.md` — the reporting checklist from the STRESS guidelines, with
  each item marked as "produced by" (the register, the run bundle, this plan) or "to do".
- *(Done while planning, 9 December: `ARCHITECTURE.md` was taken to draft 4 — calibration made
  external per decision 8, and §7/§11 rewritten around content packages per §5 — and then to draft 5
  after the review of §5. Nothing left here.)*

**Acceptance:** `make ci` green with the four empty packages present. `ASSUMPTIONS.md` and
`PROGRESS.md` exist; the first is empty and the second records this phase. The design documents are
in a local commit, and nothing has been pushed. `register-roles.csv` has exactly one role for each of the 82 register rows. Every analysis script runs
from a documented raw input and reproduces the committed derived table byte-for-byte into
`working/`. `git status` is clean after running them all. No file under 10 MB rule needed — there
are no data files. *(The scripts and raw inputs are on this machine, checked 9 December:
`~/DEV/my_proj/Agentic-Healthcare/research/pass2/analysis/` and `…/pass2/tables/_inputs/`, about
230 MB of inputs. Read them from there; copy only the scripts. If a script cannot be reproduced
byte for byte, record which and why in `PROGRESS.md` and continue — §0.4.)*
**Retires risk:** tooling drift between old and new trees; accidental redistribution of
agreement-bound data; the research becoming unreproducible once it leaves its original folder.

---

## Phase H1 — Three early checks: HAPI batch writes, gateway capture, and the step vocabulary
`Size: M` · `Depends on: H0`
**Goal:** the three risks that can be settled before any engine exists are settled, in writing.

> This is `PLAN_NOTES.md` §3 checks 1–3. Check 4 needs a clock and is H4. Nothing built here is
> kept; each check produces a findings document and, where it says so, a decision.
>
> **No check is a stop gate (§0.4).** Each has its fallback named below. If a finding goes against
> a recorded decision, take the fallback, keep the original behind a seam, log it flagged
> "contradicts a decision", and carry on to H2.

**Tasks:**
- **Check 1 — HAPI batch-write speed on our own setup.** Measure transaction-bundle throughput
  against the compose HAPI at realistic bundle shapes and sizes (1, 10, 50, 200, 1,000 entries),
  for both POST-create with `urn:uuid` and **PUT-upsert with client-assigned IDs**, and for a
  realistic mix of resource types. Record resources per second, per-batch latency distribution, and
  what happens to latency as the database grows over a simulated fortnight's worth of writes.
- **Check 2 — gateway change capture.** Stand a throwaway proxy in front of HAPI and push the
  awkward write forms through it: create, PUT update, conditional create, conditional update,
  PATCH, delete, and a transaction bundle mixing several. For each, establish whether the proxy can
  report the before state, the after state and the caller to the engine. List the forms it cannot,
  with the wording the real gateway would refuse them in. Answer Sam's open worry: state whether a
  HAPI interceptor would have been less work than a proxy, now that the awkward cases are known.
- **Check 3 — the step vocabulary against an operating room.** Write a **complete operating-room
  unit definition on paper** in the proposed chain format (`ARCHITECTURE.md` §6.1), without
  building anything: booked demand, the case chain through to turnover, the step that needs a room
  and a surgeon and an anaesthetist and a nurse and an instrument set *at the same time*, the
  schedule-order ordering rule, the time limit on a case not ready for its slot and its alternative
  path, documentation templates, measure definitions, and conversation entries. Draw the content of
  `builtin_handlers._build_lifecycle_events` and the five scenario packs into it before they are
  retired.

**Acceptance:** three findings documents under `docs/findings/`.
Check 1 states plainly whether one batch per simulated instant is viable at the estimated tens of
thousands of writes per simulated day. **Fallback if it is not:** the engine buffers record changes
and flushes them in one transaction **before any event is published to agents and before any
gateway request is served**, so instants no agent can observe are written together. This keeps what
the decision is for — agents never see a record that lags the world for technical reasons
(`DECISIONS.md` §4 [D]) — while changing how often HAPI is written to. H13 then builds the
buffered writer, with one-batch-per-instant kept as a setting.
Check 2 lists every write form as captured or refused, with wording. **Fallback:** a form the proxy
cannot capture is refused by the gateway, with that wording, and documented as a variation from
standard FHIR; the gateway stays a Python proxy unless capture fails for the three trigger
resources themselves, in which case H15 builds the change capture as a HAPI interceptor behind the
same internal contract.
Check 3 expresses every distinctive operating-room feature from `ARCHITECTURE.md` §7.1's left-hand
column using only the step, chain, demand, place and documentation vocabulary — or names the gap
and proposes the vocabulary addition. The gaps become tasks in H8 and H9; anything that cannot be
described at all is named as pack code. **Fallback:** there is always one — add to the vocabulary,
or name pack code. Do both without asking.
**Retires risk:** the three things `ARCHITECTURE.md` §16 says it is least sure of, minus the one
that needs a clock.

---

# Part B — Kernel

## Phase H2 — Kernel clock: hold, jump, leases
`Size: M` · `Depends on: H0`
**Goal:** a clock that jumps when nothing is in flight, holds when something is, and settles one
simulated instant at a time.

**Tasks:**
- Port `SimClock` into `engine/wardsim_kernel/clock.py`, keeping the thread model and the
  `RLock`-guarded SimPy environment, and keeping `schedule(delay, callback)` as the only way world
  logic is scheduled (Choice 1 — already the house style, see §3).
- **Instant drain:** process *all* events at the current simulated time, then stop, so callers can
  settle the instant before the loop looks at the in-flight set. `env.step()` is per-event today.
- **In-flight leases:** a set keyed by ID, each with a time-to-live. `start_work(id, ttl)` /
  `finish_work(id)`. Unfinished leases expire on their own. Expiries are recorded.
- The **tail**: after the set empties, wait a wall-clock 1–2 seconds (a setting) before moving.
  A lease arriving during the tail returns the clock to holding.
- The **maximum hold** [P]: a stuck set cannot freeze a run; when it fires, it is recorded.
- **Timers:** `wake_at(sim_time, topic)` is an ordinary future event; waiting on one is not work in
  flight [P].
- **Quiet speed:** demote the existing `factor` pacing to an optional setting on the loop, default
  "jump".
- Keep operator pause and resume. Agents get no clock control [P].

**Acceptance:** `ARCHITECTURE.md` §5.1's state diagram is driven edge by edge in tests — jumping,
holding, tail, back to holding, maximum hold, operator pause from both states. A lease that is
never finished expires and the run continues. A timer fires at the right simulated time and does
not hold the clock. Two events scheduled at the same simulated time are both processed before the
loop looks at the in-flight set.
**Retires risk:** the central mechanism of the whole simulator; the hold/jump rewrite of a clock
that currently only knows wall-clock pacing.

---

## Phase H3 — Control face
`Size: S–M` · `Depends on: H2`
**Goal:** the clock and the run are drivable from outside the engine process.

**Tasks:**
- The five calls from `ARCHITECTURE.md` §10.3: start work (ID, TTL), finish work (ID),
  set a timer, read the clock (simulated time **and whether it is holding**), and the
  operator-only run lifecycle.
- Expose them over the existing NATS request/reply subjects and the API service, reusing
  `routers/control.py` and `wardsim.ctrl.*` rather than inventing a second mechanism.
- Make "holding" a field on the clock read, not a run state (see §3).
- **Which engine answers.** Under decision 1 the v0.5 engine keeps running until H22, and both
  engines would otherwise answer the same `wardsim.ctrl.*` subjects. Add one setting on the engine
  service that selects which engine it hosts — the v0.5 one by default, the new one when chosen —
  so the existing tests keep exercising v0.5 and the new tests select the new engine. H22 removes
  the setting along with the old engine [A].
- Mark the lifecycle calls operator-only and the work/timer/clock calls open to any caller with an
  identity; record the identity on each (decision 4).

**Acceptance:** an out-of-process client starts a lease, watches the clock refuse to advance, ends
the lease, and watches it advance after the tail. Reading the clock reports holding truthfully in
every state. A caller that is not the operator cannot start, stop or reset a run.
**Retires risk:** the neutral "work started / work finished" contract — the one interface the whole
clock decision rests on ([`DECISIONS.md`](../../DECISIONS.md) §3 [D]).

---

## Phase H4 — Early check: JetStream acknowledgements as an in-flight reporter
`Size: S` · `Depends on: H3`
**Goal:** Choice 6 decided by experiment, as the architecture says it must be.

**Tasks:**
- Enable JetStream in `deploy/compose` and the Helm chart, with a stream for events.
- Experiment: a consumer with unacknowledged messages, the engine reading the consumer's
  outstanding count, and the clock holding on it.
- Test the failure case: a consumer that dies mid-message. Confirm `ack_wait` releases the clock
  rather than freezing the run, and that this interacts sanely with the maximum hold.
- Decide and record: whether outstanding acknowledgements become **one more reporter** alongside
  the neutral API, or are dropped. **This is the session's decision to take from the evidence, not
  a question for Sam (§0.4):** adopt it if the failure case behaves; otherwise drop it. The neutral
  "work started / work finished" API is decided either way, so nothing later depends on the answer.

> **Outcome (9 December): closed as "not adopted for now", by assumption, without the
> experiment** (§0.45). See `findings/H4-jetstream-in-flight-reporter.md`. JetStream is enabled and
> the clock has a general in-flight probe; H14 does not wire an acknowledgement reporter.

**Acceptance:** a findings document with the verdict, and the decision recorded in `DECISIONS.md`.
If adopted: a test in which an agent that simply acknowledges its messages gets correct clock
behaviour with no explicit calls at all.
**Retires risk:** the last open choice in `ARCHITECTURE.md` §16; and whether agent builders can get
clock correctness for free.

---

## Phase H5 — Kernel: randomness and the truth store
`Size: M` · `Depends on: H2`
**Goal:** one seed reproduces a run, and every change to the world goes through one door.

**Tasks:**
- Randomness on NumPy's `SeedSequence`: streams handed out **by stable key**, not by order of
  creation, so adding a patient does not move anyone else's luck. Each patient, person and module
  gets its own [P].
- **Named draws (§5.5):** within an entity's stream, each draw comes from a child stream keyed by
  what it is for — a patient's clinical course, a patient's duration for a given step — never from
  the next position in a sequence. The kernel's interface takes the name; there is no way to ask
  for "the next number" [P].
- A lint rule or test that fails on `import random`, on `numpy.random` module-level functions, and
  on any generator created outside the kernel.
- The truth store: typed objects in dictionaries by ID, with the indexes the world will need (by
  unit, by status, by owner).
- **One door:** `submit(change)` for create, update and remove. Modules never mutate an object.
  The door is where the recorder, the documentation plug-in, the truth view and snapshots all hang.
- Explicit serialisation per entity type (Choice 2), with a round-trip test per type.

**Acceptance:** the same seed and the same scheduled events give an identical sequence of changes.
Creating an extra patient does not alter any other patient's draws. **Reordering one patient's
steps does not alter that patient's draws.** Direct mutation of a stored
object is caught by a test. Every entity type round-trips through serialisation unchanged.
**Retires risk:** run-to-run comparability — the thing that makes a baseline run and an agent run
mean anything ([`DECISIONS.md`](../../DECISIONS.md) §9 [P]).

---

## Phase H6 — Kernel: recorder, run bundle, snapshots, determinism
`Size: M–L` · `Depends on: H5`
**Goal:** a run is a folder you can zip and hand to someone, and the same inputs give the same
folder.

**Tasks:**
- The recorder, with the eight fields of `ARCHITECTURE.md` §5.4 — sequence, simulated time, wall
  time, kind, **visibility**, actor, cause, payload. Visibility is set at the door, not guessed
  later.
- The run bundle (Choice 3): a folder per run holding configuration, seed, newline-delimited JSON
  log, measures and snapshots; converted to Parquet at the end. Postgres keeps only the list of
  runs — migrate `persistence.py` down to `RunRow`.
- **Run provenance (§5 above):** the bundle holds a verbatim copy of the run manifest, and for each
  package its **id, version and content hash**, the vocabulary versions, plus the seed as used —
  drawn seeds included, so an unseeded run is still replayable. It also holds the **resolved
  parameter set and its hash**; until H18 adds extension and overrides, that is simply the union of
  the packages' parameters. A replay against a different resolved set is refused, not silently run.
  Snapshot loading follows the table in §5.6 and is finished in H19.
- An **in-memory tail** of recent entries for live consumers, so the SSE and events read paths
  keep working without the log being in a database (see §3).
- Snapshot write and load for the whole store, and a `wardsim run` CLI to list, inspect and diff
  bundles. Check the licences of pyarrow and DuckDB against the open-source rule before adopting
  them.
- The **determinism test** from §15: same run manifest, no agents — identical log.

**Acceptance:** two runs from identical inputs produce logs that compare equal entry for entry.
A bundle survives being zipped, moved and read on another machine. A snapshot taken mid-run and
loaded into a fresh process continues to the same end state. The run list in Postgres has no
log rows in it.
**Retires risk:** the judge's and the operator's whole view of a run; crash recovery; and the cost
of snapshots, which Choice 2 paid for up front.

---

## Phase H7 — Plug-in mechanism and contract tests
`Size: S–M` · `Depends on: H5`
**Goal:** the ten swappable parts have a shape, a registry, and a test any implementation must
pass — before any of them has real behaviour.

**Tasks:**
- A small interface per plug-in from `ARCHITECTURE.md` §8's table. Registration by name; **binding** — which implementation a run uses — is kept
  separate from registration, so that any package may contribute an implementation while the
  behaviour package, the population package or the run manifest binds it (§5.1); Python entry points so an implementation can
  live in a content pack or a separate package.
- **Layering, so there is no import cycle.** The architecture puts plug-ins above the world, yet
  world modules call them (demand calls arrivals; a person calls staff rules). Resolve it by
  inversion: the **interfaces** in `wardsim_plugins` depend only on the kernel and on plain data
  types, and the world calls an interface it is handed at start-up. **Implementations**, including
  the defaults, may import world types. The world never imports an implementation [A].
- A **contract-test harness**: a reusable suite per plug-in that any implementation is run against.
- The trivial default for each of the ten, as stubs where the world does not exist yet.
- A test that the whole simulator starts with every plug-in at its simplest.

**Acceptance:** each of the ten has an interface, a registered trivial default, and a contract test
that the default passes. Swapping any default for a deliberately odd but contract-abiding
implementation leaves every other test green. An implementation registered from outside the engine
packages is found and used.
**Retires risk:** design rule 8; and the risk that "pluggable" is asserted rather than enforced
([`DECISIONS.md`](../../DECISIONS.md) §7 [P] — every plug-in has a contract test).

---

# Part C — The vocabulary, then the world

## Phase H8 — Content framework: packages, the vocabulary, and the run manifest
`Size: L` · `Depends on: H1, H7`
**Goal:** a hospital, a population and a behaviour are separately addressable packages, written
against three shared vocabularies, that a run manifest binds together — with only test fixtures as content, so the engine never learns what a
real unit is.

> This comes **before** the world modules that consume it: chains are content, and the world's work
> module cannot be built against a format that does not exist. H1's check 3 is its input.

**Tasks:**
- Schemas for the kinds in `ARCHITECTURE.md` §7.2: service, patient need, role, unit definition,
  journey, hospital definition, parameter set, disruption script. Pydantic v2 in `engine/wardsim_content`, exported
  to JSON Schema alongside the existing `make schema`.
- **The package manifest (§5 above):** id, version, kind (hospital, population or behaviour), the
  vocabulary versions it is written against, what it **offers**, **requires**, **draws**, **reads**
  and **keys by**, its parameters, the plug-in entry points it contributes, and the bindings it
  makes (§5.1).
- **The three shared vocabularies (§5.2):** services, patient needs and roles, each a versioned
  catalogue under `content/vocabulary/`, owned by no package. Services reach the record as
  HealthcareService ([`FHIR_COVERAGE.md`](../../FHIR_COVERAGE.md) §1); every code in all three is
  verified against the terminology server before use, and they document themselves in the
  implementation guide. The vocabularies also carry the **named points** shared measures are
  defined between.
- **The run manifest:** references to the three packages by id and content hash, the seed or an
  instruction to draw and record one, run length, **start date** (it sets the weekday phase, and
  arrivals vary by weekday — not cosmetic), disruption scripts to apply, the starting snapshot or
  a warm-up **of a stated length**, clock and access settings, and any extra measures. Parameter
  overrides are a field reserved here and implemented in H18. Extends the control face's "create a
  run" call (H3) to take one.
- The chain format (Choice 4): our own, kept close to BPMN's tasks, gateways and parallel paths.
  Include every step field from §6.1 plus what H1 check 3 found missing — **the seven additions
  in `findings/H1-check3-step-vocabulary.md` §3**: holds across steps, state on places and
  equipment, booking-bound people, deadline anchors, slot ownership and release, chains that run
  for a place, and the gap-between-uses measure with measure filters. **A gateway branches
  on a patient need from the shared vocabulary and on nothing else; a duration may be keyed by a
  need.** The schema has nowhere to put a clinical fact the chain draws for itself.
- The disruption script format, carrying `timeline.py`'s offset grammar across (see §3).
- **Parameter kinds (§5.3):** step duration, stand-in time, rate curve, volume, share, response
  delay, divergence rate — general kinds, none naming a unit. The schema fixes which package kind
  may carry each, so two packages cannot set the same parameter by construction. Every parameter
  traces to one or more register rows and carries their confidence. Validation: a parameter used by
  content exists; a parameter is of a kind its package may carry; and **every parameter the loaded
  content needs is set by someone** — completeness, not just no collisions.
- Discovery and loading of packages from a mounted `content/` directory. **Content validation**
  from `ARCHITECTURE.md` §15: each package well-formed on its own, and — the cross-package check — **the hospital's
  offered services cover the population's required ones, every need a chain reads is one the
  population draws, and every role a behaviour package keys by is one the hospital staffs**. A gap
  is refused with a clear message. Loading never invents a stand-in; a hospital package declares
  its own, each with its drawn time (§5.2).
- The content hash per package, computed over the directory. No archive format (§5.6).
- The **neutrality test**: a test that searches `engine/**` for the name of any kind of unit or
  service and fails on a hit, with an allow-list only for test fixtures.
- Extend the CLI: `wardsim content list | validate | describe`, and
  **`wardsim content check <hospital> <population> <behaviour>`** — do these three fit together? Modelled on today's `scenario validate`.

**Acceptance:** a fixture hospital package of two invented units and a fixture population package
of one journey, and a fixture behaviour package, load and validate separately, and `content check`
passes on the three. **The same population package validates against a second fixture hospital that
divides the same work between its units differently** — the test that the two really are separable.
A population requiring a service the hospital neither offers nor declares a stand-in for is refused
with a clear message. So is a chain reading a need the population does not draw, and a behaviour
package keyed by a role the hospital does not staff. A parameter of a kind its package may not carry
fails validation, and so does content needing a parameter nobody sets. A run manifest naming a package version that is not present fails before anything is
seeded. An unseeded manifest produces a recorded seed. The neutrality test fails when "emergency" is
added to an engine module and passes otherwise. `make schema` emits every schema including the
package and run manifests.
**Retires risk:** design rule 9 — the one the v0.5 engine broke. Whether the step vocabulary can be
written down at all. And whether a hospital and a population are genuinely independent, or only
claimed to be (§5 above).

---

## Phase H9 — World: work — steps, chains and cases
`Size: L` · `Depends on: H6, H8`
**Goal:** work exists, waits, is taken on, is done or interrupted — and delay comes from the chain,
not from a number.

**Tasks:**
- Implement **holds** and **deadline anchors** from `findings/H1-check3-step-vocabulary.md` §3
  (gaps 1 and 4), and chains that run for a place (gap 6).
- Steps, chains as graphs, and cases per `ARCHITECTURE.md` §6.1. Every step field honoured:
  who, where, with what, after what, how long, when allowed, time limit and its alternative path,
  interruptible, asks-for, documents-as.
- The step state machine — waiting, ready, queued, in progress, done, cancelled, with interruption
  returning to queued.
- Case running on the kernel clock as scheduled callbacks with explicit state, snapshot-safe.
- The **staff rules** plug-in's real first default [P]: first come, first served, by role. Simple
  rules only — human limits are H23.
- "Asks for a service" starting another chain, resolved through the hospital definition.
- Export a chain as a BPMN diagram, as Choice 4 promised.
- **People and places do not exist until H10 and H11.** Build this phase against the smallest
  worker and place needed to exercise a chain — something with a role, a queue and a capacity —
  behind the interfaces H10 and H11 will fill. Acceptance checks here that depend on real staff
  ("changing how busy the staff are changes it") are re-run and recorded at H11. H9 to H12 are one
  stretch of work; do not treat the boundary between them as a place to pause.

**Acceptance:** a fixture chain with a parallel fork and join runs to completion with the right
ordering. Its total duration is not a parameter anywhere — it falls out of step durations plus the
waits for people, and changing how busy the staff are changes it. A step whose time limit passes
takes its alternative path. An interrupted step resumes without losing its place in the queue. A
snapshot taken mid-case reloads and finishes correctly. A chain exports to BPMN and opens in a
viewer.
**Retires risk:** design rule 4, the rule everything else about realism rests on; and the second
thing `ARCHITECTURE.md` §16 is least sure of — whether callbacks with explicit state feel natural
for a long journey.

---

## Phase H10 — World: facility and equipment
`Size: M` · `Depends on: H9`
**Goal:** places and things, with kinds and capacity, that steps can ask for.

**Tasks:**
- The one hierarchy — site, building, floor, unit, room, bed — matching FHIR Location. Every place
  has a kind, a capacity and a true operational state.
- **State on places and equipment** that a step can require and can set
  (`findings/H1-check3-step-vocabulary.md` §3, gap 2): a clean room, a sterile set.
- Equipment: each item with a kind, a true location and a true state. A pump is a whole device;
  channels are not modelled ([`DECISIONS.md`](../../DECISIONS.md) §10 [D]).
- The table of travel times between units.
- Steps asking for a *kind* of place and *kinds* of equipment, never a named unit.
- Each unit listing the services it offers.

**Acceptance:** a step that needs a kind of place and a kind of equipment waits for both and
occupies both for its duration. Capacity is honoured. A step cannot name a unit — the schema has
nowhere to put one. Travel time appears in a case's elapsed time when a step moves a patient
between units.
**Retires risk:** whether "steps ask for kinds, content names units" holds under a real
requirement like an operation needing a room and an instrument set together.

---

## Phase H11 — World: people
`Size: M–L` · `Depends on: H10`
**Goal:** every member of staff is an individual, with a shift, a queue, an inbox and attention.

**Tasks:**
- One kind of person for every role ([`DECISIONS.md`](../../DECISIONS.md) §5 [P]), with the eight parts
  of `ARCHITECTURE.md` §6.3: roles, roster, task queue, inbox, attention, knowledge, derived
  location, per-person variation drawn once from their own stream and labelled an assumption.
- The two loops: looking for work, and dealing with messages.
- Rosters and absences, as the record will hold them — Schedule and Slot per person, with the
  volume that implies for a four-week run ([`FHIR_COVERAGE.md`](../../FHIR_COVERAGE.md) §1).
- Location derived from the current step, otherwise "on the unit" ([`DECISIONS.md`](../../DECISIONS.md)
  §5 [D]).
- **Knowledge**: the place where facts a person holds but has not written down will live. Empty by
  default; filled in H24.
- The **response** plug-in's default: a delay drawn per role.

**Acceptance:** a person on shift picks up ready work in their role and not outside it; a person
off shift picks up nothing, and work waits. An absence leaves work unclaimed and visible as such.
A person's derived location is the room of their step while they have one. Two runs from the same
seed give each individual the same variation.
**Retires risk:** "all humans are individual actors, whatever the overhead"
([`DECISIONS.md`](../../DECISIONS.md) §5 [D]) — including whether the overhead is in fact bearable at
roster scale.

---

## Phase H12 — World: patients, demand, placement and booking
`Size: M–L` · `Depends on: H11`
**Goal:** patients arrive, need services, and get places and times.

**Tasks:**
- **A patient's stable identity comes from the population, never from the hospital:** the
  population package id, the demand source, and the patient's ordinal within that source. That key
  seeds the patient's stream (H5), so the same population gives the same patients to any hospital
  and to a baseline run and an agent run alike [A].
- Patients created by a demand source; **clinical course drawn at arrival** from the patient's own
  stream and not responsive to delay ([`DECISIONS.md`](../../DECISIONS.md) §9 [D]).
- The **clinical course** plug-in default: draw a journey, an acuity and needs from the journeys'
  shares, expressed in the shared needs vocabulary and **stored on the patient in full** — not as a
  pointer to a journey definition — so chains can read it and a snapshot of a patient is complete
  without the population package that produced them (§5.6).
- The three demand sources of §6.5 — unscheduled arrival on a rate curve by hour and weekday,
  booking into a slot, and request from a step elsewhere. The **arrivals** plug-in default is the
  rate curve.
- **Placement**: a case asks for a place of a kind and waits; who assigns and how is a staff rule;
  an agent can assign too.
- **Booking**: bookable time on places and people; a step tied to a booking has a start and a time
  limit if missed. A booking may reserve **named people**, and a slot may have an **owner and a
  release time** (`findings/H1-check3-step-vocabulary.md` §3, gaps 3 and 5).
- **Stand-in units** [P]: a unit definition that answers a service after a drawn time with no
  people behind it, every one marked "not addressable", and every one **declared by the hospital
  package** with its own drawn time.
- The **disruptions** module: scripted changes applied through the same one door.

**Acceptance:** a fixture hospital with one real unit and stand-ins behind every other service runs
for a simulated week unattended: patients arrive on the curve, ask for services, wait for places,
and leave. Placement contention produces a queue, and the queue is visible. A disruption script
fires at the right simulated time and changes the world. Everything behind a stand-in is reported
as not addressable.
**Retires risk:** the [P] that makes "emergency department first" possible — journeys asking for
services, with stubs answering the rest.

---

# Part D — The record and the three faces

## Phase H13 — Truth into record: documentation, the record view, one batch per instant
`Size: L` · `Depends on: H12, H1 check 1`
**Goal:** the world writes itself down, correctly and at once to begin with, in one FHIR
transaction per simulated instant.

**Tasks:**
- The **documentation** plug-in, driven by each step's documents-as template. Default: everything,
  at once, correct. The hooks for delay, omission and error exist but are unused until H24.
- The **record view** inside the engine, so staff rules can consult the record without asking HAPI,
  and so agent writes can be folded into it. It holds each resource's **current version**.
- From `findings/H1-check1-hapi-batch-writes.md` §6: **merge to one write per resource per
  instant** (HAPI refuses a transaction naming a resource twice); **cap a bundle at about 50
  entries**; send the bundles of one instant **side by side**; and test that a reference may be
  written ahead of its target. §7's "no HAPI for a no-agent run" is a setting, default off.
- Extend `shared/wardsim_fhir` with a **PUT-upsert transaction** path so the engine assigns IDs and
  never round-trips to learn them (see §3).
- One batch per instant: after the instant drains, all record changes go to HAPI as a single
  transaction; **the batch is work in flight**, so the clock cannot move until HAPI has it; only
  then are events published. **If H1 check 1 took its fallback,** build the buffered writer it
  describes instead — flush before any event is published to agents and before any gateway request
  is served — with one batch per instant kept as a setting. Either way the property to prove is the
  same: no agent ever sees a record that lags the world for a technical reason.
- Staff act on the record plus what they know first-hand — a nurse knows her own patient has left,
  the bed manager knows only what the board says.
- The **charting** plug-in default: all readings, at a realistic frequency.
- Verify every code against a terminology server before it is written, per the FHIR Guide.

**Acceptance:** a simulated week's run produces a FHIR record an outside reader can follow, with
one transaction per instant in the log (or, under the H1 fallback, one per flush, and a test that
an agent-visible event is never published ahead of its record). The clock demonstrably waits for
HAPI. No resource ID is
ever learned from the server. Throughput matches or beats H1 check 1's measured figure. Every code
written resolves on the terminology server. A staff rule reading the record sees exactly what the
record says and not what is true.
**Retires risk:** design rule 3, the truth/record separation; and the third thing
`ARCHITECTURE.md` §16 is least sure of — whether one batch per instant keeps HAPI comfortable.

---

## Phase H14 — Event stream: CloudEvents over JetStream
`Size: M` · `Depends on: H13, H4`
**Goal:** every observable change reaches agents, in a standard envelope, and nothing internal
ever does.

**Tasks:**
- Adopt CloudEvents (Choice 5) with the extension attributes of §10.2 — simulated `time`,
  `walltime`, `runid`, `sequence`, trace context. Check the `cloudevents` package licence against
  the open-source rule.
- Hierarchical topics so an agent system can subscribe by unit, by resource type, or by kind of
  change. Publish on JetStream so a late or reconnecting client catches up.
- Replace `wardsim_contracts.events` with the new taxonomy and envelope. Update the SSE bridge and
  the hand-maintained duplicate in `ui/src/types.ts` (see §3).
- The **wall test** from §15: no entry marked internal ever reaches the agent stream.
- Block agent-created Subscriptions in HAPI [P] so HAPI cannot notify anyone behind the clock's
  back.

**Acceptance:** an out-of-process subscriber receives every observable change for a simulated day,
in order, each carrying its FHIR resource. A subscriber that disconnects for a simulated hour
catches up on reconnect. The wall test passes against a run that deliberately records internal
entries. An attempt to create a Subscription is refused with the documented wording.
**Retires risk:** the agents' only way of learning that the world moved; and the strict wall
between truth and record ([`DECISIONS.md`](../../DECISIONS.md) §8 [P]).

---

## Phase H15 — World face: the FHIR gateway
`Size: L` · `Depends on: H13, H14, H1 check 2`
**Goal:** agents read and act through FHIR, and the engine reacts before the agent gets its answer.

**Tasks:**
- Reads pass straight through to HAPI, so agents keep the whole FHIR search API. Add an identity
  check and a log entry. Replace the per-request `httpx.AsyncClient` with a pooled one (see §3).
- Build capture on the three rules of `findings/H1-check2-gateway-capture.md` §1; its §2 is the
  test list, its §3 the "nothing changed" rule, and its §4 the refusals and their wording.
- Writes: forward to HAPI, report "resource changed, from this to that, by this caller" to the
  engine, let the engine react, then return HAPI's response — the sequence in §10.1.
- The **internal contract**: the engine receives only "a request started or finished" and "this
  resource changed". It does not know a gateway exists, so a HAPI interceptor could replace it [P].
- The **three phase-one triggers** [P]: a new Communication to a person, a new or changed Task, and
  a planned or reserved location on an Encounter. Anything else is stored with no effect.
- **Refusals, and only these** (decision 2): malformed or invalid FHIR, Subscription creation,
  server-wide operations such as expunge, and any write form H1 check 2 listed as uninterpretable.
  **No domain validation.** A structurally valid but senseless write is stored, and the world's
  consequences are the agent's only feedback.
- Ordering: do not forward a write until the engine has acknowledged "request started", so an
  agent's write and the engine's batch never race for one resource.
- Identity: bearer tokens from configuration, recorded against every read and write. Any
  provenance an agent attaches is stored untouched. Depth deferred (decision 4).
- A generated capability statement saying what is supported and what is refused.

**Acceptance:** the **gateway tests** from §15 — every write form H1 check 2 listed as capturable
is captured, and every refusal is clean and documented. A Task written by an agent joins a
simulated person's queue and is worked. A Communication reaches an inbox. A reserved Encounter
location answers a placement request. A deliberately senseless but valid write is stored and has no
effect. A write and an engine batch aimed at the same resource in the same instant do not conflict.
Every variation from standard FHIR is listed in one place.
**Retires risk:** the one Sam was least comfortable with — the amount of gateway work, and whether
building around HAPI would have saved any ([`DECISIONS.md`](../../DECISIONS.md) §4).

---

## Phase H16 — Observer face and measures
`Size: M` · `Depends on: H14`
**Goal:** the operator and the judge can see everything; agents cannot.

**Tasks:**
- The run bundle served and listable; live read-only queries against the truth store and the record
  view.
- Two additions from `findings/H1-check3-step-vocabulary.md` §3, gap 7: the **gap between
  successive uses of a place**, and **filters** on a measure.
- **Measures**: the five general forms of §12 — count reaching a named point, duration between two
  named points, occupancy of a kind of place over time, queue length over time, count by hour.
  Which ones to record is named in the unit definition. A measure meant to be compared across
  hospitals is defined between **named points from the shared vocabularies** (§5.2), so it means the
  same thing whichever units a hospital divides the work between. **No thresholds, no targets, no scores**
  (decision 8).
- OpenTelemetry at the agreed depth (Choice 7): accept and record a trace ID on every gateway call
  so a judge can line agent traces up against the run log, and export the simulator's own health.
  The run log stays ours.
- Agents have no access to any of it; a test proves it.

**Acceptance:** a judge-shaped consumer reads a finished run's bundle and answers "what happened,
when, and who did it" without touching the engine. The measures from a week-long run are counts,
times and durations with no derived judgement anywhere in the payload. A trace ID set by a caller
appears against that caller's reads and writes in the log. An agent identity is refused on every
observer endpoint.
**Retires risk:** whether the judge can be kept outside the simulator and still see enough; design
rule 1.

---

## Phase H17 — Replay
`Size: M` · `Depends on: H15, H6`
**Goal:** a run with live agents can be re-run exactly, with no agents attached.

**Tasks:**
- Feed the logged agent actions back in at their logged simulated times, with no agents connected.
- The **replay test** from §15.
- `wardsim run replay` on the CLI, producing a bundle comparable entry for entry with the original.

**Acceptance:** a run driven by a scripted agent client replays to an identical log. A replay of a
run whose agents were slow does not take the same wall-clock time. A bundle whose log has been
truncated fails replay with a clear message rather than silently diverging.
**Retires risk:** demo recordings; and a judge's ability to re-examine a run without paying for the
agents again.

---

# Part E — A hospital, described

## Phase H18 — First content: the emergency department
`Size: L` · `Depends on: H12, H16`
**Goal:** an emergency department exists as a hospital package with a population package beside it,
and **no engine code changed to add it**.

> Read [`DOMAIN.md`](../../DOMAIN.md) before authoring, and extend it with an emergency-department
> section as part of this phase. Emergency-department values are the strongest in the register:
> arrivals by hour and weekday, triage shares, length of stay by disposition, admission rate,
> boarding time and the leaving-without-being-seen rate are all High or Medium confidence.

**Tasks:**
- The emergency-department unit definition: kinds of place and their capacity, roles, the chains
  (triage, assessment, tests, decision, disposition), sickest-first ordering, the time limit that
  produces leaving without being seen, documentation templates, measure definitions, and
  conversation entries.
- The services it offers and the services it asks for — inpatient bed, imaging, lab, transport —
  each answered by a stand-in for now.
- Journeys from the nine researched ones that present through an emergency department — G1 hip
  fracture, G3 chest pain, G4 sepsis, G5 heart failure, G6 COPD, G7 pneumonia, G8 appendicitis —
  each as a sequence of services with branch shares from `research/findings/G/` [A].
- Background patients with an acuity and a length of stay [A].
- **Split across packages per §5 above:** the unit definitions, places, roles, chains and the services
  offered go in the **hospital** package; the journeys, arrival curves and absolute volumes, acuity shares,
  background patients and the curve of leaving against the wait go in the **population** package; and a **behaviour** package carrying the simplest
  defaults, so H23's human limits later arrive as a second behaviour package rather than an edit.
  Each carries only parameters of the kinds it may carry. Extend the three vocabularies with the
  services, needs and roles an emergency department uses — in `content/`, never in the engine.
- **Register roles (§5.3):** only rows with the role *input* or *stand-in input* are loaded. The
  emergency-department comparison figures — length of stay by disposition, the rate of leaving
  without being seen — are loaded nowhere. `boarding_time` is the drawn time of the inpatient-bed
  stand-in for now and changes role when a ward is built.
- **Extension and overrides (§5.4):** a package may extend another and state only what differs; a
  run manifest may override any parameter, recorded with the value replaced; the resolved parameter
  set and its hash go in the bundle (H6). Built here, against real content, rather than in H8.
- The parameter sets, every row traced to the register with its confidence. Rows marked Assumed are
  free to be set to whatever makes the totals plausible, and stay marked.
- A sourced `README.md` per package, to the quality bar of the existing scenario READMEs.

**Acceptance:** `wardsim content validate` passes on each package and `content check` on the pair.
**The diff for this phase touches no file under `engine/`** — the acceptance test for design rule 9.
A two-week no-agent run from a run manifest completes and produces measures for every quantity the
unit definitions name. Arrivals follow the register's curve. **The same population package also runs
unchanged against a second hospital package, written as an extension of the first, that divides
emergency work differently — for example a separate fast-track unit taking the lower-acuity
patients** — the behavioural proof of rule 9 (§5.5), stronger than the string search and stronger
than a larger copy. A shared measure reads the same in both. No comparison figure appears in any
package. Every code in the record resolves
on the terminology server. Every number traces to a register row.
**Retires risk:** the central claim of the architecture — that a ward is described, not programmed.
*(Milestone: a unit exists as content.)*

---

## Phase H19 — The reference hospital, and starting full
`Size: M–L` · `Depends on: H18, H6`
**Goal:** a 200-bed hospital that begins a run already busy.

**Tasks:**
- The hospital definition [A]: about 200 beds, the emergency department real, stand-ins behind every
  other service, how many of each place, how staffed, and the travel times. Adult general acute-care
  community hospital, United States, 2015 or later ([`DECISIONS.md`](../../DECISIONS.md) §10 [D]).
- The **warm-up run** (decision 7): a no-agent run from empty that brings the hospital to a normal
  busy state and saves a snapshot, produced from a run manifest like any other run.
- Runs starting from that snapshot. A `wardsim run warmup` command, and the snapshot recorded in the
  bundle of the run that produced it so its provenance is never in doubt.
- The warm-up runs for a **length stated in its manifest**. The engine does not test for a level of
  occupancy or any other sign of being "busy enough" — that would be a target.
- **Snapshot compatibility (§5.6):** a snapshot records the package ids, versions and hashes, the
  vocabulary versions and the seed it was produced from. Loading it under a different **hospital**
  package or vocabulary version is **refused**. Under a different **population** it loads and the
  change is recorded: the patients in the building carry their whole drawn course (H12), and the
  new population governs who arrives next. Under a different **behaviour** it loads, state saved by
  any plug-in whose implementation changed is dropped, and the record says so.
- Runs of two to four simulated weeks, with the length a setting
  ([`DECISIONS.md`](../../DECISIONS.md) §10 [D]).

**Acceptance:** a four-week run from the warm-up snapshot completes unattended with bed occupancy,
queue depths and in-flight work consistent with each other from the first simulated minute. The
same snapshot and seed give the same run. Deleting the snapshot and re-running the warm-up
reproduces it. The snapshot loads under a second population package and the run's bundle records
both; under a changed hospital package it is refused.
**Retires risk:** runs whose first simulated days are unrepresentative, and the comparability of a
baseline run with an agent run.

---

## Phase H20 — Conversation and response: talking to a simulated person
`Size: M–L` · `Depends on: H15, H11`
**Goal:** an agent can reach any person at any time and get a useful answer or a clear "I do not
understand".

> `DECISIONS.md` §6 puts "propose at any time" in phase one, so this belongs before the depth work.

**Tasks:**
- The typed-request code system: a declared purpose from a fixed list — ask availability, ask for a
  sign-off, ask for a check, ask a fact — carried on a Communication. Our own code system, defined
  and documented ([`FHIR_COVERAGE.md`](../../FHIR_COVERAGE.md) §4.2).
- Pattern matching over fixed phrasings when no purpose is declared.
- The **conversation** plug-in: deterministic, a tree one or two levels deep, answering from the
  person's own state. No model.
- When nothing matches: a reply saying so and listing what the person can answer.
- Purposes, patterns and replies are data; unit definitions add their own entries. A generated
  catalogue of what people understand, from the loaded content.
- Replies arrive after the **response** plug-in's delay, in the person's own time, as a
  Communication linked to the question.

**Acceptance:** an agent asks a nurse whether a bed is clean and gets an answer consistent with that
nurse's knowledge — which may differ from the record. An unparseable question gets the
"not understood" reply with a list. A question to a person who is off shift waits until they are
back. The catalogue of understood requests is generated from content, not hand-written. The
conversation plug-in passes its contract test, and a deliberately odd replacement leaves everything
else green — the seam a model-backed version will later use.
**Retires risk:** the interaction `DECISIONS.md` §6 calls out as phase one; and the named
pluggability case ([`DECISIONS.md`](../../DECISIONS.md) §7 [D]).
*(Milestone: an agent can read, act and talk.)*

---

# Part F — Depth, retirement, documentation

## Phase H21 — Consequences of delay, level A+
`Size: M` · `Depends on: H19`
**Goal:** delay has operational consequences where the link is mechanical, and no clinical claim is
made.

**Tasks:**
- The **consequences** plug-in at level A+ ([`DECISIONS.md`](../../DECISIONS.md) §9 [D]): a discharge
  that misses the afternoon cut-off happens tomorrow; a patient who waits too long leaves without
  being seen; work not ready for its booked slot loses it.
- Operational curves — such as how the chance of leaving rises with the wait — as register rows,
  not code. That curve is **patient** behaviour and is carried by the **population** package; the
  behaviour package sets only the consequence level. Its register row is added in H0 (§5.3);
  `lwbs_rate` is its comparison figure and is not loaded.
- Record when each time-critical step happened. **Do not compare it with anything** — that is the
  judge's job.
- The hook for level B, unused, with a contract test proving an implementation can be swapped in.

**Acceptance:** lengthening a single queue in the parameter set changes the rate of leaving without
being seen, in the direction and rough magnitude the register's curve implies. No consequence
anywhere depends on a drawn delay for something an agent could address. A clinical course is
unchanged by any delay. The run log carries the timing of every time-critical step and no judgement
about it.
**Retires risk:** design rule 5 — that the hospital has real problems on its own; without
overstepping into clinical claims the research does not support.

---

## Phase H22 — Retirement of the v0.5 engine path
`Size: M` · `Depends on: H20, H21`
**Goal:** one engine, not two.

> Decision 1 put this here deliberately: the new path carries a real run, with agents reading,
> acting and talking, before the old one is deleted. The `v0.5.0` tag and the git history preserve
> everything removed, and H1 check 3 has already captured the operating-room content on paper.

**Tasks:**
- Delete `services/sim-engine/wardsim_sim/` — scenario runner, effects, built-in handlers, metrics
  computer, event mapping, pack loader, the old clock and engine — and the ~140 tests that go with
  them (§3).
- Delete the command catalog and bodies from `wardsim_contracts`, the metrics scoring and
  `RunScorecard`, the `run_scorecards` table and `query_scorecards`.
- Delete `services/api/wardsim_api/mcp_server.py`, `routers/commands.py` and the scorecard
  endpoints. **Add a routing test first** — MCP is mounted at the root and its removal changes route
  resolution and 404 behaviour (§3).
- Retire the five scenario packs and `scenarios/`.
- UI (decision 3): remove the dead components and the command and scorecard client calls so it
  compiles and the content-agnostic pages work; leave the OR views deleted rather than ported.
- Update `docs/ARCHITECTURE.md` and `docs/DEVELOPMENT_PLAN.md` to point at the full-hospital
  documents, which now describe what is built.

**Acceptance:** `make ci` green. No import of `wardsim_sim` anywhere. The neutrality test passes
over the whole engine with no allow-list beyond test fixtures. The API's OpenAPI document contains
no command or scorecard endpoint, and unknown paths still 404 correctly. The UI builds, and run
controls, the clock, the event timeline and the FHIR browser work against a live emergency-
department run.
**Retires risk:** carrying two engines; and the slow drift that lets retired concepts creep back.

---

## Phase H23 — Human limits in staff behaviour
`Size: M–L` · `Depends on: H22`
**Goal:** staff stop being ideal workers.

**Tasks:**
- The second **staff rules** default ([`DECISIONS.md`](../../DECISIONS.md) §5 [P], build order): batched
  rounds, periodic board checks rather than instant awareness, interruptions, variable response
  times.
- Attention and interruption costs, from the register's interruption and response rows.
- Keep the simple first-come-first-served default registered and contract-passing, so a run can be
  configured either way and the difference measured.

**Acceptance:** with human limits on, a step sits in *ready* for a while before anyone notices it,
and the measured wait rises in a direction the register's figures make plausible. The same content
run with the simple rules and with the human limits differs only in the waits, not in what work
exists. Both implementations pass the staff-rules contract test.
**Retires risk:** a hospital that is too good at noticing things, which would make agents look
unnecessary.

---

## Phase H24 — Hidden truth: the stale record
`Size: M–L` · `Depends on: H22`
**Goal:** the record starts to lag the world, as it does in life.

**Tasks:**
- The **documentation** plug-in's second implementation: delay first — the first of the four kinds in
  build order ([`DECISIONS.md`](../../DECISIONS.md) §8 [P]). Wrong record, unrecorded facts and local
  practice are later work, and the mechanism must accommodate them.
- Divergence rates as register rows exposed as settings, **including a level zero where the record is
  always true**, so the effect can be switched off for debugging.
- Fill in the `knowledge` part of a person (H11) for the facts that reach them before the record.
- A truth-versus-record view on the observer face: the board says clean, the bed is not.

**Acceptance:** at level zero, the record and the truth agree at every instant — proving the
mechanism adds nothing by itself. Above zero, a measurable lag appears, at the rate the setting
says. An agent reading the record cannot tell which, and a test proves the truth never leaks onto
the agent stream. A staff rule acting on a stale record does the wrong thing, visibly, in the log.
**Retires risk:** the reason agents are needed rather than automation
([`DECISIONS.md`](../../DECISIONS.md) §8 [D]).

---

## Phase H25 — The FHIR implementation guide and the agent documentation
`Size: L` · `Depends on: H22`
**Goal:** an agent builder can work from the documentation alone.

**Tasks:**
- Profiles, extensions and code systems as FHIR Shorthand, built with SUSHI. **Check SUSHI's
  licence and the whole toolchain against the open-source rule before adopting it**; if it fails,
  propose an alternative. Load the resulting package into HAPI from configuration and validate
  against it.
- The pages of `ARCHITECTURE.md` §13: an agent guide organised by task (message a person, request
  work, answer a placement, learn what changed); **one page listing every variation from standard
  FHIR** — wall-clock `lastUpdated`, no Subscriptions, what is deliberately not in the record, no
  domain validation on writes (decision 2), and every extension with its reason; the event stream
  reference; the control and observer reference as generated OpenAPI; the typed request catalogue
  generated from loaded content; and a content authoring guide.
- **FHIR validation** from §15: everything the simulator writes validates against the guide's
  profiles.
- Rework `docs/FHIR.md` into guide source rather than a parallel document.
- Finish `docs/guides/STRESS.md`, every item answered.

**Acceptance:** the guide builds in CI. Every resource written during a two-week run validates
against its profile. A reader following the agent guide alone can message a person, request work,
answer a placement and subscribe to changes, proven by a scripted client written from the
documentation. Every extension and every refusal appears on the variations page. The STRESS
checklist has no "to do" left.
**Retires risk:** the documentation decision ([`DECISIONS.md`](../../DECISIONS.md) §4 [D]) — all
external interfaces documented, with every variation named.

---

## Phase H26 — Deployment, hardening, release 0.6.0
`Size: M` · `Depends on: H25`
**Goal:** one command locally, Helm on OpenShift, and a tagged release.

**Tasks:**
- Compose and Helm updated for the new topology: JetStream on, content mounted rather than built
  into images, the identity provider present as an optional, unused container.
- A long-run soak: four simulated weeks with a scripted agent client attached, watching HAPI's
  database growth, the run bundle's size, and memory in the engine process.
- The **scripted-agent test** from §15 in CI: a simple non-model client that reads, acts, waits and
  observes, exercising the whole loop.
- Dependency licence audit across everything added, and `docs/DEPENDENCIES.md` updated.
- Prepare release 0.6.0: version numbers, changelog, release notes. **Do not tag, push or merge** —
  those wait for Sam (§0.2).
- Write `docs/history/reviews/REVIEW_PART1.md` (§0.6) and stop. **This is the one planned stop in the plan.**

**Acceptance:** `make compose-up` brings the stack up and a four-week run completes against it with
agents attached. Helm lints; deployment to a cluster is exercised if one is reachable and otherwise
recorded under "needs Sam". The soak's numbers are recorded, without judging them. CI green,
licences clean. `REVIEW_PART1.md` is complete, every phase has a section in `PROGRESS.md` and a checkpoint
commit, and nothing has been pushed, merged or tagged.
**Retires risk:** operability at the run lengths the project actually wants.
*(Milestone: a hospital, with agents, deployable.)*

---

## 6. Cross-cutting: testing

`ARCHITECTURE.md` §15 lists thirteen kinds of test. Each is introduced by a phase and then kept
green by every later one.

| Kind | Introduced | Note |
|---|---|---|
| Kernel tests | H2 | Clock states, leases, tail, maximum hold, timers |
| Determinism | H6 | Same run manifest, no agents, identical log |
| Contract test per plug-in | H7 | Every implementation, including every default |
| Neutrality | H8 | `engine/**` names no kind of unit or service |
| Named-draw test | H5 | A patient's draws survive a change in the order of their steps |
| Content validation | H8 | Well-formed; services, needs and roles all covered; parameter kinds in the right package |
| Package separability | H8, H18 | One population against two hospitals that divide the work differently |
| Snapshot compatibility | H19 | Loads under a changed population or behaviour, recorded; refused under a changed hospital |
| Wall test | H14 | No internal entry reaches the agent stream |
| Gateway tests | H15 | Every capturable write form captured; refusals clean |
| Replay | H17 | A logged run with agent actions reproduces exactly |
| FHIR validation | H25 | Everything written validates against the guide |
| Scripted-agent | H26 | A non-model client exercises read, act, wait, observe |
| ~~Calibration check~~ | — | **Removed** by decision 8: the simulator holds no notion of a national figure |

## 7. Milestones

Progress markers recorded in `PROGRESS.md`, **not stop gates and not review points** (§0.1). Nothing
waits for approval at a milestone, and reaching one is not a reason to report to Sam or pause.

| Milestone | After |
|---|---|
| The clock holds and jumps, and is drivable from outside | H3 |
| A run is a portable folder, and reproducible | H6 |
| Work exists and delay comes from the chain | H9 |
| A fixture hospital runs a simulated week unattended | H12 |
| The world writes a FHIR record agents can read | H13 |
| Agents can act on the world through FHIR | H15 |
| **A unit exists as content, with no engine change** | H18 |
| A 200-bed hospital runs four weeks, starting busy | H19 |
| **An agent can read, act and talk** | H20 |
| One engine | H22 |
| An agent builder can work from the documentation alone | H25 |
| **Deployable, with agents** | H26 |

## 8. Definition of done for this plan

- A 200-bed community hospital with a real emergency department and stand-ins behind every other
  service runs for four simulated weeks, starting already busy, with no agents and no intervention.
- Agents read and act entirely through FHIR, can reach any person at any time, and are never hurt
  by thinking.
- The hospital has problems on its own, and they come from causes.
- Adding or changing a unit is an edit to content. The neutrality test proves the engine does not
  know what kind of unit it is running.
- Every number traces to a register row with its confidence. The simulator contains no notion of
  what good looks like.
- A run is a portable bundle a judge can read, and it replays exactly.
- Every external interface is documented, with every variation from standard FHIR named.
- One engine, `make ci` green, 0.6.0 prepared and waiting for Sam's word to tag.
- All of it built in one unattended run and handed over as one change set, with `REVIEW_PART1.md`,
  `PROGRESS.md` and `ASSUMPTIONS.md` saying what was done and what was decided on his behalf.

## 9. Where the plan rests on something not yet decided

Phases depending on a **[P]** or **[A]** that Sam has not confirmed line by line. Each is called
out in the phase as well. **None of these is a question to ask before building (§0.1):** build on
each as it stands, behind a seam where unwinding it would be expensive, and list them all in
`REVIEW_PART1.md`.

| Phase | Rests on |
|---|---|
| H2 | Maximum hold; timers not counting as work in flight; agents never control the clock (§3 [P]) |
| H5 | A stream per patient, person and module (§5 [P], §9 [P]); named draws (§16 [P]) |
| H7 | Every plug-in has a contract test; no numbers in code (§7 [P]) |
| H11 | One kind of person for every role (§5 [P]) |
| H8, H18 | Three packages and a run manifest (§15 [P]); three shared vocabularies, parameter kinds and register roles, the behaviour boundary, extension and overrides (§16 [P]) |
| H12 | Journeys ask for services; stand-in units (§7 [P]); stand-ins explicit, course stored on the patient (§16 [P]) |
| H15 | The internal contract; the three phase-one triggers; blocking agent Subscriptions (§4 [P]) |
| H18 | Nine researched journeys plus background patients (§10 [A]) |
| H19 | One hospital of about 200 beds (§10 [A]); snapshot compatibility by package (§16 [P]) |
| H23 | Simple rules first, then human limits (§5 [P]) |
| H24 | The four kinds of hidden truth and their order; divergence rates as settings (§8 [P]) |

## 10. Beyond this plan

Wanted, and the design must not block it:

- **The depth of access control** (decision 4; open item 2). The mechanism is identified —
  Keycloak for identity, HAPI's authorisation and search-narrowing interceptors for rules, HAPI's
  AuditEvent for the trail. H15 leaves the Access plug-in and the recorded identity as the seam.
- **The next units** — operating rooms, post-operative unit, inpatient ward, intensive care,
  ambulatory clinic. Order not yet decided ([`DECISIONS.md`](../../DECISIONS.md) §5 [D]). Each is a
  unit definition replacing a stand-in, plus the write triggers it needs. **The dataset
  applications come up again with the operating room** (decision 6), and H1 check 3's paper
  definition is where that work starts.
- **Hidden truth, kinds two to four** — wrong record, unrecorded facts held by people, undocumented
  local practice (H24 builds the mechanism for all four).
- **Clinical consequences of delay, level B** — after a focused research task. H21 leaves the hook.
- **A model-backed conversation plug-in** — H20 leaves the seam and the contract test.
- **A paced clock between holds**, for recordings. H2 leaves it as the quiet-speed setting.
- **MCP**, if a good reason appears.
- **New UI views** driven by the hospital definition, once the world model is solid.
- **Tuning** — a judge compares a no-agent run with the register and the parameters are adjusted.
  External, and not this repository's work (decision 8).
