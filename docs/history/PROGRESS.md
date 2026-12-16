# Progress

The running record of the build (`DEVELOPMENT_PLAN_PART1.md` §0.5). One section per phase: its status,
the result of each acceptance check, its checkpoint commit, any fallback taken, and anything that
needs Sam.

**A session that starts mid-plan:** read this file, `ASSUMPTIONS.md` and `git log`, find the first
phase not marked **done**, and continue from there. Do not ask where to begin.

## Summary

| Phase | Status | Checkpoint commit |
|---|---|---|
| H0 | done | `78011b7`, plus a follow-up fixing line endings of the research tables |
| H1 | done | `ea66c02` |
| H2 | done | `3611a48` |
| H3 | done | `a15e7ed` |
| H4 | done — decided by assumption | `1697e76` |
| H5 | done | `60ec2ea` |
| H6 | done | `9def4a1` |
| H7 | done | `3494e61` |
| H8 | done | `da193ad` |
| H9–H12 | done, built as one stretch | `563ca98` |
| H13 | done | `0ba5876` |
| H14 | done | `ddc1460` |
| H15 | done | `7901965` |
| H16 | done, one part not done | `b1b4a26` |
| H17 | done | `ae17be5` |
| H18 | done | `7cbac5f`, `487dc00`, `2fd71a6` (engine parts) + `a1dadc7` (content) |
| H19 | done | `2c005ab` |
| H20 | done | `2eb76c0` |
| H21 | done | `3a68528` |
| H22 | done | `86908df` |
| H23 | done | `512b3dc` |
| H24 | done | `34e9abd` |
| H25 | done, with two acceptance items not met | `d8eeb77` |
| H26 | done, with the live-stack items left for Sam | `97b234a` |
| **Part 2** | `DEVELOPMENT_PLAN_PART2.md` | |
| H27 | done | `884cb6e` |
| H28 | done, with many numbers marked as assumptions | `d9a57a3` |
| H29 | done | `498e82b` |
| H30 | done | `0d14399` |
| H31 | done | `9d93c8f` |
| H32 | done | `7fe2f8c` |
| H33 | done | `da1d6b7` |
| H34 | done | `fee0afc` |
| H35 | done | `530e867` |
| H36 | done | `09b95e3` |
| H37 | done | `a190f45` |
| H38 | done | `4136129` |
| H39 | done, one item not done | `a5b835e` |
| H40 | done | `527455b` |
| H41 | done, with three engine changes forced by content | `0802dd4` |
| H42 | done; turnarounds below the register's busier sources | `49ebd12` |
| H43 | done; operating lists overrun more often than the row | `82cb969` |
| H44 | done; two leaks found by the soak and fixed | `8ccf47b` |
| H45 | done | `b4b1dd9` |
| H46 | done | `195b64a` |
| H47 | done | `74c3dc5` |
| H48 | done | `58eb25f` |
| H49 | done | `223b719` |
| H50 | done | `705f0f3` |
| H51 | done | `c19e81c` |
| H52 | done | `893b1b6` |
| H53 | done | `430a32d` |
| H54 | done | `233d009` |
| H55 | done; the viewer shows everything the design asks, on a finished run | `acd7e7c` |
| H56 | done; the observer stream drops entries at full speed, and the viewer is built not to depend on it | `8f90fcf` |
| H57 | done | `dcb5f96` |
| H58 | done; the comparison's property holds | `5122883` |
| H59 | done; every budget met | `9526e68` |
| H60 | done; the compose bring-up not run (the stack in use) | the `H60:` commit |
| H61 | done | the `H61–H70:` commit |
| H62 | done; no steady occupancy within 56 days (a finding); a 28-day warm-up | the `H61–H70:` commit |
| H63 | done | the `H61–H70:` commit |
| H64 | done; the viewer's choice not checked in a browser (no NATS here) | the `H61–H70:` commit |
| H65 | done; the national what-happens part is thin | the `H61–H70:` commit |
| H66 | done | the `H61–H70:` commit |
| H67 | done | the `H61–H70:` commit |
| H68 | done; markers not checked in a browser | the `H61–H70:` commit |
| H69 | done; national stage one unchanged (a gap: chest pain) | the `H61–H70:` commit |
| H70 | done | the `H61–H70:` commit |
| H71 | in progress: the national calibration running (restarted on the fixed build); fixes found by it committed | the `H71–H72 in progress:` commit |
| H72 | in progress: the regional calibration done (partly fitted) | the `H71–H72 in progress:` commit |
| H74 | done | the `H74–H76:` commit |
| H75 | done | the `H74–H76:` commit |
| H76 | built; real-stack acceptance in part (boundary and event login checked; sameness, clean runs and timing not yet: the podman machine's disk filled) | the `H74–H76:` commit |
| H77 | done; real-stack checks (Keycloak, keys over the stack) not yet run | the `H77–H79:` commit |
| H78 | done; the reconnect checked on its logic, not yet on the stack | the `H77–H79:` commit |
| H79 | built without "seen": the gate is a real-stack measurement, not yet run | the `H77–H79:` commit |
| H80 | done with fakes; the five-minute prepare and the stack runs batched for later | the `H80–H82:` commit |
| H81 | done with fakes (built after H82, per §5) | the `H80–H82:` commit |
| H82 | done; the audit's `mark-or` and `bed-early` checks pass on 0.9.0 (`findings/part4-levers-again.md`) | the `H80–H82:` commit, results after `H83–H85:` |
| H83 | built; its comparison waits for the stack (the in-process lever made again in the background) | the `H83–H85:` commit |
| H84 | done; the viewer on a trial stack not yet seen in a browser | the `H83–H85:` commit |
| H85 | done | the `H83–H85:` commit |

## Needs Sam

Nothing blocking. Items for the review:

- *(Answered 15 December 2026: Sam approved downloading the NHAMCS 2022 public-use file into
  `working/`, not committed. Done; its adult ED figures are added to `us-national` once the
  running calibrations finish — H71.)*

- *(Superseded on 9 December 2026: the derived tables were removed from the branch and its
  history before any push — see "The research tables" at the end of this file.)*
- **Before this branch is ever pushed:** confirm the derived tables under `research/tables/` may be
  published. On inspection they are computed from a public-use file (NHAMCS), a public API
  (openFDA), a public table (BLS), and hand transcriptions of published documents (HCUP summary
  statistics, one journal article). No licensed record-level data was used. See
  `research/analysis/README.md`.

---

## H0 — Branch, layout, tooling, and the research scripts

**Status: done** · 9 December 2026

**Built**

- Version `0.6.0` across the workspace, the four existing packages, `wardsim_contracts.__version__`
  and the UI.
- Four new packages, empty but importable and type-clean: `engine/wardsim_kernel`,
  `engine/wardsim_world`, `engine/wardsim_plugins`, `engine/wardsim_content`.
- `content/` with `vocabulary/`, `hospitals/`, `populations/`, `behaviours/`, `disruptions/` and
  `runs/`, each with a README until its format exists.
- Tooling: the four packages are in the uv workspace, ruff `src`, pytest `testpaths`, and mypy (in
  `make typecheck` and in the CI workflow). The licence-header check already walks the whole
  repository, so `engine/` and `content/` are covered without a change.
- Container build: the engine service depends on the four packages, so its image carries them; the
  image already copies the repository, so `content/` is in it at `/app/content`
  (`WARDSIM_CONTENT_DIR` in compose). Mounting content from outside is H26.
- Research: four analysis scripts in `research/analysis/` with a README of sources and terms;
  `research/register-roles.csv`; `research/journey-row-parts.csv`; one row added to the register
  and the dictionary (`lwbs_wait_curve`).
- `ASSUMPTIONS.md`, this file, and `STRESS.md`.

**Acceptance**

| Check | Result |
|---|---|
| `make ci` green with the four empty packages present | **Pass** |
| `ASSUMPTIONS.md` and `PROGRESS.md` exist | **Pass** |
| The design documents are in a local commit; nothing pushed | **Pass** (this commit) |
| `register-roles.csv` has exactly one role for each register row | **Pass** — 83 rows: the original 82 plus `lwbs_wait_curve`. 41 input, 11 stand-in input, 24 comparison figure, 7 not modelled |
| Every analysis script runs from a documented raw input and reproduces the committed table byte for byte into `working/` | **Pass** — `B1`–`B6`, `G` and `F6` compared identical with `diff -rq`. `fit_nis_los.py` reproduces the fitted values quoted in the register (mu 1.1546, sigma 1.0163) |
| `git status` clean after running them | **Pass** — output goes only to `working/`, which is ignored; the scripts refuse any other output path |

**Notes**

- The register now has 83 rows. Documents written before H0 say 82.
- Node on this machine is 26; CI pins 20. The UI lint, type-check and tests pass on 26.
- The engine image was built with podman and the four packages import inside it; `content/` is at
  `/app/content`.
- `.gitattributes` marks the research CSV files `-text`: some carry CRLF line endings, and the
  byte-for-byte comparison with the scripts' output depends on git leaving them alone.

---

## H1 — Three early checks

**Status: done** · 9 December 2026 · **No fallback was taken. No finding contradicts a recorded decision.**

| Check | Verdict | Findings document |
|---|---|---|
| 1. HAPI batch-write speed | **Viable; the decision stands.** About 3 ms for one resource and 5 ms for three, flat as the database grew to about 393,000 resources. A four-week no-agent run spends roughly 40–80 minutes waiting for HAPI | `findings/H1-check1-hapi-batch-writes.md` |
| 2. Gateway change capture | **A Python proxy captures 17 of 18 write forms** with before, after and caller. Conditional delete is refused. An interceptor would not have been less work | `findings/H1-check2-gateway-capture.md` |
| 3. Step vocabulary against an operating room | **Holds, with seven general additions and no pack code** | `findings/H1-check3-step-vocabulary.md` |

**Acceptance**

| Check | Result |
|---|---|
| Three findings documents under `docs/findings/` | **Pass** |
| Check 1 states plainly whether one batch per instant is viable, and the fallback if not | **Pass** — viable; the fallback is analysed in its §5 and was not needed |
| Check 2 lists every write form as captured or refused, with wording | **Pass** — its §2 and §4 |
| Check 3 expresses every distinctive operating-room feature in the general vocabulary, or names the gap and the addition | **Pass** — its §3 and §4 |

**What later phases must pick up** (each is also noted in the phase in `DEVELOPMENT_PLAN_PART1.md`)

- **H8, H9, H10, H12, H16** — the seven vocabulary additions from check 3: holds across steps;
  state on places and equipment; booking-bound people; deadline anchors; slot ownership and release;
  chains that run for a place; the gap-between-uses measure and measure filters.
- **H13** — from check 1: merge changes to one write per resource per instant (HAPI refuses a
  transaction naming a resource twice); cap bundles at about 50 entries; send the bundles of one
  instant side by side. The record view holds each resource's current version (check 2 needs it).
  An optional "no HAPI for no-agent runs" setting is recorded, default off.
- **H15** — from check 2: the three capture rules, the refusal list and its wording, and the test
  rows.
- **H25** — the refusal list is the source for the variations page; query strings must encode `|`.

**Notes**

- The measurements ran against a separate throwaway HAPI and Postgres (`podman compose -p
  wardsim-h1`, ports 18080 and 15432), removed afterwards with its volume. The existing
  `compose_wardsim-pgdata` volume was not touched.
- HAPI's image is `linux/amd64` and ran under emulation on this machine, so the timings are
  conservative.

---

## H2 — Kernel clock: hold, jump, leases

**Status: done** · 9 December 2026

**Built.** `engine/wardsim_kernel/wardsim_kernel/clock.py` — `KernelClock`, ported from the v0.5
`SimClock` with its thread model and re-entrant lock kept. `wardsim_kernel/testing.py` holds a fake
wall clock so every wall-clock behaviour is tested without sleeping.

**Acceptance**

| Check | Result |
|---|---|
| The state diagram of `ARCHITECTURE.md` §5.1 driven edge by edge: jumping; holding; tail; back to holding; maximum hold; operator pause from both states | **Pass** — `tests/test_clock.py`, 26 tests |
| A lease never finished expires and the run continues | **Pass** |
| A timer fires at the right simulated time and does not hold the clock | **Pass** |
| Two events at the same simulated time are both processed before the in-flight set is looked at | **Pass** |
| `make ci` green | **Pass** |

**Beyond the task list** (each logged as an assumption)

- A publish of something observable starts a tail, as the end of the last lease does.
- After a maximum hold the clock advances at least one instant before holding again.
- Future events are data — a kind and a payload — with plain callbacks kept only as a transient
  form that a snapshot refuses. H6's snapshot relies on this.
- The run ends at a horizon set on the clock; an injected action runs at the held instant without
  moving time.

---

## H3 — Control face

**Status: done** · 9 December 2026

**Built**

- `services/sim-engine/wardsim_engine/` — the engine service for the full-hospital simulator:
  `host.py` (one run at a time, its lifecycle and its clock), `control.py` (the control face and
  its NATS subscriber), `main.py` (the entry point). The NATS bridge moved here from `wardsim_sim`,
  which re-exports it.
- **One setting, `WARDSIM_ENGINE`, selects which engine the service hosts** — `v05` by default,
  `hospital` for the new one. Both answer the existing `wardsim.ctrl.*` and `wardsim.query.*`
  subjects, so the API service did not need a second mechanism.
- API: `wardsim_api/identity.py` (callers from bearer tokens), and on the existing control router
  `POST /api/sim/runs`, `POST /api/sim/work/start`, `POST /api/sim/work/finish`,
  `POST /api/sim/timers` and `GET /api/sim/clock/reading`. The existing lifecycle endpoints are
  now operator-only and pass the caller on.

**Acceptance**

| Check | Result |
|---|---|
| An out-of-process client starts a lease, watches the clock refuse to advance, ends the lease, and watches it advance after the tail | **Pass** — `test_hospital_control_integration.py`: the engine as its own process, a real NATS server, a simulated week held and then released. Marked `nats`; run by hand against a throwaway NATS container on 9 December |
| Reading the clock reports holding truthfully in every state | **Pass** — no run, created, jumping, holding, paused, resumed, tail |
| A caller that is not the operator cannot start, stop or reset a run | **Pass** — refused at the API (403, before the engine is asked) and again in the engine |
| `make ci` green | **Pass** |

**Notes**

- A timer's event is published on `wardsim.timer.<topic>` for now. H14 gives it the CloudEvents
  envelope and its place in the event stream.
- The control face keeps its own list of calls with the caller's identity; the kernel recorder
  takes that over in H6.

---

## H4 — JetStream acknowledgements as an in-flight reporter

**Status: done, decided by assumption** · 9 December 2026

**Verdict: not adopted for now.** The experiment was **not run**: on 9 December Sam asked that
development proceed assuming infrastructure behaves acceptably rather than spending time on live
measurements. The explicit "work started / work finished" calls stand.
`findings/H4-jetstream-in-flight-reporter.md` records the decision and what the experiment would
have had to settle.

**Built:** JetStream enabled in compose and Helm (H14 needs it anyway); in-flight probes on the
kernel clock, the general seam a bus-based reporter would use.

**Acceptance**

| Check | Result |
|---|---|
| A findings document with the verdict, and the decision recorded in `DECISIONS.md` | **Pass** |
| If adopted: an agent that only acknowledges gets correct clock behaviour | Not applicable — not adopted |
| The experiment itself, and the failure case of a consumer dying mid-message | **Not done**, by Sam's direction |

**Working rule from here on (Sam, 9 December):** assume infrastructure performs acceptably and
build. No live measurements or stand-up-a-server experiments unless something actually fails. Unit
tests and `make ci` stay, since they are how an unattended run checks itself.

---

## H5 — Kernel: randomness and the truth store

**Status: done** · 9 December 2026

**Built**

- `wardsim_kernel/randomness.py` — `Randomness(seed)`. Every draw is asked for by name
  (`named(*key)`, `uniform(*key)`, `choice(options, weights, *key)`); there is no "next number".
  The key is hashed with SHA-256, so a name gives the same draw in every process.
- `wardsim_kernel/truth.py` — `TruthStore`: frozen dataclass entities in dictionaries by ID,
  indexes on unit, status and owner, one door (`submit`) for create, update and remove, listeners
  at the door, explicit serialisation per entity type, and `dump`/`load` of the whole store.

**Acceptance**

| Check | Result |
|---|---|
| The same seed and the same changes give an identical sequence | **Pass** |
| Creating an extra patient does not alter any other patient's draws | **Pass** |
| Reordering one patient's steps does not alter that patient's draws | **Pass** |
| Direct mutation of a stored object is caught | **Pass** — entities are frozen; Python also refuses a mutable subclass |
| Every entity type round-trips through serialisation unchanged | **Pass** for the test types; the world's types repeat the check as they are added |
| A test fails on `import random`, numpy's module-level functions, or a generator made outside the kernel | **Pass** — an AST scan of `engine/` |
| `make ci` green | **Pass** |

---

## H6 — Kernel: recorder, run bundle, snapshots, determinism

**Status: done** · 9 December 2026

**Built**

- `wardsim_kernel/recorder.py` — the run log: eight fields per entry, visibility a required
  argument at the door, an in-memory tail for live readers, listeners.
- `wardsim_kernel/bundle.py` — the run bundle: `manifest.json` (the run manifest verbatim, the seed
  as used, packages with id, version and hash, vocabulary versions, the resolved-parameter hash),
  `parameters.json`, `log.ndjson`, `log.parquet` at the end, `measures.json`, `snapshots/`.
  `diff_logs` compares two runs entry for entry.
- `wardsim_kernel/kernel.py` — `Kernel` wires clock, randomness, truth store and recorder, and takes
  and loads snapshots of the whole of it.
- Engine service: each run gets a kernel and a bundle under `working/runs/` (`WARDSIM_RUNS_DIR`);
  control-face calls go into the run log with the caller's identity; the events read path is served
  from the recorder's tail; `wardsim_engine/runlist.py` keeps the list of runs.
- `wardsim run list | inspect | diff`.

**Acceptance**

| Check | Result |
|---|---|
| Two runs from identical inputs produce logs that compare equal entry for entry | **Pass** — the determinism test; a different seed is shown to differ |
| A bundle survives being zipped, moved and read on another machine | **Pass** — zipped, original deleted, extracted elsewhere, read |
| A snapshot taken mid-run and loaded into a fresh process continues to the same end state | **Pass** — a fresh kernel that knows only the snapshot produces the same truth changes as an uninterrupted run |
| The run list in Postgres has no log rows in it | **Pass** — the new engine's store has one table, `hospital_runs` |
| `make ci` green | **Pass** |

**Notes**

- The v0.5 engine's own tables (events, commands, scorecards) are untouched; they go with it in
  H22.
- pyarrow (Apache-2.0) is a development dependency. The bundle writes Parquet when pyarrow is
  installed and is complete without it. DuckDB is not adopted yet: nothing queries a bundle.

---

## H7 — Plug-in mechanism and contract tests

**Status: done** · 9 December 2026

**Built** (`engine/wardsim_plugins`)

- `interfaces.py` — the ten protocols and the plain data they pass. They depend only on the kernel.
- `registry.py` — registration and **binding kept apart**; `load("module:function")` for a
  package's own code; the `wardsim.plugins` entry-point group for installed packages.
- `defaults.py` — the simplest implementation of each of the ten.
- `contracts.py` — one reusable contract check per plug-in, for any implementation.
- The engine host is handed a bound `PluginSet`. It already uses two: clock pacing has the last
  word on the quiet speed, and the control face asks the access plug-in. The run bundle records
  which implementation was bound for each.

**Acceptance**

| Check | Result |
|---|---|
| Each of the ten has an interface, a registered default, and a contract test the default passes | **Pass** |
| Swapping any default for a deliberately odd but contract-abiding implementation leaves every other test green | **Pass** — ten odd implementations, each swapped in turn |
| An implementation registered from outside the engine packages is found and used | **Pass** — by `module:function` from a module outside `engine/`, and through the entry-point group |
| The whole simulator starts with every plug-in at its simplest | **Pass** |
| `make ci` green | **Pass** |

**Note.** The interfaces' data types are a first cut. The world phases (H9–H12) will add fields as
they come to use them; the contract tests are what must keep passing.

---

## H8 — Content framework: packages, the vocabularies, and the run manifest

**Status: done** · 9 December 2026

**Built** (`engine/wardsim_content`)

- `schema.py` — the form content takes: the four shared vocabularies (services, needs, roles, and
  named points), parameters with a **kind that fixes which package may carry them**, the chain
  format with the seven additions from H1 check 3, unit definitions, the hospital and population
  definitions, the package manifest, disruption scripts, and the run manifest.
- `loader.py` — discovery in a content directory, loading, the content hash, and checking: each
  package on its own, three together, and a whole run manifest.
- `offsets.py` — durations and the timeline offset grammar carried over from v0.5.
- `wardsim content list | validate | describe | check | check-run`, and the content schemas in
  `make schema`.
- The engine creates a run from a run manifest (`run_create` with `manifest`), checks everything
  before creating anything, and records each package's id, version and hash and the vocabulary
  versions in the bundle.
- Fixture content with invented names only: two differently shaped hospitals, one population, one
  behaviour, a run manifest and a disruption script.

**Acceptance**

| Check | Result |
|---|---|
| A fixture hospital of two invented units, a population of one journey and a behaviour package load and validate separately, and `content check` passes on the three | **Pass** |
| The same population validates against a second hospital that divides the same work differently | **Pass** — `fixture-b`: one unit both receives and mends, resting is a real unit not a stand-in, and one role is absent |
| A population requiring a service the hospital neither offers nor stands in for is refused, clearly | **Pass** — and nothing is invented to fill the gap |
| A chain reading a need the population does not draw is refused | **Pass** |
| A behaviour package keyed by a role the hospital does not staff is refused | **Pass** |
| A parameter of a kind its package may not carry fails validation | **Pass** |
| Content needing a parameter nobody sets fails validation | **Pass** |
| A run manifest naming a package that is not present fails before anything is seeded | **Pass** |
| An unseeded manifest produces a recorded seed | **Pass** |
| The neutrality test fails when "emergency" is added to an engine module and passes otherwise | **Pass** — it also covers the engine service package |
| `make schema` emits every schema, including the package and run manifests | **Pass** |
| `make ci` green | **Pass** |

**Notes**

- Named points are a fourth small vocabulary beside services, needs and roles.
- A duration the population draws for a patient (how long the mending takes) is a need of type
  `duration`; a chain refers to it as `need:<code>`. This is how "case duration is a population
  input" (DECISIONS §16.20) is expressed.
- Extension (`extends`) and manifest overrides are fields reserved in the schema and built in H18,
  as planned.

---

## H9–H12 — The world: work, facility, people, patients and demand

**Status: done** · 9 December 2026 · Built as one stretch and committed together, as the plan's H9
note allows ("H9 to H12 are one stretch of work").

**Built** (`engine/wardsim_world`)

- `entities.py` — what the world is made of: place, equipment, person, patient, case, step,
  request, booking. Immutable plain data in the truth store.
- `parameters.py` — drawing values from the parameter set; every draw is named.
- `world.py` — the world itself:
  - **Work (H9):** cases and steps moving through waiting, ready, queued, in progress, done and
    cancelled; a step starts only when everything it needs is there at once; **holds** across
    steps; **time limits** with four anchors and alternative paths; branches on patient needs;
    interruption that keeps a step's place and progress; chains for a patient, a piece of
    equipment or a place.
  - **Facility (H10):** places and equipment with a kind and a **state** a step can require and
    set; travel time between units.
  - **People (H11):** every member of staff an individual with a role, a shift, a per-person
    variation and knowledge; shift changes; location derived from the current step.
  - **Patients and demand (H12):** arrivals on a rate curve; the clinical course drawn once at
    arrival and stored in full; the journey driving the patient from service to service; requests
    answered by a unit or by a declared stand-in (not addressable); bookings with reserved people
    and slot ownership; scripted disruptions through the same door.
- `wardsim_content/bpmn.py` — a chain exported as a BPMN 2.0 diagram with a layout.
- The engine host builds a world from a run manifest and runs it; disruption scripts named by the
  manifest are laid over the run.

**Acceptance**

| Phase | Check | Result |
|---|---|---|
| H9 | A chain with a parallel fork and join runs to completion in the right order | **Pass** |
| H9 | Its total duration is not a parameter anywhere; changing how busy the staff are changes it | **Pass** — 45 minutes with two people, 65 with one, same chain and durations |
| H9 | A step whose time limit passes takes its alternative path | **Pass** |
| H9 | An interrupted step resumes without losing its place in the queue | **Pass** — and without losing its progress |
| H9 | A snapshot taken mid-case reloads and finishes correctly | **Pass** — the whole truth store matches an uninterrupted run |
| H9 | A chain exports to BPMN and opens in a viewer | **Partly** — the export is well-formed BPMN 2.0 with a layout for every node and is tested as such. **Opening it in a viewer was not done** (no live checks, §0.45) |
| H10 | A step needing a kind of place and a kind of equipment waits for both and occupies both | **Pass** |
| H10 | Capacity is honoured | **Pass** |
| H10 | A step cannot name a unit — the schema has nowhere to put one | **Pass** (H8 test) |
| H10 | Travel time appears in a case's elapsed time | **Pass** |
| H11 | A person on shift picks up ready work in their role and not outside it; off shift, nothing, and work waits | **Pass** |
| H11 | An absence leaves work unclaimed and visible as such | **Pass** |
| H11 | A person's derived location is the room of their step | **Pass** |
| H11 | Two runs from the same seed give each individual the same variation | **Pass** |
| H12 | A fixture hospital with stand-ins runs for a simulated week unattended: patients arrive on the curve, ask for services, wait for places, and leave | **Pass** |
| H12 | Placement contention produces a queue, and the queue is visible | **Pass** |
| H12 | A disruption script fires at the right simulated time and changes the world | **Pass** |
| H12 | Everything behind a stand-in is reported as not addressable | **Pass** |
| — | **The same population delivers the same patients, with the same course, to a differently shaped hospital** | **Pass** — the behavioural form of design rule 9 |
| — | `make ci` green | **Pass** |

**Notes**

- The world is one module with sections, rather than seven modules talking through events
  (`DECISIONS.md` §7 [D] says "modules talk through events, not direct calls"). **Flagged for the
  review:** the capabilities are separated as methods of one `World`, all state is in the truth
  store, and everything scheduled is an event, but the sections call each other directly. Splitting
  it into modules is mechanical and has not been done.
- The step is "queued" only for an instant in the default staff rule: a person takes on a step
  when everything it needs is there. A queue behind one person's other work arrives with the
  human-limits rules in H23.

---

## H13 — Truth into record: documentation, the record view, one batch per instant

**Status: done** · 9 December 2026

**Built** (`engine/wardsim_record`, a fifth library under `engine/`)

- `view.py` — the record view: the engine's own copy of the record, with a version per resource and
  the set changed since the last batch. Several changes to one resource in an instant are one
  write.
- `documenter.py` — listens at the truth store's door and at the world's "this is written down"
  hook, asks the documentation plug-in what is written and when, and holds a late write as data
  until its time.
- `templates.py` — documentation templates in content: FHIR resources with placeholders, merged
  over what the record already holds.
- `base.py` — the one general FHIR mapping in the engine: site, units, places, people, patients,
  equipment and the services offered, the same for every kind of unit.
- `writer.py` — the settle hook: bundles of at most 50, several sent side by side, and only then
  the changes recorded as observable. Three backends: a FHIR server, memory, and none.
- `shared/wardsim_fhir` gained `FHIRClient.upsert`: a transaction of PUTs with engine-assigned ids.
- Staff rules are now handed the record to read; a step may document at its start as well as its
  finish; snapshots carry the record.

**Acceptance**

| Check | Result |
|---|---|
| A run produces a FHIR record an outside reader can follow, with one transaction per instant | **Pass** — against the in-memory backend, which enforces "one resource once per transaction" as the server does |
| The clock demonstrably waits for the server | **Pass** — nothing is recorded as observable until the batch carrying it has been written |
| No resource ID is ever learned from the server | **Pass** — every write is a PUT at an id the engine assigned |
| Throughput matches or beats H1 check 1's figure | **Not measured** (§0.45). The writer follows that check's three findings |
| Every code written resolves on the terminology server | **Pass** for the four standard codes the base mapping uses, verified on tx.fhir.org on 9 December. Our own codes are under `http://wardsim.dev/fhir/` and are documented in H25 |
| A staff rule reading the record sees what the record says and not what is true | **Pass** — with documentation an hour late, a rule reads "unoccupied" for a room that is held |
| `make ci` green | **Pass** |

**Not done, or done differently**

- **A reference written ahead of its target** was to be tested against the server (H1 check 1 §6).
  Not run: no live checks. The engine writes a referenced resource in the same instant or earlier,
  so it should not arise.
- **Rosters are in the record as each person's role with its available hours and an absence flag**
  (`PractitionerRole`), not as a Schedule and Slots per person as `FHIR_COVERAGE.md` §1 suggested.
  It is far fewer resources and says the same thing. **Flagged for the review** against
  `DECISIONS.md` §4 [D] "staff rosters are in the record", which it satisfies in a simpler form.
- **Periodic charting of vital signs** has its mechanism (`Documenter.chart`, the charting plug-in)
  but nothing yet produces readings; that comes with real content in H18.
- The **"no server for a no-agent run"** option exists (`WARDSIM_RECORD_SERVER=none`), default off.

---

## H14 — Event stream: CloudEvents over JetStream

**Status: done** · 9 December 2026

**Built**

- `wardsim_contracts/cloud_events.py` — the envelope (CloudEvents 1.0 with `time` as simulated
  time, `walltime`, `runid`, `sequence`, `traceparent`), the event types, and the subject
  hierarchy. Exported as JSON Schema with the other contracts. The v0.5 `Event` contract is left in
  place for the v0.5 engine and goes in H22.
- `wardsim_engine/events.py` — the publisher: it listens to the run log and publishes **only
  entries marked observable**. Subjects are `wardsim.event.record.<ResourceType>.<created|updated>.<unit>`
  and `wardsim.event.timer.<topic>`.
- The engine creates the JetStream stream `WARDSIM_EVENTS` over `wardsim.event.>` at start.
- A timer firing is now an observable log entry and reaches its requester as an event.
- The API's server-sent-events bridge already forwards `wardsim.event.>` by `type` and `id`, so it
  carries the new envelope unchanged; `ui/src/types.ts` gained the `CloudEvent` type.
- HAPI's own subscription channels are switched off in compose.

**Acceptance**

| Check | Result |
|---|---|
| A subscriber receives every observable change for a simulated day, in order, each carrying its FHIR resource | **Pass** — against a stand-in for the bus, for the fixture hospital |
| A subscriber that disconnects for a simulated hour catches up on reconnect | **Written, not run** — `test_hospital_events_integration.py`, marked `nats`; needs a JetStream server (§0.45) |
| The wall test passes against a run that deliberately records internal entries | **Pass** — including an internal entry planted to look like a record change |
| An attempt to create a Subscription is refused with the documented wording | **Deferred to H15**, where the gateway that refuses it is built. HAPI's own subscription channels are disabled in compose meanwhile |
| `make ci` green | **Pass** |

**Notes**

- No `cloudevents` package was adopted: the JSON form is a dozen attributes and is modelled
  directly, so there was no licence to check.
- The out-of-process subscriber of the acceptance text was not exercised against a real NATS
  server in this phase; the publisher is tested through the same interface the bridge provides.

---

## H15 — World face: the FHIR gateway

**Status: done** · 9 December 2026

**Built**

- `services/api/wardsim_api/gateway.py` — the gateway. Reads pass straight through with an
  identity check and are reported to the engine. Writes are forwarded with the full representation
  forced, the before state is read from history, and the engine is told "started", "changed" and
  "finished". A short list of write forms is refused with an OperationOutcome. One pooled client to
  the FHIR server replaces the per-request one. A capability statement says what is supported and
  what is refused.
- `services/api/wardsim_api/routers/fhir.py` — `/fhir` now takes every FHIR method.
- `services/sim-engine/wardsim_engine/gateway.py` — the engine's side, the internal contract: on
  "started" it holds the clock and finishes the instant in hand; on "changed" it folds the write
  into the record view, records it, fires triggers and settles, all on the engine thread, before it
  answers.
- `services/sim-engine/wardsim_engine/triggers.py` — the three first triggers: a Communication to a
  person, a Task asking for a service, a planned or reserved location on an Encounter.
- The world gained what triggers act through: messages and inboxes, assigning a place to a waiting
  case, and a request's origin so a finished request can say so on the Task that asked for it.
- `wardsim_api/testing.py` — a small in-memory FHIR server for tests.

**Acceptance**

| Check | Result |
|---|---|
| Every write form H1 check 2 listed as capturable is captured | **Pass** — its §2, row by row, against the in-memory server |
| Every refusal is clean and documented | **Pass** — its §4, with the exact wording, and nothing reaches the server or the engine |
| A Task written by an agent joins a simulated person's queue and is worked | **Pass** — a Task asking for a room to be cleaned is worked by the unit's own staff; the Task is marked in progress, then completed |
| A Communication reaches an inbox | **Pass** |
| A reserved Encounter location answers a placement request | **Pass** — the waiting patient is settled in the room the agent chose, not the first free one |
| A senseless but valid write is stored and has no effect | **Pass** |
| A write and an engine batch aimed at the same resource in the same instant do not conflict | **Pass** — the agent's Task and the engine's update of it go to the same server in order, versions 1 and 2 |
| Every variation from standard FHIR is listed in one place | **Pass** — `REFUSALS` in the gateway, served in the capability statement; H25 turns it into the variations page |
| `make ci` green | **Pass** |

**Notes**

- These tests run against an in-memory FHIR server built to behave as the real one was seen to in
  H1 check 2. **The gateway has not been run against HAPI in this phase** (§0.45).
- With no engine answering — no run, or the v0.5 engine — the gateway is a plain proxy.
- A caller's credentials are for the gateway and are not passed on to the FHIR server.

---

## H16 — Observer face and measures

**Status: done, with one part not done** · 9 December 2026

**Built**

- `wardsim_world/measures.py` — the general forms, computed from the run log: count, duration,
  occupancy, queue, count by hour, and the gap between uses of a place, with the two filters
  (first of the day in a place; by a patient need). Unit definitions name which to record; a run
  manifest may ask for more. A shared point means the same thing in whichever unit it is reached.
- `wardsim_engine/observer.py` and `/api/observer/*` — the runs and their bundles, the run log, the
  truth beside the record, measures, and the simulator's health. Read-only.
- A run writes its measures into its bundle when it ends.
- A caller's trace ID is recorded against every read and write it makes through the gateway.

**Acceptance**

| Check | Result |
|---|---|
| A judge-shaped consumer reads a finished run's bundle and answers "what happened, when, and who did it" without touching the engine | **Pass** — the bundle summary, the log by sequence, kind and actor, and the measures written at the end |
| The measures from a run are counts, times and durations with no derived judgement anywhere in the payload | **Pass** — a test also refuses the words target, threshold, score, good, bad, breach, late in the output |
| A trace ID set by a caller appears against that caller's reads and writes in the log | **Pass** |
| An agent identity is refused on every observer endpoint | **Pass** — at the API (403, before the engine is asked) and again in the engine |
| `make ci` green | **Pass** |

**Not done**

- **Exporting the simulator's own health through OpenTelemetry** (Choice 7, part c). The health is
  available at `/api/observer/health`; no OpenTelemetry exporter was wired, and no dependency on
  its SDK was added. Trace correlation (part b) is done. Listed for the review.

---

## H17 — Replay

**Status: done** · 9 December 2026

**Built**

- `wardsim_engine/replay.py` — runs a bundle's run again from its recorded manifest and seed with no
  agents attached, putting each logged agent action back at the point in the world log where it
  originally arrived, and compares the two world logs entry for entry.
- `wardsim run replay <bundle>`.
- To make it possible: an agent write's changes are kept whole in the log, a control call keeps its
  body, the recorder is safe to write to from two threads, and injected actions are numbered apart
  from the world's own events so those numbers do not depend on how many actions arrived.

**Acceptance**

| Check | Result |
|---|---|
| A run driven by a scripted agent client replays to an identical log | **Pass** — a day at the fixture hospital with an agent that wakes on five timers, messages a person and asks for a room to be cleaned each time: the **world log** is identical, 2,000+ entries |
| A replay of a run whose agents were slow does not take the same wall-clock time | **Pass** — the replay holds the clock for nobody |
| A bundle whose log has been truncated fails replay with a clear message | **Pass** — both a log cut short and a torn last line |
| `make ci` green | **Pass** |

**What "identical" means here.** The comparison is of the *world log*: truth changes, record changes,
agent writes, timers, disruptions and messages. Entries about real time — clock holds, leases, the
run's lifecycle — are left out, because a replay has no agent to wait for. This is narrower than
"identical log" read literally, and is the only form in which a replay can be both exact and
quick. Logged in `ASSUMPTIONS.md`.

Also refused: a replay against content that has changed since the run was made.

## H18 — First content: the emergency department

**Status: done** · 9 December 2026

**Built — content (this commit; no file under `engine/` or `services/`)**

- Four vocabularies in `content/vocabulary/`: 9 services, 7 needs, 3 roles, 7 named points.
- Hospital package `community-200`: an emergency-department unit definition (arrival, triage,
  rooming, first assessment, nursing care and observation, laboratory / radiograph / CT only for
  patients who need them, decision, a bed request and transport only for patients being admitted,
  departure; sickest first; a time limit on the wait for a bay that produces leaving without being
  seen; record templates; 13 measures; conversation entries), one instance with 24 bays, and eight
  declared stand-ins for every other service.
- Hospital package `community-200-fast-track`, an **extension** of the first: a fast-track unit
  takes triage levels 4 and 5 with advanced-practice providers.
- Population package `community-adults`: 110 arrivals a day on the register's hour and weekday
  curves; seven researched journeys (G1, G3–G8) and five background journeys by triage level.
- Behaviour package `plain`; run manifests `ed-two-weeks` and `ed-two-weeks-fast-track`.
- A sourced README per package; `docs/DOMAIN.md` §14; `content/tests/`.
- Seven register rows added (`ed_arrivals_per_day`, `ed_condition_shares`,
  `ed_disposition_assumptions`, `ed_test_ordering_shares`, `ed_step_durations`,
  `ed_treatment_spaces`, `ed_staffing`), with dictionary and role rows. The register has 90 rows.

**Built — engine (three earlier commits, each general, none naming anything in the content)**

- `7cbac5f` — what the plan put in H18: package extension, run-manifest overrides, the resolved
  parameter set in the bundle, `wardsim content verify-codes`. Also `only_if` on a step and
  `waits_for` any request.
- `487dc00` — a unit may take only some patients (`only_if` on demand); the condition-mix analysis.
- `2fd71a6` — the truth store indexed by case and subject. Two simulated weeks: 140 s → 10 s.

**Acceptance**

| Check | Result |
|---|---|
| Each package validates; the three check together; both run manifests check | **Pass** |
| The diff for this phase touches no file under `engine/` | **Pass for the content commit. Not for the phase as a whole — see below** |
| A two-week no-agent run from a run manifest completes, with a measure for every quantity the unit names | **Pass** — 13 of 13 |
| Arrivals follow the register's curve | **Pass** — every hour within 1.6 points of the curve; Monday busiest |
| The same population runs unchanged against a second hospital, an extension, that divides the work differently | **Pass** — identical patients, times and needs; levels 1–3 in one unit, 4–5 in the other |
| A shared measure reads the same in both | **Pass** — same names, same points; arrivals add up |
| No comparison figure in any package | **Pass** — tested against `register-roles.csv` |
| Every parameter traces to a register row | **Pass** |
| Standard codes verified | **Pass** — `EMER`, `32485007` on tx.fhir.org |
| `make ci` green | **Pass** — 764 Python tests, 47 UI tests |

**Flagged for the review: the engine did change during H18.** The rule-9 acceptance says the phase
touches no engine file. Writing the first real unit showed the chain format could not say three
things any hospital needs: *this step only for some patients*, *this unit only for some patients*,
and *wait for a request made earlier*. They were added as general features with fixture tests that
use invented names, committed apart from the content, and the neutrality test still passes. The
honest reading: **a second unit of this general shape should now need no engine change; the first
one did.** H19 is the real test of that.

**What a no-agent run looks like (seed 7, two weeks, `community-200`):** about 109 arrivals a day;
median 26 minutes to first assessment (90th percentile 52); median 141 minutes in the department
for patients sent home, 242 for those admitted; 5 of 1,520 left without being seen; 12.6 of 24 bays
in use on average, all 24 at the peak. This is quicker than the national figures. Known reasons:
staff notice work instantly (H23), wards never fill (H19), and the step durations are assumptions.
**Nothing was tuned to hit the comparison figures**, beyond choosing assumed durations that are
plausible; closing the gap by fitting inputs to outcomes would defeat the judge.

**Not done**

- The register's curve of leaving against the wait is stood in for by a tolerance drawn per
  patient; the curve itself waits for H21.
- Seasonal variation is not loaded (the register's value is "flat").
- The fast-track extension repeats the whole emergency-department unit file to change one line,
  because an extension replaces whole unit definitions.

## H19 — The reference hospital, and starting full

**Status: done** · 9 December 2026

**Built**

- `wardsim_engine/snapshots.py` — named snapshots in a directory (`working/snapshots`, or
  `WARDSIM_SNAPSHOTS_DIR`), a snapshot's identity hash, and the loading rules.
- `wardsim_engine/warmup.py` and `wardsim run warmup <manifest>` — an ordinary run, unattended,
  for the length its manifest states; a snapshot is taken at its end, kept in the warm-up's own
  bundle (`snapshots/end.json`) and saved by name.
- A run manifest's `snapshot: <name>` starts from one; `warm_up: {length}` does the warm-up first
  with the run's own packages and seed. Either way the snapshot is copied into the new run's
  bundle (`snapshots/start.json`) and `manifest.json` gains `startedFrom`: which snapshot, its
  hash, what it was made from, and what differs.
- Simulated time carries on from the snapshot; the run must start at the calendar moment the
  snapshot was taken, and is refused otherwise. Disruptions are timed from the run's own start.
- The whole record is sent to the record server when such a run begins.
- Measures are given the truth the run began with, so occupancy and queues are right from the
  first minute and are averaged over the run, not over the warm-up as well.
- A run may have a seed of its own: what was drawn before the snapshot stays, what follows is new.
- A seed given with a run request is used in place of the manifest's.
- Replay of a run that began from a snapshot uses the copy its own bundle kept.
- Content: `runs/community-200-warm-up.yaml` (two weeks from 15 February 2027, seed stated),
  `runs/ed-four-weeks.yaml`; a travel time in the hospital definition; register row
  `travel_time_between_units` (91 rows).

**Acceptance**

| Check | Result |
|---|---|
| A four-week run from the warm-up snapshot completes unattended | **Pass** — 34 seconds; 3,116 arrivals |
| Occupancy, queues and in-flight work agree from the first simulated minute | **Pass** — 7 bays held at midnight, each by an active case whose patient is in the building; the occupancy measure reads 7 before anything happens |
| The same snapshot and seed give the same run | **Pass** — identical world log; another seed differs |
| Deleting the snapshot and re-running the warm-up reproduces it | **Pass** — same hash, fixture and real content |
| The snapshot loads under a second population and the bundle records both | **Pass** — patients in the building keep their drawn course; the new population governs arrivals |
| Under a changed hospital package it is refused | **Pass** — also another hospital, and another vocabulary version |
| `make ci` green | **Pass** — 783 Python tests, 47 UI tests |

**The four weeks, with no agents (seed 3):** median 27 minutes to first assessment, 145 minutes in
the department for those sent home, 258 for those admitted; 13 of 3,116 left without being seen;
13.5 of 24 bays in use on average. Neutral facts, not targets.

**Not done, and why**

- **"About 200 beds" has no beds yet.** The hospital package is the one written in H18: the
  emergency department real, everything else a stand-in. So "bed occupancy" in the acceptance was
  read as treatment-space occupancy. Wards that fill are not in the plan before H26.
- Travel time is one figure; with one modelled unit nothing travels yet.
- A behaviour change "drops the state of any plug-in whose implementation changed": no plug-in
  keeps state in a snapshot yet, so the list of what was dropped is recorded and is empty.
- Durations for patients already in the building when a run starts are not measured: their
  starting point is in the warm-up's log, not this run's.
- A snapshot of two weeks is about 15 MB of JSON, because finished cases are kept.

## H20 — Conversation and response: talking to a simulated person

**Status: done** · 9 December 2026 · *Milestone: an agent can read, act and talk.*

**Built**

- **The purposes** — a fixed list of four, `ask_availability`, `ask_fact`, `ask_check`,
  `ask_sign_off`, in our code system `http://wardsim.dev/fhir/CodeSystem/request-purpose`, carried
  as a `Communication.category`. A category from any other system declares nothing.
- **Replies in the world** — a delivered message is answered after the response plug-in's delay,
  **in the person's own time**: someone off shift gets to it when they are back, and someone who
  leaves before getting to it answers after they return. The reply event is data, so a snapshot
  holds it.
- **The default conversation plug-in** rewritten: the declared purpose, or else a fixed phrasing
  (`is {subject} tidy`); then an answer from the person's own state and first-hand knowledge. Not
  understood: a reply that says so and lists what that person can answer. No model.
- **First-hand knowledge** — the truth of the things a unit's catalogue says a role can speak
  about. It is not read from the record, so the two can differ.
- **The catalogue is data** — unit definitions' `conversation` entries (purpose, roles, subject,
  phrasings). `wardsim content catalogue <hospital>` generates the page; each hospital package
  carries the generated `CATALOGUE.md`, and a test fails if it is stale.
- **The reply in the record** — a `Communication` with `inResponseTo` the question, the person as
  sender, the asker as recipient, and extensions for understood, facts and the can-answer list. It
  is published like any other change to the record.

**Acceptance**

| Check | Result |
|---|---|
| An agent asks whether a room is clean and gets an answer consistent with that person's knowledge, which may differ from the record | **Pass** — the record is made wrong first; the answer is the truth |
| An unparseable question gets "not understood" with a list | **Pass** |
| A question to someone off shift waits until they are back | **Pass** — asked at midnight, answered after 07:00 |
| The catalogue is generated from content | **Pass** — change a phrasing in content and the page changes |
| The conversation plug-in passes its contract test; an odd replacement leaves everything else green | **Pass** — a plug-in that understands nothing and answers backwards: patients, places, steps and staff go exactly as before |
| `make ci` green | **Pass** — 799 Python tests, 47 UI tests |

**Not done, and why**

- **A sign-off and a check have no effect on the world yet.** They are answered — signed or not,
  what was found — but no step waits for one. Nothing in the content needs it yet.
- The response delay is the plug-in's default (five minutes typical); no behaviour package sets it.
- A busy person still answers after the same delay; attention arrives with human limits (H23).
- Patterns match one word for `{subject}`, the last part of a place's id (`treatment-bay-3`).

## H21 — Consequences of delay, level A+

**Status: done** · 9 December 2026

**Built**

- **A wait that can end by a hazard.** A step's `time_limit` is now a deadline *or* a hazard:
  `hazard: need:<code>` names a need of the patient's. The population supplies the curve — a
  chance per hour by hours waited, keyed by a need such as triage level — and it is stored on the
  patient at arrival. The world looks once for each hour waited and asks the **consequences**
  plug-in; the default (level A+) takes the alternative path with that chance, from a draw named
  by patient, step and hour.
- **Emergency department content** uses it: `leaving-hazard` in the population package, traced to
  the register's `lwbs_wait_curve`, on the waits for triage and for a bay. The stand-in
  "tolerated wait" of H18 is gone.
- **Time-critical steps are timed and not judged.** A step marked `time_critical` writes when it
  was ready, started and finished to the run log. Triage and the first assessment are marked.
- **The level-B hook.** A consequence may carry a change to the patient's needs. The default never
  sets it. A test plug-in that does is swapped in and passes the contract.
- **A content rule:** a time limit on a wait for a stand-in is refused. No consequence may depend
  on a drawn delay nobody can act on.
- Already present and now tested as consequences: work that misses its allowed hours happens the
  next day (`when_allowed`); a case not ready for its booked slot loses it (H12).

**Acceptance**

| Check | Result |
|---|---|
| Lengthening a single queue changes the rate of leaving, in the direction and rough magnitude the curve implies | **Pass** — nursing care per patient raised from 15 to 110 minutes: leaving goes from 0.25% of visits to 36%; the number who leave is within 25% of the sum of the curve's chances over the waits that happened |
| Who leaves follows the curve by triage level | **Pass** — nobody at levels 1–2; level 4 leaves at more than 1.3 times level 3's rate per hour waited |
| No consequence depends on a drawn delay for something an agent could address | **Pass** — the only limited waits are for triage, a bay or a chair; content that puts one on a stand-in is refused |
| A clinical course is unchanged by any delay | **Pass** — identical needs, durations and hazards for every patient in the usual and the slowed week |
| The log carries the timing of every time-critical step and no judgement | **Pass** |
| The level-B hook has a contract test proving an implementation can be swapped in | **Pass** |
| `make ci` green | **Pass** — 820 Python tests, 47 UI tests |

**Not done, and why**

- The curve is looked at **once an hour**, so nobody leaves in the first hour and people leave on
  the hour. The register's curve starts at 30 minutes; the hourly values are read off it at one,
  two, three and four hours.
- The hours waited **start again** when a patient moves from waiting for triage to waiting for a
  bay. One clock from arrival would need a wait that spans steps.
- "A discharge that misses the afternoon cut-off happens tomorrow" is tested on a bench unit. No
  real content has a discharge cut-off, because wards are stand-ins.
- In a slowed run the lowest-acuity patients wait for triage behind everyone's nursing care,
  because the ordering rule knows the acuity before triage has found it. Real triage is first
  come, first served. It is an ordering-rule limitation, noted for H23.

## H22 — Retirement of the v0.5 engine path

**Status: done** · 9 December 2026 · *One engine, not two.*

**Removed** (all of it is at the tag `v0.5.0` and in the git history)

- `services/sim-engine/wardsim_sim/` — the scenario runner, effects, built-in handlers, metrics
  computer, event mapping, pack loader, the old clock, engine, persistence and NATS adapter — and
  the 21 test files that went with it.
- From `wardsim_contracts`: the command catalogue and bodies, the v0.5 event envelope, the metrics
  and `RunScorecard`, the scenario manifest. What is left is the run lifecycle and the CloudEvents
  envelope.
- From the API: `mcp_server.py`, `routers/commands.py`, and the scenario, step, metrics and
  scorecard endpoints; the `mcp` dependency.
- `scenarios/` (the five packs), the `wardsim-scenario` skill under `.claude/skills/`, the
  operating-room FHIR extensions in `wardsim_fhir`, and a seed test that loaded a retired pack.
- From the UI: the scenario picker, metrics bar and charts, run comparison, case outcomes,
  disruptions panel, event chart, the scheduling page and its four operating-room views, and four
  dependencies nothing else used (`echarts`, `react-calendar-timeline`, `interactjs`, `moment`).

**Added or moved**

- A routing test, written and passing **before** MCP was removed.
- The `wardsim` command now lives in `wardsim_engine.cli`.
- The engine service's health server (`/healthz`, `/readyz` on 8081) moved to `wardsim_engine`
  and is started by the engine's entry point. The `WARDSIM_ENGINE` switch is gone.
- `GET /api/manifests` lists the run manifests a run can be created from; the UI has a run
  picker in place of the scenario picker, and its timeline shows the CloudEvents stream.
- **A leak closed:** `GET /api/events`, open to any caller, returned the whole run log including
  the truth. It now returns only observable entries. The whole log is on the observer face.
- The neutrality test now scans `services/` and `shared/` as well as `engine/`, with no
  allow-list beyond test fixtures.
- `README.md` and `CLAUDE.md` describe what is built; the v0.5 documents carry a banner.

**Acceptance**

| Check | Result |
|---|---|
| `make ci` green | **Pass** — 512 Python tests (about 310 v0.5 tests went with the code), 48 UI tests |
| No import of `wardsim_sim` anywhere | **Pass** |
| The neutrality test passes over the whole engine with no allow-list beyond test fixtures | **Pass** — and over both services and the shared packages |
| The OpenAPI document has no command or scorecard endpoint | **Pass** |
| Unknown paths still 404 correctly | **Pass** — now the API's own JSON 404; a known path with the wrong method is 405, where it used to fall through to MCP and return 404 |
| The UI builds | **Pass** — type check, lint, 48 tests, production build |
| Run controls, the clock, the event timeline and the FHIR browser work against a live emergency-department run | **Not run** — by the rule against standing up servers (§0.45). Covered by unit tests with a mocked API only |

**Not done, and why**

- **The UI was not exercised against a live stack.** It compiles and its tests pass; nobody has
  watched it drive a run.
- **The Helm chart and the compose smoke test still mention scenarios.** Compose's engine
  settings were corrected; the chart and the smoke test are H26's.
- The FHIR pages of the UI (patient chart, appointments, staff directory) were written for the
  v0.5 record. They are content-agnostic FHIR views and were left as they are; some will show
  little against an emergency-department record (there are no Appointments).
- `docs/DOMAIN.md` still has its operating-room sections; they are domain grounding, not design.

## H23 — Human limits in staff behaviour

**Status: done** · 9 December 2026

**Built**

- **A second staff-rules implementation, `human_limits`.** Each person looks for new work every
  so often, at moments of their own, instead of knowing the instant something is ready; work
  that became ready since their last look waits for the next one and is taken in a batch. Steps
  that can be interrupted are stretched by a background rate of interruptions, each costing a
  little time. The order work is taken in, once seen, is the simple rules' order.
- **A second response implementation, `variable`**: a reply after a time drawn from the behaviour
  package's own distribution.
- **Plug-ins read their numbers from the run's parameters** (`configure`), never from themselves.
  The world asks a staff rule when a person will next look, and comes back then.
- **Behaviour package `human-limits`** for the emergency department: a 10-minute look
  (assumed), 5 interruptions an hour for nurses and 9 for physicians (register), a minute each
  (assumed), replies at a median of 2.4 minutes (register). Run manifest
  `ed-two-weeks-human-limits`. Two register rows added (93 rows).
- The simple first-come-first-served rules stay the default and pass the same contract.

**Acceptance**

| Check | Result |
|---|---|
| With human limits a step sits ready before anyone notices it | **Pass** — the median wait from ready to started for triage goes from 0 to 192 seconds |
| The measured wait rises in a direction the register's figures make plausible | **Pass** — see the table below |
| The same content differs only in the waits, not in what work exists | **Pass** — identical patients, arrival times and courses; identical first case and steps for every patient; over 90% of shared steps start no earlier |
| Both implementations pass the staff-rules contract test | **Pass** |
| `make ci` green | **Pass** — 527 Python tests, 48 UI tests |

**One week of the emergency department, no agents, seed 7** (medians, minutes):

| | `plain` | `human-limits` |
|---|---|---|
| Arrival to triage | 5.3 | 9.2 |
| Arrival to first seen | 27.0 | 44.7 |
| Arrival to departure, sent home | 150 | 183 |
| Arrival to departure, admitted | 271 | 295 |
| Left without being seen | 1 of 755 | 12 of 755 |

Neutral facts. They move toward the national figures and are still short of them; nothing was
fitted.

**Not done, and why**

- Messages and pages do not interrupt the step a person is doing; interruptions are a background
  rate only, as the register's ruling says.
- "Batched rounds" are what periodic looks produce. There is no separate round with its own
  timetable; no content needs one yet.
- The ordering rule still knows a patient's acuity before triage (noted in H21). Unchanged.
- A behaviour package may key a parameter only by roles the hospital staffs, so
  advanced-practice providers take the default interruption rate.

## H24 — Hidden truth: the stale record

**Status: done** · 9 December 2026

**Built**

- **A second documentation implementation, `written_late`** — delay, the first of the four ways
  a record diverges. A share of the *changes* to things already in the record are written after
  a drawn delay; everything new, and the rest, at once. What is written is what was true.
- **Late, never out of order.** The documenter keeps, for each thing written about, when its last
  write still to come will land; a later write about the same thing never lands before it. That
  state is in snapshots.
- **Level zero.** With `record-lag-share` at zero the record and the truth agree at every instant,
  and the record is byte-for-byte what the default plug-in gives.
- **The record against the truth**, on the observer face: `GET /api/observer/divergence` lists every
  place, piece of equipment, person and patient whose record differs from the truth now, with the
  number of writes still to come. Closed to agents.
- **Staff who go by the board.** A ready step that needs a place in a particular state carries
  whether *the record* shows one free. Staff with human limits do not set off if it shows none;
  the simple rules walk in and look. When that passes over work the truth would allow, the run
  log says so (`passed_over_on_record`). When a late write lands, the unit is looked at again.
- **Behaviour package `stale-record`**, an extension of `human-limits`: 30% of changes late by a
  median of 15 minutes (both assumed). Run manifest `ed-two-weeks-stale-record`. Two register
  rows added (95 rows).

**Acceptance**

| Check | Result |
|---|---|
| At level zero the record and the truth agree at every instant | **Pass** — checked each hour of a day on the fixture and six times on the emergency department; and the record log equals the default plug-in's |
| Above zero a measurable lag appears, at the rate the setting says | **Pass** — 50% set, within five points measured; median lag within three minutes of the twenty set |
| An agent reading the record cannot tell which | **Pass** — a late entry is the same resource with the same fields; nothing observable names a delay |
| The truth never leaks onto the agent stream | **Pass** — every truth entry is internal; the open read path shows observable entries only; the divergence view refuses an agent |
| A staff rule acting on a stale record does the wrong thing, visibly, in the log | **Pass** — on the fixture: work needing a clean room is passed over while the board still says dirty, and starts minutes later when the entry lands |
| `make ci` green | **Pass** — 546 Python tests, 48 UI tests |

**Not done, and why**

- **A person's knowledge is derived, not stored.** The plan says to fill in the `knowledge` part
  of a person for the facts that reach them before the record. Since H20 a person's first-hand
  knowledge is read from the truth of the things their unit's catalogue lets them speak of, so
  they already know before the record does; nothing further is stored on them. A person in
  another unit knows nothing first-hand.
- **In the emergency department the lag does not yet change what staff do.** No step there needs
  a place in a particular state — a treatment bay has no clean or dirty state — so the lag shows
  in the record and to agents only. The misled-staff behaviour is proven on the fixture hospital.
- A wrong record, unrecorded facts and local practice are later work, as the plan says. The
  plug-in returns ordinary record writes, so each can be another implementation.
- Both numbers of the behaviour package are assumptions: the register has no row on how promptly
  entries follow events.

## H25 — The FHIR implementation guide and the agent documentation

**Status: done, with two acceptance items not met** · 9 December 2026

**Built** — everything under [`docs/fhir-ig/`](../fhir-ig/README.md)

- **The guide's pages** (`input/pagecontent/`): an index; the **agent guide** by task (find
  things, message a person, request work, answer a placement, learn what changed, hold the
  clock); **variations from standard FHIR** on one page; the **event stream**; the **control and
  observer reference**; the **request catalogue**; **coding and terminology**; **content
  authoring**.
- **FHIR Shorthand** (`input/fsh/`): five engine code systems, two that belong to the
  `community-200` content package, seven extensions each with its reason, and nine profiles of
  what the simulator writes. `sushi-config.yaml`; `make ig`.
- **The API reference** is generated from the service (`make openapi`,
  `reference/openapi.json`) and is the same every time: the FHIR gateway's routes were given
  fixed names.
- `docs/FHIR.md` is now a pointer at the guide. `STRESS.md` has every item answered.
- `wardsim content bpmn <hospital> <unit>` exports a chain as a BPMN 2.0 diagram.
- **Found by running the guide's own examples:** an emergency visit's `Encounter` named no unit
  until the patient was given a bay, so its creation was announced under no unit's subject. The
  content template now puts the unit on it from arrival.

**Tests that keep the guide true**

- Every request body in the agent guide is taken from the page and run against the reference
  hospital (`content/tests/test_agent_guide.py`): a message and its reply, a question about a
  thing, a fixed phrasing, a request for work followed to completion, a placement answered, a
  clock hold, a timer, and the subjects changes are announced under.
- Every refusal of the gateway is on the variations page word for word; every extension and code
  system the simulator can write is defined in the Shorthand and listed there, and nothing is
  defined that nothing writes.
- Every version of every resource written in a two-week run — 14,000 of them, eight resource
  types — parses under the FHIR R4B models and uses only what the guide defines.
- The API reference equals what the service generates; the event-stream page names every field
  of the envelope; every page the index names exists.

**Acceptance**

| Check | Result |
|---|---|
| The guide builds in CI | **Not met.** The Shorthand was written and **never compiled**: running SUSHI (`npx fsh-sushi`) was refused in the session that wrote it, as a download-and-run of outside code. SUSHI's licence was checked — Apache-2.0 — and it is adopted in `make ig`. A test checks the source is internally consistent; only SUSHI proves it compiles |
| Every resource written during a two-week run validates against its profile | **Not met as written.** Validated structurally against the FHIR R4B models, and against the guide's definitions of extensions and code systems. Not validated against the compiled profiles: that needs the built package and a validator (HAPI or the HL7 validator), neither of which was run |
| A scripted client written from the documentation can message a person, request work, answer a placement and subscribe to changes | **Pass**, with one qualification: the client applies the documented bodies where the gateway hands them to the engine. The HTTP path in front of that is tested separately with the gateway |
| Every extension and every refusal appears on the variations page | **Pass** |
| The STRESS checklist has no "to do" left | **Pass** |
| `make ci` green | **Pass** — 565 Python tests, 48 UI tests |

**What Sam needs to do to close the two items**

```bash
make ig
```

If it reports errors they will be in `docs/fhir-ig/input/fsh/`; the likeliest are FSH syntax
details in `profiles.fsh` (the `contains … named …` lines) and the complex extension
`reply-fact`. Loading the built package into HAPI and validating a run against it is then a
deployment step (H26 leaves it documented, not done).

**Not done, and why**

- Not loaded into HAPI, for the reason above.
- The guide is not rendered as a site (no IG Publisher run): it is not published, by decision.
- The capability statement the gateway serves is HAPI's own; it does not yet list what the
  gateway refuses. The variations page does.

## H26 — Deployment, hardening, release 0.6.0

**Status: done, with the live-stack items left for Sam** · 9 December 2026

**Built**

- **Compose**: content is mounted (`../../content`, or `WARDSIM_CONTENT_PATH`) rather than built
  into the image; run bundles and snapshots live on a `wardsim-working` volume; JetStream is on;
  `WARDSIM_IDENTITIES` is passed to the API; an identity provider (Keycloak) is present under
  the `identity` profile and used by nothing. The smoke test creates a run from a run manifest.
- **Helm**: the scenario settings and their volume are gone; content comes from a claim the
  operator names (`content.existingClaim`) or from the image; a working volume; the record-server
  setting; identities for the API; an optional, unused identity provider. Chart version 0.6.0.
- **The scripted-agent test** (`content/tests/test_scripted_agent.py`, in `make ci`): a client
  with no model reads the record, acts on it, waits on a timer and observes the event stream,
  against the reference hospital with the engine on its own thread.
  `wardsim_engine/scripted_client.py` is that client.
- **The soak** (`scripts/soak.py`; results in `findings/H26-soak.md`).
- **Licence audit**: `docs/DEPENDENCIES.md` rewritten from each package's own metadata.
- **Release preparation**: `CHANGELOG.md`; every package and the chart at 0.6.0.
- **`REVIEW_PART1.md`**.

**Acceptance**

| Check | Result |
|---|---|
| `make compose-up` brings the stack up and a four-week run completes against it with agents attached | **Not run — needs Sam.** By the rule against standing up servers (§0.45). The same four weeks with the scripted client attached completed in one process: 110 seconds, 1,343 client rounds, no failures |
| Helm lints | **Pass** — `helm lint`, and `helm template` with every option on |
| Deployment to a cluster | **Needs Sam** — none was reachable |
| The soak's numbers are recorded, without judging them | **Pass** — `findings/H26-soak.md`. HAPI's database growth was not measured: the soak keeps the record in memory |
| CI green, licences clean | **Pass** — 568 Python tests, 48 UI tests; every dependency OSI-approved |
| `REVIEW_PART1.md` is complete; every phase has a section here and a checkpoint commit | **Pass** |
| Nothing has been pushed, merged or tagged | **Pass** — 29 local commits on `full-hospital-expansion` |

**What the soak found** (recorded, not judged): memory grows by about 65 MB a simulated day and
reached 1.8 GB at four weeks, because nothing is ever removed from the truth store; the second
fortnight took nearly twice the first; the log is 375 MB as JSON and 46 MB as Parquet.

**Not done, and why**

- Nothing in this phase was run against a live stack.
- The identity provider is a container and nothing more: no realm, no client, no wiring.
- Loading the FHIR guide into HAPI is not configured, because the guide has not been compiled.

## After H26 — the first run against the live stack

**9 December 2026**, at Sam's request, after he brought the stack up with `make compose-up`.
This closes most of what H22 and H26 left as "not run".

**What was run**

| Check | Result |
|---|---|
| The six containers come up and answer | **Pass** |
| The compose smoke test | **Pass**, 8 of 8 — after the fixes below |
| A two-week run against real HAPI, from the API | **Pass** — `ed-two-weeks`, 99 seconds, 1,520 patients, about 15,000 resource writes, no errors in the engine log |
| The same on a hospital HAPI had not seen (`ed-two-weeks-fast-track`) | **Pass** — its new unit's places and staff arrive in the right order |
| The UI drives a run | **Pass** — reset, choose a manifest, Create run, Start; the state, the clock and the event stream update; no console errors |
| HAPI's database after two two-week runs | 75 MB (42 MB after the first) |
| Engine container memory during a two-week run | about 750 MB |

**Three defects it found, all fixed, each with a test**

1. **The opening write to HAPI was refused.** It is more than fifty resources, so it went as two
   transactions side by side, and the second referred to staff and places in the first before
   HAPI had committed them. *This is the "reference ahead of its target" case H13 logged as
   untested.* The server backend now writes what is referred to first: layer by layer in
   sequence, side by side within a layer.
2. **A run that could not be created left the engine stuck in `SEEDING`**, refusing every later
   request. It now returns to `IDLE` with nothing left behind.
3. **Measures of a finished run counted only the end of it** — 18 arrivals instead of 1,094 —
   on the observer face, because the recorder keeps only recent entries in memory. They are now
   computed from the run bundle's whole log.

Also: a failed transaction's error now says what the server said.

**Container start-up**

- Both Python services ran `uv run`, which synced the development tools over the network at
  every start. They now run from the environment built into the image, built with `--no-dev`.
- `pyarrow` moved from the development group to the engine service's dependencies, so a bundle
  written in the stack has its Parquet log.
- A `.containerignore` keeps the host's virtual environment, `.git` and `node_modules` out of the
  build context.

**Seen and not changed**

- The Python images are built for amd64 on this arm64 machine (the platform warnings in the build
  output), so they run under emulation.
- The UI's patient list shows a row of dashes for each patient: simulated patients have no name,
  gender or birth date, and the list does not show an id.
- The UI's event rows show simulated time in the browser's time zone; the header shows it in UTC.
- `podman compose up --force-recreate` did not replace the containers; `make compose-down` then
  `make compose-up` does. Volumes are kept.

**Still not run:** a cluster deployment; `make ig`; a run with agents attached against the stack.

## The research tables, removed from the branch and its history

**9 December 2026**, at Sam's instruction, before anything was pushed.

`DECISIONS.md` §14.5 says that of the research only the analysis scripts come into the repository,
and that they write only to `working/`. In H0 the sixteen derived tables were committed anyway,
under `docs/research/tables/`, and one more was added in H18. That was a mistake in
carrying out the decision, not a decision.

- The branch was rewritten so that **no commit contains those files**. All thirty commits have new
  hashes; the ones quoted in this file and in `REVIEW_PART1.md` were updated.
- The tables are under `working/research/tables/` on this machine, which git ignores, and the
  old location is ignored too.
- A local branch, `backup/full-hospital-pre-rewrite`, still holds the old history **with** the
  tables. It must not be pushed. Delete it once the rewritten branch has been checked.
- Four of the tables are hand transcriptions and cannot be regenerated by the scripts; they
  remain in the separate research project.

**What this does not remove:** the values the model uses. The parameter register, the findings
files and the content packages quote figures taken from those tables — the arrival curve, the
triage shares, the condition shares — each with its source. They are what the simulator runs on.

---

# Part 2 — the whole hospital and its viewer

Phases H27 to H60 of `DEVELOPMENT_PLAN_PART2.md`, on the same branch, under the same rules. One
review, after H60, in `REVIEW_PART2.md`. Each phase of part A ends by running
`scripts/baseline.py` against H27's baseline (`findings/H27-baseline.md`).

## H27 — Start; a baseline; and three debts later phases need paid

**Status: done** · 10 December 2026

**Built**

- **Finished things leave memory.** A patient who has departed, with no case running, no
  request open and no booking to come, is retired from the truth store with their cases, steps,
  requests and bookings; a place's finished cases and requests leave once none of its cases is
  running. Retirement is an event the world schedules for the end of the moment, and each removal
  goes through the store's one door with the actor `retire`, so the log says when each thing left
  and still holds every version of it. `World(retire_finished=True)` is the default; the small
  test worlds built by `make_world` and `bench` keep finished things unless asked, because many
  tests look at them afterwards.
- **`wardsim_kernel.History`** reads back the last version of everything a log mentions,
  removed or not, for tools and tests that look at a whole run.
- **Ids that survive retirement.** Cases, requests and bookings are numbered per subject from the
  highest number still live or recorded on the subject's new `tally` entity — never from a count
  of what is in memory.
- **The log is read one entry at a time at the end of a run.** The measures and the Parquet
  copy each held the whole log in memory at once. That, not the truth store, was most of H26's
  1.8 GB: during a run the store grew by about 4 MB a day; at the end, reading the log for the
  measures and the Parquet file took the rest.
- **A need is known only once found.** A step may say it `finds` a need. A need some step finds
  cannot order a queue until that step is done for the patient; until then the patient comes
  before anyone whose urgency is known, in the order they became ready. A step may also name its
  own `ordering`. The default staff rule's keys now have one shape for every ordering, so work
  under different rules can be weighed against each other.
- **A wait counted from a named point.** A deadline's `anchor` may be `point:<code>`; a hazard
  may give `hazard_from: point:<code>`. The point is kept on the patient (or on the case, for any
  other subject) only if some wait counts from it, first time only.
- **Content.** Both hospitals' emergency departments: triage `finds: [triage-level]`, and the
  wait for a bay counts its hours from `point:arrived`. The fast-track unit's quick look finds the
  level too.
- **The baseline**: `scripts/baseline.py`, `findings/H27-baseline.json` and
  `findings/H27-baseline.md`, with the tolerance each kind of number is held to.
- `ARCHITECTURE.md` §5.3 and the content-authoring page of the guide describe all of it.

**The audit: everything that counted or named by what is in memory**

| Where | What it did | Now |
|---|---|---|
| `World.start_case` | Numbered a case by counting the subject's cases | Highest live or tallied number, plus one |
| `World.request_service` | The same, for requests | The same |
| `World.book` | The same, for bookings | The same |
| `World._placement_answered` | Asks whether every request of a subject for a service is done | Unchanged and still right: a patient keeps everything while in care, and a place's requests leave only when none of its cases is running — which also stops an old, finished request from answering a new case's wait |
| `World._choose_unit` | Counts each unit's active cases | Unchanged: only active cases count |
| `Documenter.divergence` | Compares every entity in the store with the record | Now compares what is live; departed patients are no longer compared. Logged in `CHANGES_NEEDED.md` §7 |
| `ObserverFace` health | Reports the size of the store | Unchanged; it now reports what is live |
| `EngineHost` restart of arrivals from a snapshot | Reads the next ordinal from the pending arrival events | Unchanged: it never read the store |

**Acceptance**

| Check | Result |
|---|---|
| A four-week run in-process holds memory flat after the first days | **Pass for the engine.** The truth store holds 1,200 to 2,300 entities throughout four weeks, rising and falling with how busy the department is (it grew by about 2,500 a day before). The process grows by about 3 MB a simulated day — the FHIR record kept in memory by the soak's stand-in for HAPI (9,300 resources at four weeks), which a run against HAPI keeps on the server. Peak 353 MB for the whole four weeks with a scripted client, close of the run included (1.8 GB in H26); 112 s wall-clock, arm64 macOS laptop |
| Replay of a two-week run reproduces it exactly | **Pass** — `ed-two-weeks-human-limits` with the scripted client attached (60 placements made by it): 272,205 world-log entries, identical |
| The audit's list is here, and a subject with a retired case gets a new id | **Pass** — `test_a_subject_with_a_retired_case_starts_another_and_gets_a_new_id` |
| The lowest-acuity patients no longer queue for triage behind nursing care in a slowed run | **Pass** — with nursing care at 110 minutes, the median wait for triage at levels 4–5 is no longer than at levels 1–2 (`test_triage_is_first_come_first_served_whatever_the_level_turns_out_to_be`) |
| The baseline is committed | **Pass** — the before-and-after on one seed is in `findings/H27-baseline.md` |
| `make ci` green | **Pass** |

**Assumptions** — 118 to 121 in `ASSUMPTIONS.md`; `DECISIONS.md` §21, 149 to 152.

## H28 — Research for the whole of part 2

**Status: done, with many numbers marked as assumptions** · 10 December 2026

**Built**

- Four research passes, each by a subagent told to cite only pages it had opened and to quote the
  sentence each number came from; the reports were checked and condensed into
  `research/findings/I/` — `I1-staff.md`, `I2-equipment.md`, `I3-ed-or-clinic.md`,
  `I4-inpatient-imaging-lab.md`. Nothing was downloaded to disk.
- **37 new register rows** (staff frictions; device counts, cleaning, use, faults, repair, scanner
  uptime; emergency reasons for visit, age and sex; operating suite; outpatient clinic; wards,
  critical care, bed management, imaging and laboratory times), and two rows refreshed:
  `day_of_surgery_cancellation_rate` from 14% (multi-country) to 5% (United States), and
  `pacu_los` from an assumed 75 minutes to a sourced 80.
- `docs/DOMAIN.md` §15: staff through a shift, equipment, wards and critical care, bed management
  and transport, imaging and the laboratory, the operating suite, an outpatient clinic, and why
  patients come to the emergency department.

**Acceptance**

| Check | Result |
|---|---|
| Every parameter H29–H44 name is in the register, with a source or the word assumption | **Pass** — every topic the plan lists for H29–H44 has a row. 13 rows, or parts of rows, are **ASSUMPTION** because no readable source was found; they are listed below for the review |
| `DOMAIN.md` has a section for each kind of unit to be written, and for staff and equipment | **Pass** — §15 |

**Numbers entered as assumptions** (for the review): realised break minutes; ward and ED monitor
counts; ECG, ultrasound, mobile X-ray and defibrillator counts; ICU and ED pump counts and pump
use per bed-day; ECG recording time; imaging outage count and length; CT scanner and X-ray room
counts; borrow-and-fetch time; elective length of stay; bed-cleaning response; bed-assignment
time; CT and X-ray room times; lactate and PT/INR turnaround; OR room count and after-hours rooms;
the late-start shape; clinic slot lengths. Turnover time stays an assumption from part 1.

**Not found:** a published table of emergency reasons for visit by triage level. H30 takes the
fallback in assumption 124.

**Assumptions** — 122 to 124.

## H29 — Descriptive data in the record

**Status: done** · 10 December 2026

**Built**

- **The identity plug-in** (`identity`, the eleventh): `patient(request, rng)` gives a name,
  birth date, administrative sex and record number; `person(id, names, rng)` a name. The default,
  `DrawnIdentity`, draws each value by a named draw keyed on the subject: a sex by the
  population's shares, a given name for it and a family name from content's lists, an age band by
  its share and a birth date evenly within it counted back from the arrival day, and a record
  number from content's format filled with the source's position and the ordinal (unique
  together). Contract test; a population package may bind it.
- **Content schema.** A population's `identity` (name lists with a note of their origin, an age
  table, a sex table, a record-number format); a hospital's `name` and `staff_names`; a unit
  instance's `name`; a place kind's `name` pattern (`Bay {n}`).
- **The documenter** draws identity only when a template is rendered for a patient in the
  building and offers it as `{identity:family}`, `{identity:given}`, `{identity:birth-date}`,
  `{identity:sex}` and `{identity:record-number}`. Practitioners and places get their names as
  their base resources are written; units and the site in `write_static`. A base write of a
  `Patient` now **merges**, so a departure never wipes who the patient was. The observer's
  divergence compares against the same described resources.
- **Content.** `community-adults` has an identity section: hand-chosen name lists (74 given names
  for each sex, 132 family names, combined at random so no full name is anyone's), the NHAMCS age
  bands and sex shares (`patient-age-bands`, `patient-sex`, row `ed_visits_by_age_sex`), and a
  record number of source and ordinal. Both hospitals are named, with staff name lists, unit names
  and place names (`Bay n`, `Triage n`, `Chair n`). Registration is the emergency department's
  `arrival` template, which now writes the `Patient` as well as the `Encounter`.
- **The guide**: a `WardSimPatient` profile; `WardSimStaffMember` may have a name; the agent guide
  says where names are; `FHIR_COVERAGE.md` has a part 2 section; `CHANGELOG.md` records it under
  "Agent-visible".
- The code `http://terminology.hl7.org/CodeSystem/v2-0203#MR` was verified on tx.fhir.org.

**Acceptance**

| Check | Result |
|---|---|
| A patient's `Patient` resource gets name, birth date, sex and record number when registration is documented, and has none of them before | **Pass** — `test_a_patients_identity_reaches_the_record_when_registration_is_written`: each patient's name first reaches the record at the moment they arrive, which is when the emergency department writes registration |
| Two runs with one seed write identical identities | **Pass** (and a different seed writes different ones) |
| With the stale-record behaviour, the identity arrives late with the rest | **Pass** — some registrations land after arrival, none before |
| The truth dump test | **Pass** — four dumps through a day hold no patient name, birth date or record number, and no name of a person, place, unit or the hospital; `Patient` has no field for any of it |
| Baseline held | **Pass** — `scripts/baseline.py` reports nothing moved (identity uses its own named draws) |
| `make ci` green | **Pass** |

**Deviation:** the record number's `identifier` has a type and no `system` — see
`CHANGES_NEEDED.md` §7. Assumption 125.

## H30 — Why a patient came

**Status: done** · 10 December 2026

**Built**

- **Two new needs** in the shared vocabulary: `presenting-complaint` (the ten commonest NHAMCS
  reasons, `hip-injury`, `other-reason`) and `condition` (the seven researched conditions as
  SNOMED CT concepts). A need may now name the code `system` of its values, and
  `wardsim content verify-codes` looks those values up too.
- **Every journey draws a complaint**: the background journeys from `complaint-shares`
  (NHAMCS 2022 Table 9, row `ed_reason_for_visit_shares`), the same at every triage level
  (assumption 124); each researched condition's journey a fixed complaint and its condition.
  The engine holds only the codes, as needs; displays are in the guide's code system.
- **Templates.** A template part may carry `when:` and is written only if that placeholder has a
  value. The emergency departments write `Encounter.reasonCode` at registration (a chief
  complaint is taken then, so even someone who leaves before triage has one) and a `Condition`
  when a clinician has seen a patient who has a condition.
- **The guide**: the `reason-for-visit` code system; the agent guide and the content-authoring
  page; `CHANGELOG.md` under "Agent-visible".
- Codes verified on tx.fhir.org: seven SNOMED CT conditions, `condition-clinical#active`,
  `condition-category#encounter-diagnosis`.

**Acceptance**

| Check | Result |
|---|---|
| Every finished emergency visit in a two-week run has a reason in the record | **Pass** — 1,200+ finished encounters, each with one `reasonCode` |
| The share of each reason is within tolerance of its register row | **Pass** — each within three standard errors and a point of Table 9, among patients on no researched condition's journey |
| No code is unverified | **Pass** — `verify-codes` finds every code |
| Baseline held | **Pass** — nothing moved: the new needs are their own named draws |
| `make ci` green | **Pass** |

## H31 — Staff: qualifications, caseloads, and beds nobody can staff

**Status: done** · 10 December 2026

**Built**

- **Qualifications.** A shared `qualifications` vocabulary (speciality, skill, registration);
  a hospital's `role_qualifications`, and a unit instance's `qualified` (how many of a role and
  shift hold a further qualification). `Person.qualifications` holds the codes. A step may
  `require` qualifications of a role; it waits for a person who has them, and if nobody on shift
  has, the log says `waiting_for` with `why: qualification`. In the record:
  `Practitioner.qualification`, and `PractitionerRole.specialty` for a speciality.
- **Caseloads.** A unit definition's `caseload`: a role, a `staffing_limit` parameter, the kinds
  of place whose occupants need someone, and an optional cover service. A case gets a person
  responsible for it in the role when it first holds such a place, and keeps them while it does;
  `Person.responsible` lists their cases and `Case.carers` names them. The responsible person does
  that case's work in the role.
- **Places not staffed.** A patient may take such a place only if someone has room; otherwise
  the log says `waiting_for` with `why: no_staffed_place`. Free places beyond the spare caseload
  are `staffed: false`, written as bed status `C` (closed; verified on tx.fhir.org).
  `assign_place` — by staff or an agent — refuses a place nobody can staff.
- **The shortfall plug-in** (the twelfth), settled whenever responsibility may change (a place
  taken or freed, a shift change, an absence or return): `default` spreads the patients over
  whoever is left, over the limit if need be, and moves them back when room opens; `uncovered`
  leaves those past the limit with nobody, and their work in the role waits; `call_in` spreads
  and asks the unit's cover service for one person per `limit` patients over. Contract test.
- **A `staffing/<unit>/<role>` entity** records people, patients, how far over the limit, how
  many are uncovered, how many free places are not staffed, and any open cover request. A
  `staffing` measure form gives each as a level over time. Counts only.
- **Content.** A qualifications vocabulary; the emergency departments' roles hold theirs. No
  caseload is set anywhere yet: the emergency department stays as assumption 65 has it.

**Acceptance**

| Check | Result |
|---|---|
| Ten places and staff for six: six filled, four not staffed | **Pass** — `test_ten_beds_and_staff_for_six_fill_six_and_hold_four_as_not_staffed` |
| Adding a person opens places with no other change | **Pass** — eight filled once the fourth person returns |
| Removing one from a full unit behaves as each rule says | **Pass** — spread: two over the limit, nobody uncovered; uncovered: two with nobody, whose leaving starts only once room opens; call in: spread and a request to the cover service |
| A step requiring a qualification waits for a person who has it, and the wait names the cause | **Pass** |
| The staff-rule contract tests pass with caseloads on | **Pass**; the bench unit runs under all three shortfall rules |
| Baseline held, unchanged | **Pass** |
| `make ci` green | **Pass** |

**Assumptions** — 126 to 128.

## H32 — Staff: moving between units, and absence with a reason

**Status: done** · 10 December 2026

**Built**

- **Home and working unit.** `Person.home_unit`; `Person.unit` is where they work now. A unit
  instance's `may_work_in` says which other units its staff of a role may be moved to.
- **`World.move_staff`**, through the new **staff-move plug-in** (the thirteenth: default
  `AcceptIfAble`, second `KeepCover`, which refuses a move that would leave the unit over its
  caseload limit). An accepted move takes the travel table's time — the person is `travelling`
  and takes no work — and the unit left behind is settled by its shortfall rule. A move for a
  time sends them home when it is up, or as soon as they are free after it. Every decision is
  logged (`staff_move`: who, from, to, accepted, why, by whom, for which request).
- **Three ways to ask.** A disruption script's `move_staff` change (from, to, role, count, and
  hours if for a time). A rule: a call for cover from H31's `call_in` is a request to the
  hospital's `staff_move_service`; when it is answered the plug-in picks who goes, from those
  who may work there, by how much room their own unit has to spare. From outside: a `Task` for
  that service with `for` a Practitioner and `location` a unit. The gateway maps those two
  elements generally — a Task's `for` may now be a Practitioner, and its `location` a unit or a
  place — with no special case. A refused move ends the Task `rejected` with the reason.
- **Absence with a reason.** `staff_absent` may carry a `reason` from the hospital's
  `absence_reasons`; the person records it and since when; the record says it in
  `PractitionerRole.notAvailable` (description and start).
- **The roster ahead of time.** `World.roster(until)`: every person's shifts as spans to come,
  and the scripted absences, returns and moves still pending.
- **The record and the guide**: extensions `home-unit` and `may-work-in`; the agent guide says
  how to read where staff work and how to ask for a move; `CHANGELOG.md`.

**Acceptance**

| Check | Result |
|---|---|
| A script moving two nurses from one test unit to another opens places in the second and applies the shortfall rule in the first; the move shows in the truth, the log and the record | **Pass** — u2 goes from 2 to 6 patients; u1 is left with two nurses for six, two over the limit; `Person.unit`, two `staff_move` entries, and the PractitionerRole's location and `home-unit` |
| A request for a move from an agent identity is accepted or refused by rule and logged with its cause | **Pass** — accepted to a unit the person may work in, refused (`not-allowed`) to one they may not; `KeepCover` refuses a move that would leave its unit short |
| Baseline held, unchanged | **Pass** |
| `make ci` green | **Pass** |

**Assumptions** — 129 to 131.

## H33 — Staff: breaks, handover, staying late, and who has noticed

**Status: done** · 10 December 2026

**Built**

- **Breaks**, when the behaviour package sets `break-length` (and optionally `breaks-per-shift`,
  `break-taken-share`): spread evenly over what is left of a shift; each is taken or logged as
  `break_missed` by a named draw; while `on_break` a person keeps their patients and takes no new
  work; one that falls due while they are busy is taken when they are free (`Person.break_due`, so
  a snapshot keeps it).
- **Handover**, when the behaviour sets `handover-per-patient` (keyed by role): after every shift
  that changes at a moment has changed, each free person leaving is paired with one arriving of the
  same role and unit; both are in `handover` for the per-patient time times their patients (those
  they are responsible for, or their share of the unit's patients without a caseload). Neither
  takes new work; responsibility passes when it ends. Logged as `handover`.
- **Staying late**, always: `Person.staying_late` is set when a shift ends while they are busy, and
  cleared when they are freed.
- **Noticing**, with staff rules that look now and then: the first time anyone sees a piece of
  ready work is logged as `noticed`, with who and when. `HumanLimits.seen_at` gives the moment.
- A new parameter kind, `staff_time`, carried by behaviour packages.
- **Content**: the `shift-frictions` behaviour package (extends `human-limits`) with numbers from
  `handover_duration`, `physician_handover_duration` and `nurse_break_pattern`; the run manifest
  `ed-two-weeks-shift-frictions`.

**Acceptance**

| Check | Result |
|---|---|
| A shift change with handover delays new work by the handover time and loses nothing | **Pass** — work ready at 19:00 starts at 19:03 with a three-minute handover, at 19:00 without; every case completes |
| A break removes a person for its length and returns them | **Pass** — on a break from 13:00 to 13:20; work waiting starts at 13:20 |
| Baseline held, unchanged with these off | **Pass** |
| With them on, the change in each measure is recorded and described | **Pass** — `findings/H33-shift-frictions.md` |
| `make ci` green | **Pass** |

**Assumptions** — 132 to 134.

## H34 — Equipment: kinds, where a device is, and lending

**Status: done** · 10 December 2026

**Built**

- **Kinds described by content.** `EquipmentKind` gains `mobility` (`mobile` or `fixed`), `at`
  (where a fixed one stands), `rests` (`store` or `where_used`), `lend_to` (units, by id or
  definition, that may borrow one) and `cleaned` (a parameter, used from H35). Checked: a fixed kind
  must say where it stands, at a place kind its unit has.
- **Where a device is.** `Equipment.location`: a place or a unit's store. A mobile device goes to
  the place of the work while held, then rests where its kind says; a fixed one never moves.
- **Fixed devices are places a patient goes to.** A step needing one is done at the place it
  stands and queues while that place is in use.
- **Lending**, the fourteenth plug-in: `default` never borrows; `borrow` fetches the first free one
  from a unit the kind allows. A fetched device is `fetching` for `equipment-fetch-time` (or the
  travel table's time), then free at the borrower (`lent_to`) while staying its owner's (`unit`);
  after use it is `returning`, then home. Logged: `equipment_lent`, `equipment_returned`.

**Acceptance**

| Check | Result |
|---|---|
| A test unit with three mobile devices and five patients who need one shows two waiting on the kind | **Pass** |
| With borrowing allowed, a device comes from a second unit after the fetch time and goes back | **Pass** — two fetched, starting at the five-minute fetch; both back in their own store, free, an hour later |
| Baseline held, unchanged | **Pass** (the emergency department has no equipment yet) |
| `make ci` green | **Pass** |

**Assumption** — 135.

## H35 — Equipment: faults, maintenance, history, and the record

**Status: done** · 10 December 2026

**Built**

- **Faults.** A kind's `faults` (an `event_rate` per year, a new unit `per_year`) and `repair`.
  Each device draws the gap to its next fault exponentially, keyed on itself and its fault count;
  it is `faulty` for the repair time, then back, and the next is drawn.
- **Planned maintenance.** A kind's `maintenance_every` and `maintenance_takes`. Each device has a
  phase of its own within the interval, so a kind's devices are not all away at once;
  `Equipment.maintenance_due` holds the next start, and `World.roster` lists every start to come.
- **In use when it falls due:** the fault or maintenance waits (`due`) and takes the device out as
  soon as it is let go — or comes home, if lent.
- **Cleaning** between patients, where the kind gives `cleaned`: `cleaning` for that time after each
  use, then free.
- **Forced by a script:** `device_fault` and `device_maintenance` changes, for a named device or the
  first of a kind in a unit, for given hours or the kind's own time.
- **Logged against the device** (`device_out`, `device_back`, `device_due`, `device_cleaning`, and
  every status change), so its whole history is read back by its id.
- **The record.** `Device.location` is where it is now; extension `owning-unit` whose it is;
  `deviceName` from the kind's `name` (`Monitor {n}`); `status` `inactive` while out of service.
  Planned maintenance is not written (plan §10 item 2).

**Acceptance**

| Check | Result |
|---|---|
| A fault takes a device out and puts it back | **Pass** |
| A scheduled maintenance appears in the roster of the run before it happens | **Pass** — both monitors listed, and the first goes out for four hours at the listed moment |
| A device's whole history can be read from the log by its id | **Pass** — its uses (held, by which case), its cleans, its faults and returns |
| Baseline held, unchanged | **Pass** |
| `make ci` green | **Pass** |

**Assumption** — 136.

## H36 — Places and movement

**Status: done** · 10 December 2026

**Built**

- **In transit.** When a unit across the hospital answers a patient's request, the patient sets
  off: `Patient.unit` is `None` and `transit_from`, `transit_to`, `transit_by` and
  `transit_since` say where from, to, with whom and since when. With `travel.escort` (a role of a
  unit) someone free of that role takes them, and walks back afterwards; with nobody free the
  request waits (`awaiting_escort`) and the patients go oldest first as escorts free up. Logged:
  `transit`, `arrived_in_unit`, `waiting_for` (escort).
- **Placement held on the way.** The case at the other end is created when they set off, with
  nothing made ready; the place its first work needs is held for it if one is free (logged
  `place_held`, and written with the chain's `documents_on_hold` template if it has one — so
  `Encounter.location` can show a planned place). Their work begins, and the case's `started` is
  set, when they arrive. A subject the population did not draw falls back to the old timed start.
- **Waiting areas.** Place kinds marked `waiting`, listed in a unit's `waiting` in order of use:
  one place is one seat. A patient waiting for a step and holding no place sits in the first with
  a seat free, gives it up when a step takes them somewhere, and the longest-waiting unseated
  patient takes it. With every seat taken they wait holding nothing.

**Acceptance**

| Check | Result |
|---|---|
| In a test fixture with invented names, a patient moving between two units is in neither and listed as in transit with the person moving them | **Pass** — and a place is held for them at the other end; their work there begins on arrival (17 minutes, after a seven-minute walk) |
| A waiting area of ten holds ten and the eleventh waits where content says | **Pass** — ten chairs, the eleventh in the corridor the unit lists next, the twelfth standing |
| Baseline held, unchanged | **Pass** |
| `make ci` green | **Pass** |

**Assumption** — 137.

## H37 — What a run records about itself

**Status: done** · 10 December 2026

**Built**

- **Every entry names what it involves.** The world gives the recorder a function, run where each
  entry is made, that adds `involves` — subject, places, people, devices, units — to every truth
  change and every note and disruption, read from the entity or the note itself, never guessed
  afterwards.
- **Disruptions say what they are.** A scripted event may carry a `name` and `description` (the
  script's own otherwise); every disruption entry says them and whether it was `planned`.
- **Requests and conversations** were already followable from the log — a request's creation,
  answer and close with who asked, of which service, for whom and who answered; a message's
  question, sender, reply and times. `involves` now ties each to its subject and people.
- **Agent writes and their effects.** The write's entry holds the gateway's `requestId`; while it
  is applied, the recorder and the record view carry its entry as the cause of everything recorded
  or written meanwhile, so the record writes they lead to — even those written at the end of the
  instant — name it. The event publisher puts the request id on each such CloudEvent as
  `causedby` (a new field of the envelope; `make schema` run). The answer to the write carries
  `X-WardSim-Request`.
- **Headers on every answer** from `/fhir` and `/api/sim`: `X-WardSim-Run`, `X-WardSim-Sim-Time`,
  `X-WardSim-Sequence`, from a new engine control action `stamp` that needs no identity and is not
  itself recorded; exposed to browsers by CORS.
- **The log's format version**: `logFormat` 2 in the bundle's manifest; a bundle without it reads
  as 1. Replay ignores the request id, which only a live gateway has.
- **The rough reducer**, `wardsim_kernel.history.rough_state_at`.
- The guide: the event-stream page (`causedby`), the agent guide (the headers).

**Acceptance**

| Check | Result |
|---|---|
| For fifty random moments of a two-week run, the rough reducer's truth and record equal the engine's at that moment | **Pass** — `ed` under `stale-record`, so the record lags; compared at settled instants, when the record batch is in the log |
| A test reads the log and, with no other input, lists for one patient every place, person, device, request and conversation they were part of | **Pass** for places, people, requests (and devices, where a unit has them). The reference run has no conversations without agents; a message's entries name the person and the place asked about, tested by the H36-era conversation tests' entries |
| An agent's write and the event it causes share an id | **Pass** — the Task the agent wrote and the engine's "in-progress" on it both carry the write's id |
| Every gateway response carries the three headers | **Pass** — refusals included |
| `make ci` green | **Pass** |

**Assumption** — 138.

## H38 — The other ways a record goes wrong

**Status: done** · 10 December 2026

**Built**

- **`ImperfectRecord`**, a second implementation of the documentation plug-in bound as
  `imperfect`, extending `WrittenLate`. Three scenario settings, each with a register row that
  says it has no claim to realism: `record-gap-share` (a change never written),
  `record-wrong-share` (written with a plausible other value: held for free, absent for present,
  departed for in care) and `record-rounds-every`, keyed by unit (a unit that writes its changes
  only at its rounds). Draws are named by the change and what it changed to.
- **Only what the truth can check**: the simulator's own writes of places, devices, staff
  availability and patients' presence, after their creation. Template writes — registration, the
  Encounter, a Condition — are never touched, so identity and every name stay whole.
- **Each write says how faithful it is** (`RecordWrite.kind`); the documenter keeps, against the
  thing's own write, why the record is not faithful about it, clears it when a faithful write lands,
  and the observer's divergence reports it as `kind`. Snapshots keep it.
- **Three behaviour packages**, each extending `stale-record` with its lag set to zero so that only
  its own kind shows: `wrong-record`, `gappy-record`, `local-practice` (the emergency department
  charts at hourly rounds).

**Acceptance**

| Check | Result |
|---|---|
| With each behaviour, the observer's divergence lists differences of that kind and no other | **Pass** — looked at every quarter hour for two days; only places, staff and patients' presence |
| With none, the record equals the truth wherever the truth is documented | **Pass** |
| Under every behaviour, every `Patient` that exists carries a complete identity | **Pass** |
| `make ci` green | **Pass** |

**Finding:** a gap or a wrong entry lasts only until the next write about the same thing, because
the simulator writes a thing whole each time; most are healed within the instant. Recorded as how
it behaves, not changed. `record-rounds-every` is keyed by unit, which ties the `local-practice`
package to a hospital with an `ed-1`; assumption 139.

**Test speed (10 December 2026, at Sam's request):** `make test` now runs pytest across all cores with pytest-xdist (MIT), each file on one worker so shared set-up runs once: the Python suite takes about 1 min 45 s instead of 6 min. During a phase only the tests a change touches are run; the full suite once, before the checkpoint commit.

## H39 — Small debts from part 1

**Status: done, with one item not done** · 10 December 2026

| Item | Result |
|---|---|
| An extension can change one line of a unit definition | **Done.** `units/<name>.patch.yaml` in an extension: `patch:` the unit, `set:` paths to values — dotted, `[n]` an index, `[id]` the list item whose `chain`, `step`, `kind`, `role`, `service`, … is that id. The result is checked as a whole unit definition. The fast-track hospital's copy of the emergency department is now a patch of two lines |
| A check and a sign-off change something in the world | **Done.** A check answered: the person has looked, and the record about that thing is written as it is now — whatever was late, wrong or missing — and writes still on their way that describe it as it was no longer land. A sign-off given: recorded on the subject's active cases (`Case.signed_off`, by whom); a step may `needs_sign_off` and waits for it, saying so |
| A message can interrupt the step in hand, by a plug-in rule | **Done.** The response plug-in may offer `interrupts(person, message)`; a new implementation, `interrupting`, stops interruptible work for a request to sign off or to check. The default interrupts nothing |
| The capability statement lists the gateway's refusals | **Done** — already in its text since H15; now also `conditionalDelete: not-supported` on every resource and the security description |
| Seasonal variation is loaded | **Done.** A source's `by_month` (twelve factors); the arrivals plug-in follows the calendar month. `community-adults` loads the register's flat year; a January at 1.15 brings 15% more, tested |
| The images build for arm64 as well as amd64 | **Done, not run.** Nothing forced amd64; `make images-multiarch` builds both as one manifest each. Not run: building pulls images |
| OpenTelemetry health export, if cheap | **Not done** — not cheap; see `CHANGES_NEEDED.md` §7 |

**Acceptance:** every item marked in `CHANGES_NEEDED.md` with its reason — **Pass**. Baseline held,
unchanged — **Pass**. `make ci` green — **Pass**.

**Milestone (H39):** the engine can express everything in the backlog.

## H40 — The first unit, completed; and the layout

**Status: done** · 10 December 2026

**Built**

- **Devices in the emergency department**, as the research supports (`findings/I/I2`): a patient
  monitor at every bay (24), an infusion pump for every two (12), two ECG carts — each with its
  fault rate, repair time, yearly planned maintenance and cleaning between patients, and a name
  staff use (`Monitor 3`). Three steps use them: patients triaged 1–3 go on a monitor from rooming
  until they leave; a nurse records an ECG for a patient who came with chest pain; level 1–2
  patients have an infusion while treated. The fast-track hospital's emergency department inherits
  all of it through its patch and has devices for its 20 bays.
- **`layout.yaml`**, with its schema (`Layout`, exported by `make schema`), loader, checks in
  `check_package`, `layout_of` and its default, and `wardsim content layout <hospital>`. Both
  hospitals have one: where each unit sits, words for each kind of place and device, the acuity
  need, four timeline strips, and the chart's sections by FHIR type. Unit names stay in the record
  (rule 4), not in the layout.
- Each hospital's `CATALOGUE.md` regenerated (unchanged: the devices add nothing staff are asked).

**Acceptance**

| Check | Result |
|---|---|
| The layout check passes for both hospital packages | **Pass** |
| A hospital with no layout file gets a usable default | **Pass** — the fixture hospital: one cell a unit, words for every kind, strips and a chart |
| The emergency department's measures differ from the baseline only where waits for equipment explain it, and that is described | **Pass** — `scripts/baseline.py` finds nothing outside tolerance. Over three days about 90 patients a day go on a monitor (none waits), 16 have an ECG (a few wait for one of the two carts, which with ten minutes of a nurse's time each is too little to move a measure), and 27 an infusion (none waits). The baseline is not rewritten |
| `make ci` green | **Pass** |

## H41 — Wards, critical care and bed management

**Status: done, with three engine changes forced by content** · 10 December 2026

**Engine changes forced by content (rule 8; DECISIONS 171)** — each general:

1. `Chain.patient_comes` (default true): work done about a patient elsewhere — finding a bed — has
   no travel and does not move them.
2. `Step.reserves`: a step holds a place for its subject in another unit that offers a service and
   takes them, waiting until one is free, in the state asked and staffed (the log names the cause:
   `no_place_free`, `no_place_ready`, `no_place_staffed`, with the counts); the emptiest such unit
   first. `Patient.reserved`; that unit then answers the service; the place is taken on arrival;
   a reservation counts against caseload room.
3. A case whose subject is a place works on that place in whichever unit it is (cleaners on wards).

Also: a sick call (`staff_absent`) now takes people on shift first.

**Content**

- **Units**: `medical-ward` and `surgical-ward` (beds clean or dirty; one nurse for five, the
  caseload of H31; admission, stay, a ward round from 10:00 to 18:00 declaring them ready, the
  patient's own arrangements, discharge; the bed left dirty and its cleaning asked for);
  `critical-care` (one nurse for two, a monitor a bed, step-down to a ward); `patient-placement`
  (coordinators who find and hold a clean staffed bed of the right kind, `patient_comes: false`);
  `environmental-services` (cleaners who clean ward and ICU beds where they are).
- **The hospital**: four medical wards and a surgical ward of 32 beds (160), a 12-bed ICU,
  placement and cleaners; the bed and stay stand-ins removed. Ward names (`Ward 3 East`) in the
  record. The fast-track hospital has the same units.
- **The population**: every journey draws an inpatient length (register fit, mean about 5.2 days),
  a critical-care length (median 1.57 days), the kind of ward, and the patient's arrangements to
  leave; critical-care patients step down to a ward; a new source of seven direct admissions a day
  in working hours (a third of non-maternal stays). Ward admission registers a patient who came
  straight to the ward.
- **Register**: rows `ward_nursing_step_times`, `discharge_window`, `inpatient_service_mix`,
  `direct_admission_hours`, `discharge_arrangements` (all assumptions); `boarding_time` and
  `bed_turnaround_time` become comparison figures. Layout boards and strips for the new units.
  `IMP` verified on tx.fhir.org.

**Sizing, not tuning.** A first run with four wards ran them 94% full: about 23 admissions a day at
about five days needs about 150 beds at three-quarters occupancy, so a fifth ward (32 beds) was
added — the number of beds is the hospital's, not fitted to a measure. A first discharge window
gave 34% of discharges by noon; ward rounds were moved to start at 10:00, an assumption.

**Acceptance** (weeks three to six of a six-week run, seed 27)

| Check | Result |
|---|---|
| Admitted emergency patients wait for a ward bed for a cause the log names | **Pass** — `no_place_free` and `no_place_ready` (none free; free but not yet clean) |
| The wait's distribution is recorded beside the register's source figure | Decision to departure for admitted patients over two weeks: median 98 min, p90 223 min (plain). The register's `boarding_time` (now a comparison figure) is a national median of several hours in crowded departments; this hospital is not crowded at 77% ward occupancy |
| Ward occupancy within tolerance of its row | **Pass** — 77.2% against 75.3% (`bed_occupancy_rate`) |
| Length of stay within tolerance of its rows | **Pass** — ward mean 4.65 days against about 4.8 for this mix; ICU median 1.75 days against 1.57 |
| Discharge timing | 16% by noon and median 15:06, against 13% and 15:00 (`discharge_hour_distribution`) |
| A ward short of staff holds beds as not staffed | **Pass** |
| No engine change | **Not met: three general changes, flagged above for the review** |
| `make ci` green | **Pass** |

The emergency department's baseline was rebased: see `findings/H27-baseline.md`.

**Assumptions** — 140 to 142.

## H42 — Imaging, the laboratory and transport

**Status: done; turnarounds come out below the register's figures, reported not tuned** · 10 December 2026

**Built**

- **Imaging** (`imaging`): three X-ray rooms and two CT rooms, each with a fixed machine (faults,
  repairs and monthly maintenance from `imaging_equipment_uptime`), three radiographers by day and
  one by night, a radiologist on each shift. An examination holds the room, the machine and the
  radiographer; a report follows. `patient_comes: false` — the patient is not moved in the model
  (assumption 143).
- **The laboratory** (`laboratory`): a specimen travels by tube (median 4 min), a scientist loads it
  (3 min, assumed), the analyser runs it (14 min). Two scientists by day, one by night.
- **Transport** (`transport`): porters — two by day, one by night — named as the hospital's travel
  escort, so every patient moving between units is taken by one (H36). The emergency department's
  "request transport" steps are gone: the porter is the transport.
- **No stand-ins remain** in `community-200` or the fast-track hospital. `community-200-stand-ins`,
  an extension, keeps imaging, the laboratory and transport as stand-ins so the simpler hospital
  still runs.
- **Engine (logging only):** a step waiting for a kind of device says why, once — all in use, or
  out of service — with how many of each status.
- Register rows `imaging_report_time` (assumption) and `lab_analysis_time`; layout boards and
  device words for the new units.

**Acceptance** (ten days unless said)

| Check | Result |
|---|---|
| With the scanner out of service by script, requests for it wait and the log says why | **Pass** — both CT scanners down for eight hours from 09:00; three CTs asked for meanwhile wait, the log says `device_out_of_service`, and all are done once they are back |
| The turnaround distributions match their rows within tolerance | **Not met, reported.** Laboratory request to result median 22 min (receipt to result 17) against 20–60 min by test in `lab_turnaround_by_test`; CT order to report median 67 min against order to completion 108 in `imaging_turnaround_ct_ed`. The sources are busy academic departments with queues this hospital's load does not build: the laboratory's own queue was 22 of 36 minutes in the one breakdown found. Not tuned |
| No patient is in transit without a porter | **Pass** — 357 transits in three weeks, every one with a porter; patients waiting for one are logged (`escort`) |
| `make ci` green | **Pass** |

The emergency department's baseline was rebased again (`findings/H27-baseline.md`) and now watches
the emergency department only.

**Assumptions** — 143, 144.

## H43 — The operating suite and an outpatient unit

**Status: done; first-case starts near the register, lists overrun more often than it says** · 10 December 2026

**Built**

- **Engine: booked patients.** A population source of kind `booking` sends patients to fill the
  sessions a unit's booking demand names (`books.sessions`, `books.arrive_before`): each bookable
  place, slot after slot, a day ahead. Whether each patient comes, how early or late
  (`punctuality`), and whether the case is called off on the day are drawn by name when it is
  booked. A booked patient's case begins when they arrive; a step marked
  `not_before: booked_start` waits for the slot. A booking that is due with nobody there is
  `awaited`; one they never come to, `not_attended`; one called off, `cancelled`, and its slot is
  free. The words are plain: the log judges nothing.
- **Engine: table draws for durations.** A `table` parameter used as a duration draws one of its
  keys by its share.
- **The record:** a booking is an `Appointment` (`booked`, `arrived`, `noshow`, `cancelled`) with
  the unit's `HealthcareService` as participant, and the `Patient` once they have come. An
  operation is a `Procedure`, SNOMED CT `387713003` (verified on tx.fhir.org). Encounters for
  operations and clinic visits are `AMB` (verified).
- **The operating suite** (`operating-suite`, `theatres-1`): four rooms with weekday lists 07:30–15:30
  booked in 160-minute slots (three cases a room), eight pre-operative bays, eight recovery bays.
  Patients come 90 minutes ahead, are got ready, wait for their slot, start a little late
  (`late_start_minutes`), are operated on for their own drawn time (`case_duration_mix`), and
  recover (`pacu_los`); the room is turned over (`turnover_time`) before the next. One who stays
  has their bed asked for at check-in and waits in recovery until it is found. A theatre shift,
  06:00–18:00; recovery stays open evenings and nights.
- **The outpatient clinic** (`outpatient-clinic`, `clinic-1`): three consulting rooms, morning and
  afternoon sessions of 20-minute slots, a 20-seat waiting room (a place, H36). Patients come early
  or late as `clinic_arrival_punctuality` says; 7% never come (`no_show_rate`).
- **Population:** journeys `elective-day-case` (70%) and `elective-inpatient` (30%, then a surgical
  ward), and `clinic-visit`. Direct admissions fall from 7 to 4.4 a day: the planned operations
  that stay were among them. The surgical ward grows to 44 beds.
- Both extension hospitals carry the new units; layouts place them.

**Acceptance** (three weeks, seed 7, unless said)

| Check | Result |
|---|---|
| A week's operating list runs with late starts and overruns whose distribution matches its row | **Partly met.** First cases: 47% within 5 minutes (row 60%), mean 9.4 minutes late, SD 10 (row +4.9, SD 15.9), some over an hour. The latest room ran past 15:30 on 14 of 15 weekdays against 59% in the row: every slot is booked the same length, so a long case at the end of a list runs over. Reported, not tuned; `CHANGES_NEEDED.md` §6 |
| A cancelled case frees its slot | **Pass** — 3% of cases are called off on the day; no case starts for them and the log says so |
| The outpatient waiting room fills and empties with the session | **Pass** — empty at 06:00 and 22:00, in use through each session |
| Codes verified; `make ci` green | **Pass** |

Beside the register, for reference: clinic wait from the later of check-in and the slot, median
5.8 minutes (row 4.1), 23% over 15 (22.4%), 6% over 30 (9.1%). Recovery median 103 minutes
including handover; 10% of patients who stay wait over three hours in recovery for a bed
(`pacu_hold_rate` 5%, range 2–15%). Ward occupancy 73.6% (75.3%).

A test changed in meaning: under the stale record a theatre nurse may pass over a room the record
still shows dirty; the note is said, internally, where H24's test had expected none at all.

**Assumptions** — 145 to 150.

## H44 — Disruptions, run manifests, and a soak

**Status: done; the soak found two leaks, both fixed** · 10 December 2026

**Built**

- **A disruptions library** (`content/disruptions/`): `sick-call`, `surge`, `scanner-fault`,
  `planned-maintenance`, `staff-moved`, `ward-closed` — each script and each event named and
  described, logged by name when it happens (H37). The hospital gains absence reasons and lets its
  medical-ward nurses be moved between medical wards.
- **Engine:** a new change, `close_unit` (with `open_unit` and an optional length): a unit closed to
  new patients — no case may take a place there, and its free places show as not staffed — while
  those there stay (decision 182).
- **Run manifests** for the whole hospital: two and four weeks with each of the seven behaviour
  packages, and four weeks with every disruption (`hospital-four-weeks-disrupted`, seed 44).
- `scripts/soak.py` samples the truth and memory every simulated day; `scripts/soak_report.py`
  sets a run's measures beside the register's comparison figures.
- **Two leaks fixed**, found by the soak: bookings nobody came to, and cancelled ones, never left
  memory; nor did answered messages. Both now retire (messages six hours after the reply).

**Acceptance** — `findings/H44-soak.md`

| Check | Result |
|---|---|
| The four-week run completes | **Pass** — 28 days, 901,294 entries, 214 s wall-clock with the scripted client and every disruption; peak 536 MB |
| It replays exactly | **Pass** — `wardsim run replay`: 887,045 world-log entries identical, 103 s |
| It holds memory flat (H27) | **Pass for the engine.** After the first week the truth moves between about 3,800 and 5,700 entities with the weekday lists; what still rises is the number of patients in a building that started empty (91, 110, 128 at days 14, 21, 27), at about 37 entities each. The process grows about 7 MB a day: the FHIR record held in memory by the soak |
| Every measure reported beside its source, without judgement | **Done** — 18 measures in `findings/H44-soak.md` |
| Anything outside tolerance listed, not tuned | **Done** — the same file lists seven, with their causes |

`STRESS.md` is updated (2.2, 2.3, 2.5, 5.4).

**Assumptions** — 151, 152.

## H45 — The view index

**Status: done** · 10 December 2026

**Built**

- `wardsim_kernel.view`: `build(bundle)` writes `view/` from the log alone — `index.json`, hourly
  `chunks/`, keyframes every six simulated hours in `keys/`, the record's bodies stored once in
  `record/`, `series.json`, `catalogue.json`, and sharded lookups for subjects, people, devices and
  units. `View.state_at(seq)` is the reference reducer; `View.truth_at(seq)` the truth alone;
  `View.history(lookup, id)` one thing's whole history from its shard and the chunks it names.
- The engine builds the index when a run closes — after the clock's last entry, so the index holds
  the whole log — and `wardsim run index <bundle>` rebuilds it. A log older than format 2 is
  refused, naming its format.
- The format: `ARCHITECTURE.md` §11, `VIEWER_DESIGN.md` §7.2 (as built), and JSON Schema from
  `wardsim_contracts.view_index` (`ViewIndex`, `ViewKey`, `ViewSeries`, `ViewCatalogue`) under
  `make schema`.
- A committed fixture bundle with its index (`engine/wardsim_kernel/tests/fixtures/view-bundle/`,
  six hours, three keyframes) for the Python and TypeScript reducers.

**Acceptance**

| Check | Result |
|---|---|
| Rebuilding the index gives byte-identical files | **Pass** — tested on a run, and on the committed fixture |
| For a hundred random moments, the reducer's state equals a replay from the start | **Pass** — truth and record, two simulated days; and at every entry of the fixture |
| Four weeks' index is no more than about twice two weeks' | **Pass** — 1,103 MB against 514 MB (2.15×; one week 235 MB). Keyframes grow with the patients in a building that started empty |
| A whole history for one patient, one person and one device from only the files its lookup names | **Pass** — tested for a patient and a person; devices use the same lookup |
| Deleting `view/` loses nothing | **Pass** |

Measured on the four-week soak: largest single file 3.7 MB; the index takes 13 s to build; the
state at an arbitrary moment, record included, 0.18 s median (0.37 s at most of twenty); the truth
alone 0.03 s. The index is larger than the log (1.1 GB against 0.83 GB) because every chunk entry
is kept whole, before and after, so the viewer can step backwards; it compresses as the log does.

**Assumptions** — 153.

## H46 — Playback over the API

**Status: done** · 10 December 2026

**Built**

- `services/api/wardsim_api/routers/playback.py`: `GET /api/observer/playback` lists the runs whose
  bundles have a view index; `GET /api/observer/runs/{run}/view/{path}` serves any one of its files
  as it is on disk. Read from `WARDSIM_RUNS_DIR`, never through the engine. Only the index's own
  file names are served — nothing else in a bundle, and no path that leaves it. A finished run's
  files go out as immutable with an `ETag`; `index.json`, and every file of a run still being
  written, are revalidated each time.
- Compose mounts the working volume into the API read-only; Helm does the same, with
  `working.persistence.accessMode` for storage that lets the two pods part.
- OpenAPI regenerated; the control and observer reference lists both endpoints.

**Acceptance**

| Check | Result |
|---|---|
| With only the API and a bundle directory, a client lists runs and fetches any index file | **Pass** — every file of the committed fixture, byte for byte, with NATS unreachable |
| An agent identity is refused on each | **Pass** — 403 on every endpoint and file; 401 with no identity |

## H47 — A stream for observers

**Status: done** · 11 December 2026

**Built**

- `wardsim_engine.live.LiveView` follows the run's log as it is made. It keeps a **partial index**
  in the bundle — chunks, keys and record bodies written as each simulated hour closes, and an
  `index.json` marked `"live": true` — and publishes every entry, in chunk form with a record
  write's body beside it, on `wardsim.observerlog.entry`. When the run closes the finished index
  replaces the partial one (H45).
- `wardsim_kernel.view.LiveBuilder`: the H45 builder fed one entry at a time; its `now()` is a
  keyframe "as of now" with the open hour's record bodies inline (`LiveKey` in the contract).
- The observer face's `live` query; the API's `GET /api/observer/live` and
  `GET /api/observer/stream` (Server-Sent Events, one event per entry, its id the entry's seq).
  Both closed to agents. OpenAPI and the control and observer reference updated.

**Acceptance**

| Check | Result |
|---|---|
| A client that connects mid-run gets the state now and then every entry, and its state at the end equals the finished index's | **Pass** — joining a day into a two-day run: subscribe, take the state, apply the stream; truth and record at the end equal `View.state_at` of the finished index, and its last seq is the index's |
| An agent identity is refused | **Pass** — on the engine's `live` query, and 403 on `/api/observer/live` and `/api/observer/stream` |

A part 1 observer test failed once under parallel load: whether anyone is still in the building
when its agent-driven run ends depends on the agent's timing. It now checks that the record keeps
everyone the truth does, which does not.

**Assumptions** — 154.

## H48 — The player

**Status: done** · 11 December 2026

**Built**

- `ui/src/viewer/`: `data/` (a view source over the playback endpoints, each file fetched once;
  a memory source for tests), `model/` (the reducer — `stateAtSeq`, `stateAtTime`, record bodies
  — and the board model), `store/` (the address), `timeline/` (controls and the clock), `board/`.
  A route, `/viewer/:run`.
- **The address** holds the moment, the view, the lens, the selection and the open record (the
  run is in the path). A seek, a step or a selection is a new history entry, so Back and Forward
  work; time moving while it plays replaces the entry.
- **The timeline**: play and pause, a minute or an hour back and forward, four speeds, a scrub
  bar; space, ← →, Shift for an hour, Home and End. The simulated clock and the run and its seed
  in the header.
- **The board at its simplest**: a panel for each unit the layout names, its places by kind in
  the layout's order, and who holds each — names from the record's `Location`s. One function for
  every unit.
- **The neutrality test** for `ui/src/viewer/`: no code from the content's vocabularies or unit
  definitions appears as a string in the viewer's own source.
- **Engine and API, for the viewer:** the engine keeps the hospital's layout in the bundle
  (`layout.json`) and the index copies it; `index.json` carries the run's seed and start. The API
  no longer waits for NATS at start-up — five seconds, then it starts and keeps trying — so
  playback serves with no engine at all, as H46 meant.
- The TypeScript reducer agrees with the Python one at five entries of the committed fixture
  (`expected-states.json`, itself checked against the Python reducer).

**Acceptance**

| Check | Result |
|---|---|
| A link copied at one moment opens at it | **Pass** — a component test opens `?t=…` and finds that moment's clock and board; Back returns to the previous moment |
| The neutrality test passes | **Pass** |
| Browser check: a two-week run opens in under two seconds and scrubs without a visible stall | **Pass** — 0.38 s to the board, cold (99 files, 13 MB); a seek to a random moment 39 ms median, 87 ms at most of twenty. Recorded in `STRESS.md` |

## H49 — What a unit shows

**Status: done** · 11 December 2026

**Built**

- `model/units.ts`: **one unit model for every unit** (§4a) — waiting here (one entry a patient,
  with the steps they are ready for and how long), held elsewhere for a place here (a place here
  held for them, or on their way), places by kind with state, staffing and holder, staff by role
  (free, busy, absent, past the end of a shift, from another unit, messages waiting; rostered
  against present), equipment by kind (free, out of service, lent out or borrowed in), what
  patients here wait on, and requests asked of others and of this unit. The hospital line.
- `board/`: a unit at three sizes — **tile** (name, a bar of places in use, waiting, held
  elsewhere, staffed as rostered or not), **panel**, and **expanded**, the unit's own tracking
  board: places as rows (who, state, equipment), its two columns scrolling under a fixed heading.
  Tokens carry acuity as a numeral; staff dots and equipment squares; past forty a row becomes a
  bar with counts. A place not staffed is dashed; one held for someone on their way is dotted; a
  patient held elsewhere or in transit has a dashed or dotted token; absence and out-of-service
  are hatched; staying late is ringed. No colour means good or bad, and none carries meaning alone.
- A waiting token's age is a continuous shade, darker the longer, reaching its darkest at six
  hours. No threshold.
- The legend is grouped and lists only the marks on screen. The expanded unit is in the address
  (`unit=`).

**Acceptance**

| Check | Result |
|---|---|
| The whole hospital of H44 is drawn by one function with no branch on a unit's kind | **Pass** — every unit of the two-week run drawn by `unitModels` and `Unit`; the same code draws an invented hospital in the tests; the neutrality test passes (it now allows the engine's own status words, such as `active`, which content also happens to use) |
| Browser check: twenty units fit one screen as tiles | **Pass** — tiles are 88 px; twenty take 471 px of a 688 px stage at 1024×768 |
| Browser check: an expanded unit of sixty places scrolls its places under a fixed heading | **Pass, on the largest unit there is** — the 44-bed surgical ward's place table scrolls (999 px in 555) with its heading fixed; the page itself does not scroll |

## H50 — Selection, the detail panel and the trail

**Status: done** · 11 December 2026

**Built**

- `panels/`: the side column shows whatever is selected — a unit, a place, a patient, a member of
  staff, a device, a request, an event (or disruption), a record resource, an agent — each with
  its own panel (§4.4), and links on to every person, place, device and request involved.
- **Identity from the record:** a patient's name, birth date with age at the simulated moment,
  and record number from their `Patient` resource as it stood at the playhead; "not registered
  yet" before. A member of staff's name from their `Practitioner` (through `PractitionerRole`),
  with their designator; a device's from `Device.deviceName`.
- **The related-thing card**: a patient shown inside another thing's panel is a card of its own,
  with "Open the patient".
- **The trail** is in the address; following a link inside the panel adds a step, selecting on the
  board starts again; it keeps four and shows "…" when older steps have dropped off; each crumb
  returns to that thing.
- **Left behind:** a selection not in the hospital at the playhead says so and offers to move the
  playhead to the nearest moment it was — found through the index's lookups.
- `model/history.ts` reads one thing's history from its lookup shard and the chunks it lists; a
  plain SHA-256 names the shard wherever the viewer runs.
- Every cell, token, dot and square is a button: it takes focus and Enter.
- A unit's "asked of others" now counts what it is still waiting on: requests whose patient is
  still there.

**Acceptance**

| Check | Result |
|---|---|
| From any selection, everything involved is one click away and the trail leads back | **Pass** — a place → its patient → back by the trail, in a component test; each panel links its people, places, devices and requests |
| Nothing in the panel is ever a different kind of thing from what was clicked | **Pass** — each panel is chosen by the selection's kind and says so; a patient inside a place's panel is a card, not the panel |
| The whole board can be worked by keyboard | **Pass** — a cell selected by focus and Enter in a test |

## H51 — Lists

**Status: done** · 11 December 2026

**Built**

- `lists/ListView.tsx`: **one list** — a search over the text shown (every word), a filter,
  columns that sort (numbers as numbers, so durations and times sort correctly; text with its
  numbers in number order; empty values last), pages of 25 under a heading that stays put, and
  only the page shown built. Search, filter, sort and page survive a move of the playhead. While
  time plays the list holds still and says it has changed. Selecting a row selects that thing and
  never moves the playhead. Rows take focus and Enter.
- **Six lists** (`lists/Lists.tsx`), as views beside the board in the header and the address:
  **Patients** across the hospital (name from the record, unit, place, acuity, what they are doing,
  how long here, what they wait for, requests); **Staff** on shift or everyone, filterable by
  qualification; **Equipment** (name from the record; free, in use, out of service, on loan);
  **Requests**; **Agents** (writes and last activity in the last two hours); **Activity** (the log
  up to the playhead over the last two hours, filterable by kind).

**Acceptance**

| Check | Result |
|---|---|
| Every column sorts correctly, durations and times included, in a unit test | **Pass** — `lists/table.test.ts` |
| Browser check: with four hundred patients and a thousand devices each list answers a search in under a hundred milliseconds | **Pass** — search, sort and page in the browser: 0.2 ms median (0.6 ms at most) over 400 patients, 0.4 ms (0.7 ms) over 1,000 devices; the real Patients list (135) searched and redrawn in 8 ms |

## H52 — Record pages

**Status: done** · 11 December 2026

**Built**

- `records/Shell.tsx`: one record page — a one-line banner that says what kind of record it is;
  sections as counts that filter; a searchable, sortable, paged list (the H51 list); a visual
  beside it; and a Back that says where it goes ("Back to the Patients"). While one is open no view
  is marked in the header. The open record is in the address (`rec=`).
- **Patient** — the chart: sections from the layout (H40) plus "Referred to" and "Writes"; every
  resource about them as it stood at the playhead; each write with what it changed; and the record
  graph (`vis-network`): the patient a star, each resource a node coloured by FHIR type, each
  reference an arrow, what the section leaves drawn and the rest dimmed. Past 40 nodes only the
  star is labelled, a key names the types by colour, and the selection is ringed and named.
- **Staff** — schedule (every shift, with absences), work done (each task, its patient, how long),
  patients cared for, replies to agents, qualifications (codes, roles, units they may work in),
  and what the record holds; **their days**, a row a day shaded by status, a click moving the
  playhead.
- **Device** — history, uses, faults and maintenance (planned included), patients, where it has
  been, what the record holds; its days.
- **Unit** — places in use over the whole run with the playhead on it, the roster, requests sent
  and received, disruptions, equipment, its measures, and its `Location`.
- Each page reads its history through the index's lookups. For that the **index builder now marks
  a record write with the patient it is about** (from the resource's subject), copies the bundle's
  `measures.json`, and writes `disruptions.json`; playback serves both. `vis-network` and
  `vis-data` (Apache-2.0 or MIT) added to `docs/DEPENDENCIES.md`.
- Under the Record lens a staff or device page shows only "In the record"; a unit's, only its
  `Location`. The patient's chart is the record under every lens.

**Acceptance**

| Check | Result |
|---|---|
| Each page opens from its panel and returns to where it was opened from | **Pass** — tested from a patient's panel over the Patients list: Back returns to that list with the patient still selected |
| Under the Record lens each page shows only what the record holds | **Pass** — tested for a staff record |
| Browser check: a patient with three hundred resources is readable and its graph does not overlap its labels | **Pass** — no patient in the run has more than a few dozen resources, so 300 nodes were laid out in the browser with the graph's own settings: no two nodes or labels overlap (labelling every node gave 889 overlapping pairs, which is why only the star is labelled past 40). The list pages them by 25. A real chart (Hana Haddad, eight writes) drawn and readable |

**Assumptions** — 155.

## H53 — The lenses

**Status: done** · 11 December 2026

**Built**

- **The table first:** `VIEWER_DESIGN.md` §4.3 now says, for every view, panel, record page and
  the timeline, what it shows under Truth, Record and Where they differ. Then built to it.
- **The lens switch** in the header and the address; **a line across the stage** whenever the lens
  is not Truth, saying which is on.
- **Record:** `model/recordModel.ts` builds the board from record resources alone — each
  `Location` under its unit by kind, its `operationalStatus` (O, U, C) and state; who is in it from
  the in-progress `Encounter` that names it; waiting from encounters at the unit with no place;
  staff from `PractitionerRole`s (active or absent; busy is not in the record, so not shown);
  equipment from `Device`s by owning unit — in the same shapes, so the same components draw it.
  The lists under Record are open encounters, roles, devices, requests and writes. A panel shows
  the thing's record resource; staff, device and unit record pages show only what the record
  holds (H52).
- **Where they differ:** the truth, with every place whose `Location` says another status marked
  (an inset ring and a wavy underline, and "the record says U" in words), counted in the lens line,
  and in the legend.
- **The record-behind strip** under the timeline: the places whose `Location` says other than the
  truth, every five minutes across the run, with the playhead on it. The index builder counts it
  (`series.behind`), so it costs the viewer nothing.

**Acceptance**

| Check | Result |
|---|---|
| Under the Record lens nothing on screen comes from the truth — each view rendered from a state whose truth has been emptied is unchanged | **Pass** — the board and all six lists, drawn from the fixture's index and from the same index with every key's truth emptied and every truth entry removed from the chunks: identical. Writing the test found one leak, now closed: the board's units read the truth for acuity and devices |

The builder's record-behind count is tested on a log whose record lags on purpose. In the plain
runs it is zero throughout, as a faithful record should be.

## H54 — The timeline in full

**Status: done** · 11 December 2026

**Built**

- **Overview strips from the layout.** The engine resolves each strip when a run is created — for
  a queue, the (chain, step) pairs that wait for its place or role, as its own measures do — and
  keeps that in the bundle (`strips.json`). The index builder counts every strip every five
  minutes (occupancy, queue, count), and also log entries, agents' writes and people coming on or
  off shift (`series.json`).
- `timeline/Strips.tsx`: an overview of the whole run with the zoom window on it, disruption ticks
  and bookmarks; and for the window, each of the layout's strips, **disruptions** (each a mark you
  can select), **agents' writes**, **shift changes** and **record behind**, with night shaded
  (20:00 to 06:00 by the run's clock). Click a strip to move the playhead there.
- **Collapse to one strip**; **a zoom window** (the whole run, a week, a day, six hours) around the
  playhead.
- **Jump to the next** and the previous of whatever the layout and the log offer: each count strip
  (arrivals, say), disruptions, agents' actions.
- **Bookmarks**, kept for each run in the browser.
- **Skip quiet stretches** while playing: steps where no strip changed, no agent wrote and nothing
  was disrupted are passed over.
- **The three axes** (decision 10): the simulated clock in the header; the sequence number and the
  wall clock of the entry at the playhead beside the controls.

**Acceptance**

| Check | Result |
|---|---|
| A four-week run can be read at a glance and entered at an hour | **Pass** — the four-week disrupted soak opens with the whole run drawn: each day's rhythm in every strip, nights shaded, the disruptions marked; a click on the overview or a strip moves the playhead there, and the window narrows to a day or six hours |
| Every disruption of H44's scripts is visible and selectable | **Pass** — all eight events of the six scripts are on the disruptions strip; selecting "Ward closed" opens it in the panel and "Move the playhead to it" goes to 08:00 on 6 March. A component test does the same |

**Assumptions** — 156.

## H55 — Measures, schedules, transit and conversations

**Status: done — milestone: the viewer shows everything the design asks, on a finished run** ·
11 December 2026

**Built**

- **The measures panel** (`lists/Measures.tsx`, a "Measures" view): each unit's measures for the
  whole run as the run recorded them — counts, times, durations — with the run and its seed named.
  Compared with nothing.
- **Booked against what happened** (`model/schedule.ts`, `board/Schedule.tsx`): for a unit that
  takes bookings, shown with it expanded — each booking of the playhead's day, when it was booked
  for and to end, and when the step that used the booked kind of place began and ended, with the
  difference as a number. Read from the unit's history through its lookup.
- **Lanes:** "On their way here" — patients being taken to the unit now — and "Left in the last
  hour", on each unit; "held elsewhere for a place here" now counts only those not yet moving.
- **Conversations** (`panels/Conversations.tsx`): on a person and on a patient, each exchange as
  one — who asked, what, and the reply, with both times.
- A place held by work that is not about a patient (a room being turned over) says so — it was
  drawn as if a patient held it.

**Acceptance**

| Check | Result |
|---|---|
| The operating suite of H43 shows a day's list planned against actual | **Pass** — in the four-week run, the suite expanded on day 9 lists its twelve cases: booked at 07:30, 10:10 and 12:50, each begun 2 to 32 minutes after its slot and ending before its booked end, in which room; the last three still running |
| An exchange between an agent and a nurse reads as one | **Pass** — "scripted-client asked emergency-nurse night-1: 'Are you free?' — emergency-nurse night-1 replied: 'I am free.'" on the nurse's panel; a unit test of the pairing |

## H56 — Live, and the dashboard replaced

**Status: done** · 11 December 2026

**Built**

- `viewer/data/live.ts`: **live is replay at the head.** A `LiveViewSource` is a view source like
  any other: every hour the partial index on disk has closed is read from disk, the hour still open
  from the observer's stream (joined by subscribing first, then taking the state now and keeping
  only later entries), and once the run is finished the finished index alone. The viewer reduces
  over it as over a finished run.
- `/viewer/<run>?live=1`: the playhead follows the head; moving it detaches; "Return to live"
  reattaches. `live=1` survives every move of the playhead.
- **The operator's controls in the viewer** (`OperatorBar`): choose a manifest and a seed, create
  and start, pause, resume, stop, reset, the clock's speed; and the run state, with whether the
  clock is holding for work in flight. A finished run is reset before a new one is created.
- **The viewer's home** (`/viewer`) lists the runs to watch, finished or live, and replaces the
  dashboard: `/` opens it. **Removed**: the dashboard page, the staff directory, and their own
  components and tests (event timeline, controls, run picker, speed select). Kept: `ui/src/fhir/`
  and the EHR pages (the record as agents read it), linked from the viewer.
- Engine: the live index copies the layout as the run is created; the state now carries the seed,
  start and keyframes, so a run can be watched from its first minute. The UI's acceptance test is
  rewritten for the viewer.

**Acceptance**

| Check | Result |
|---|---|
| A run started from the viewer can be watched, paused, scrubbed back and resumed | **Pass, end to end** — the current engine and API on a throwaway NATS (port 14222; the compose stack left alone): a two-week run created and started from the viewer's home; watched at an hour a second; paused (the clock held at 15:27); scrubbed back an hour (14:28, 57 places held, "Return to live" offered); resumed (running on while the view stayed back); returned to live; finished at full speed |
| At the end the viewer's state equals a fresh open of the finished run | **Pass** — at 15 March 00:00 every place on the board (260) and the hospital line are identical between the live viewer and the run opened afresh |

**A finding, worked around:** in the first try the live viewer ended 28 patients out
(139 in the building against 111). At full speed the observer stream — engine to NATS to the API
to Server-Sent Events — drops entries under load. The live source was rebuilt not to depend on it
beyond the hour still open: closed hours are read from the partial index on disk, which is
complete, and a test drops every third streamed entry and still ends right. Making the stream
itself durable (JetStream, or replay from the bundle by sequence number) is in `CHANGES_NEEDED.md`.

**Assumptions** — 157.

## H57 — Outside: embedding and markers

**Status: done** · 11 December 2026

**Built**

- **Embed mode** (`?embed=1`): the header and the operator's controls are hidden; the run, its seed
  and the simulated time stay on a line across the top. `embed`, `live` and `markers` survive every
  move of the playhead.
- **The `postMessage` contract** (`viewer/embed/contract.ts`; §8.2): out, to the page around only,
  `ready` (span in both axes, what is supported), `play`, `pause`, `ratechange`, `seeking`,
  `seeked`, `timeupdate` five times a second while playing, `ended`, `durationchange`,
  `selectionchange` and `markerclick`, each with `{runId, simTime, seq, wallTime, rate, paused,
  live}` — sent only once the state is the playhead's, so the sequence number is right; in, from
  the page around only, `seek` (by time or seq), `play`, `pause`, `setRate`, `select` and
  `setMarkers`. Anything else is ignored.
- **The allow-list**: the viewer reads `/viewer-config.json`; a page from an origin not on it gets a
  refusal in the frame and no messages. The UI container serves that file and a
  `Content-Security-Policy: frame-ancestors` header from `WARDSIM_EMBED_ORIGINS` and
  `WARDSIM_EMBED_ORIGINS_JSON` (`ui/nginx.conf.template`); compose passes them through; Helm takes
  `ui.embedOrigins` and `ui.traceLink`.
- **Markers** from a sidecar file (`?markers=<url>`), and by `setMarkers`, drawn on a "from outside"
  strip; a click sends `markerclick` and opens the marker's link — to a trace, say — if it has one
  (http or https only).
- `docs/guides/EMBEDDING.md` documents the contract and the marker format;
  `embed-example.html` and `embed-markers.json` are a working example.

**Acceptance**

| Check | Result |
|---|---|
| The example page embeds the viewer, follows its playhead and moves it | **Pass** — served from `http://localhost:8766` (on the list for the check): `ready` at 3600 s; "an hour ▶" sent `seek` and the viewer answered `seeking`, `seeked` at 7200 s (seq 2227); play and pause brought `play`, `timeupdate` five times a second, `pause` |
| It pins markers that survive a reload from the sidecar file | **Pass** — three markers from `embed-markers.json` and one pinned by `setMarkers` on the "from outside" strip; after a reload the file's three are there again |
| A page from an origin not on the list is refused | **Pass** — the same page from `http://localhost:8767`: the frame says the page may not embed the viewer, and the page hears nothing |

The check found and fixed two faults: moving the playhead dropped `embed` and `markers` from the
address (as it had `live` in H56), and `seeked` carried the previous moment's sequence number.

## H58 — Clips, and two runs side by side

**Status: done** · 11 December 2026

**Built**

- **A clip** (`viewer/clip.ts`): a run, a start, an end, a speed, a lens, a view and a selection.
  Made in the viewer ("from here", "to here"), it is **a link** — opening it starts at the start,
  plays at the speed and stops at the end — and **a file** (`wardsim-clip`, version 1), which the
  viewer's home opens.
- **Two runs side by side** (`/compare/<a>/<b>`; the home's "Compare the two chosen"): both boards,
  each run named with its seed, one playhead; **patient for patient** — every patient in either run
  and where each run has them, those placed differently first; and **the first moment the two worlds
  diverge**, found by reading both an hour at a time, with a button to move the playhead there.
  The clock's own handles for scheduled events are left out of the comparison: an agent's timers
  shift their numbering without changing the world.
- **The property the comparison rests on, stated and tested**
  (`services/sim-engine/tests/test_same_patients_whatever_an_agent_does.py`): one seed and the same
  content give every arriving patient the same id, arrival time, journey and drawn course, whatever
  an agent does — because arrivals and courses are named random draws that do not depend on the
  state of the hospital. The test runs a day of the fixture hospital with and without an agent that
  asks for work every few hours (so the hospital really differs) and compares every patient. It
  passes: no fallback to arrival order is needed.
- Playback now advances on a timer by the time that has passed, not on animation frames, which a
  hidden or background page — an embedded viewer's — does not get.

**Acceptance**

| Check | Result |
|---|---|
| A clip link replays the same stretch for someone else | **Pass** — a link for 01:00–04:00 at an hour a second, with a place selected, opened afresh: it starts at 01:00, plays, stops at 04:00, the place still selected. Unit tests for the link and the file |
| The property test passes, or the fallback is in use and recorded | **Pass** — the property holds |
| Two runs that differ only in an agent show the first moment they diverge | **Pass** — two runs of seed 11, one with the agent: "They first differ at 01:00 — a patient moving against a request beginning", the agent's first request; "Move the playhead there" goes to it |

**Assumptions** — 158.

## H59 — Scale and access

**Status: done; every budget met** · 11 December 2026

**Measured** in a real browser on the four-week whole hospital (the H44 soak, seed 44), the pane
in view; recorded in `STRESS.md`.

| Budget | Result |
|---|---|
| First open | 0.48 s to a drawn board, cold: 97 files, 16 MB |
| Scrub | A seek to a random moment: 81 ms median, 129 ms at most, of fifteen |
| Each list | Opens in 11–42 ms; a search answers in 2–19 ms for Patients, Staff, Equipment, Requests and Agents, and 95 ms over Activity's 732 entries — inside 100 ms, but the closest to it |

**Built**

- **Small screens**: lists, record pages and an expanded unit take the stage's own height rather than
  the window's; on short screens the timeline's strips shrink. At 1100 × 760 nothing overlaps and the
  page never scrolls as a whole, on the board, a list, a panel, a record page and an expanded unit;
  each list's and record page's page controls stay in view.
- **Keyboard and focus**: every mark, row and control is a button, a link or a focusable row; a
  visible focus ring on all of them; the timeline's keys. **Reduced motion** is honoured: the viewer
  has no animation, and the rule says so for anything added later. Colour carries no meaning alone:
  every mark has a shape, a pattern or words (H49).
- **Wording**, against §12b's table: "one run of this scenario"; "Requests sent" and "Requests
  received"; "What patients are waiting for"; "Waiting elsewhere for a place here", naming the unit
  each patient is in; roles capitalised; a single device shows its state, not a count; the legend
  grouped and only what is on screen (H49).
- The UI row of `CHANGES_NEEDED.md` §7 (blank rows in the patient list) is closed.

**Acceptance**

| Check | Result |
|---|---|
| The budgets are met or the misses are listed with their cause | **Met** — none missed. Activity's search is the nearest to its budget (95 ms of 100) |

## H60 — Documents, release 0.7.0, and the hand-over

**Status: done; part 2 is built and waiting for review** · 11 December 2026

- `ARCHITECTURE.md` describes the viewer as built (§10.5), playback and live on the observer face
  (§10.4), and the view index's full shape (§11). `VIEWER_DESIGN.md` is marked built, with every way
  it differs. `CHANGES_NEEDED.md` marks every item done, or not done with the reason.
- **`make ig` tried once — and it ran:** SUSHI 3.21.1 compiled the guide's Shorthand, 10 profiles, 10
  extensions and 9 code systems, with 0 errors and one warning (`FSHOnly` leaves the IG-only
  settings unused). The FHIR guide and the agent guide describe the record as it now is
  (Appointments and Procedures, H43).
- `README.md` describes the whole hospital and the viewer; `docs/DEPENDENCIES.md` lists
  `vis-network` and `vis-data`; `CHANGELOG.md` gathers part 2 under 0.7.0, agent-visible entries
  first.
- **Version 0.7.0** in every Python package, the UI, the API and the Helm chart.
- Compose and Helm bring up the viewer: the API mounts the runs read-only, and the UI's embed
  settings come from the environment.
- `REVIEW_PART2.md` written. **Nothing pushed, merged or tagged.**

**Acceptance**

| Check | Result |
|---|---|
| `make ci` is green | **Pass** |
| One command brings the stack up and one starts a run that can be watched | **Not run here.** A compose stack of yours was running; `make compose-up` would replace it and pull images. H56's end-to-end check ran the same engine, API and viewer on a throwaway NATS: a run started from the viewer was watched to its end and matched a fresh open |

## Fixes after the review (R1)

**Status: done** · 11 December 2026

Two reviews of part 2 (`CHANGES_NEEDED.md` §9, and `CODE_REVIEW_2026-12-11.md`, folded into §10)
listed 70 items. Sam answered the questions of §10.3 (all as recommended, except Q12: agents keep
direct NATS access, with a login of their own). Every item is marked in §9 and §10.2 with its status
and commit; decisions 198–210 and assumptions 159–164 record the choices taken. Each fix has a test
that failed before it (for the items marked "likely", reproduced first: E8, E9, E10, A6 and A11 all
reproduced; U16 was confirmed by a failing test).

| Group | Commit | What |
|---|---|---|
| Engine | `062164f` | E1–E16, and A2, A4, A6, A18 |
| View index, playback, live | `ef5039d` | A1, A3, A5, A7, A8, A9 (format 2), U4, U20's format check |
| Gateway, broker, deployment | `fffc9f2` | A10–A22: confirm or undo, one write at a time per resource, deletes, the paused clock, NATS logins, Helm storage |
| Content and the register | `cc0f045` | C1–C9, the device library and DeviceDefinition, the new devices, rows from real sources |
| Viewer | `689013c` | U1–U22 |
| Documents | the `R1:` documents commit | this section, STRESS.md, REVIEW_PART2.md, CHANGES_NEEDED §9–10 marked |

**The emergency-department baseline (`findings/H27-baseline.json`, rebased).** The engine fixes moved
none of it: all 200 measures of both baseline runs are identical before and after the engine
group, compared by running the code before R1 in a separate worktree. Against the committed baseline,
one measure had already drifted before R1 — the time from the decision to admit to leaving the
department, for admitted patients: median 78 → 89 minutes (plain) and 101 → 112 (human limits). The
baseline was last rebased in H42; H43 and H44 (booked operations and direct admissions competing for
ward beds) moved it and did not rebase it. R1's content changes then moved it a little further
(human limits 112 → 117: shorter stays from C4 against more planned work held for theatres; plain
unchanged at 89). The baseline was rebased with both explained here.

**What R1 changed that an agent or an operator sees:**
- A new run starts with an empty record server; an agent's write the hospital did not take is
  undone and answered 503; a delete is an event (`org.wardsim.record.deleted`); a write while paused
  is taken at that moment.
- NATS requires a login (`deploy/helm/wardsim/files/nats.conf`); the agent login reads the event
  stream only.
- Device kinds have SNOMED CT codes and a `DeviceDefinition` each; the intensive care unit has
  ventilators, the wards monitors and pumps, imaging two portable units.
- The view index is format 2: bundles indexed before it are rebuilt with `wardsim run index`.
- `/api/observer/live` returns a position; `/api/observer/stream` resumes from `?after=` or
  `Last-Event-ID`.
- A run can fail out loud (`FAILED`) when its record server refuses a write.

**Self-checks**

| Check | Result |
|---|---|
| Each fix has a test that failed first | **Pass** (the test names carry the item: `test_e1_…`, `test_a17_…`, `U12, U17: …`) |
| The H27 baseline holds after the engine fixes, or the change is explained | **Pass** — identical before and after; the earlier drift explained above and rebased |
| C8 and U20 tests can fail for what they name | **Pass** — the disruptions' effects, the register's ranges, the Difference lens's marks, every key hour and seeking back and forward |
| C3–C5 rows from real sources, no tuning, no invented citations | **Pass** — the CMII report (imaging downtime), AORN and the Illinois code (theatre staffing), Hoffman (late starts) re-read; design choices marked as such; `lab_turnaround_by_test`'s Baymon 2026 citation exists and says what the row says |
| The viewer fixes U1, U2, U6, U7, U8 and U15 run once in a real browser | **Pass** — `STRESS.md`; one defect of my own found (an empty list while following live) and fixed |
| NATS logins against a real broker | **Pass** — `test_nats_permissions_integration.py` (marked `nats`) against a podman broker with the shipped configuration |
| `make ci` green | **Pass** |

**Not run:** the Helm chart was rendered and linted (`test_deploy_chart.py`), not deployed to a
cluster; the NATS control integration test could not bind its health port while the compose stack
was running, and was left; the compose stack was not rebuilt.

**Test time.** The full Python suite takes about five minutes; it ran once a group, and a few more
times when a run showed failures; the whole-hospital content tests take 1–3 minutes each.

## Fixes after the review of R1, and Sam's look at the viewer (R2)

**Status: done** · 11 December 2026

A review of R1 (`CODE_REVIEW_R1.md`, items R1-1 to R1-19) and Sam's notes from using the viewer
(V1–V5) are `CHANGES_NEEDED.md` §12, with his answers to Q15–Q17. Every item has a test that failed
before its fix; decisions 211–219.

| Group | Commit | What |
|---|---|---|
| Engine and services | `fe117d9` | R1-5, 7, 9, 10, 15–19: an empty record server shown, not assumed; record events with the server's version; one index build a bundle; "Preparing…" until a replay is ready; the absent never moved; disruptions checked against kinds and counts; run settings kept; a failed run grants nothing and a failed warm-up says so |
| Gateway | `0c94c09` | R1-1 to R1-4 and Q15: read under the lock before writing; a write that changed nothing is never undone; the engine applies each request once and is asked when its answer is lost (202 when nobody can say); one gateway for the API's life; no writes without the engine |
| Broker | `7d79bc4` | Q16: no logins (R1's A16 removed; a future enhancement, §12.4) |
| Stream and viewer reading | `3b849f9` | R1-8, R1-11 to R1-14: runs from a snapshot open at their start; `Last-Event-ID` wins and the catch-up is batched; other runs' entries dropped and a gap said; errors clear, with Try again; no leaked stream |
| The viewer's look | the R2 viewer commit | V1–V5: the mock-up's palette with a second signal for every colour; the selected thing ringed and bold everywhere, the pressed button filled; a detail panel with a heading band, ruled facts and section headings; actions above lists; a trail on record pages that grows and a way back to the patient |
| Documents | the R2 documents commit | this section, STRESS, REVIEW_PART2, CHANGES_NEEDED §12 marked |

**Self-checks**

| Check | Result |
|---|---|
| Each fix has a test that failed first | **Pass** (`test_r1_…`, `test_q15_…`, `R1-…` and `V…` in the UI tests) |
| `make ci` green | **Pass** — 800 Python tests, 128 UI tests |
| The viewer in a real browser | **Pass** — `STRESS.md`, "R2"; one defect older than R1 found (V6) and logged, not fixed |
| The emergency-department baseline | Not affected: no change reaches the world's behaviour except R1-15 (a planned move with a sick call for the same shift), which no shipped manifest combines |

**Not run:** the gateway against a real HAPI server and broker (the fake server and the in-process
engine were used); the Helm chart rendered and linted, not deployed.

## The viewer's look and feel (UI)

**Status: done** · 11 December 2026

One round on how the viewer looks, as `PROMPT_UI_LOOK.md` asks: what it shows and does is as it
was. What changed, the browser checks and what was left are in `UI_LOOK.md`, with pictures before
and after in `ui-look/`. Decisions 220–225; assumptions 165–168; `CHANGES_NEEDED.md` §13.

| Group | Commit | What |
|---|---|---|
| The look | the `UI:` viewer commit | Atkinson Hyperlegible at 15px, served with the page; one stylesheet in order; patients as discs and places as squares; a header with a large clock and labelled controls; drawn transport icons and grouped timeline tools; lists, the detail panel, record pages, the run list and the compare page on the same scale; the board and run list fit an 800px page |
| Documents | the `UI:` documents commit | this section, `UI_LOOK.md`, the pictures, decisions, assumptions, the backlog |

**Self-checks**

| Check | Result |
|---|---|
| `make ci` green | **Pass** — Python: 800 passed, 14 warnings in 339.84s (0:05:39); 128 UI tests; lint, mypy and licence headers clean |
| The UI tests pass with no test changed | **Pass** — 128 tests; accessible names, roles and `aria-*` states are as they were |
| The viewer in a real browser at 800, 1280 and 1600 pixels | **Pass** — `UI_LOOK.md`, "Checked in the browser" |
| Nothing fetched from outside | **Pass** — the browser loaded the font from the page's own server; a production build names no font host |
| The viewer names nothing a hospital is made of | **Pass** — `neutrality.test.ts` |
| `make ci` green | **Pass** — 888 of 889 Python tests (5 min 29 s), lint, mypy and licences clean; the one failure, the OpenAPI document still saying 0.7.0, was fixed with `make openapi` and its file run again alone (`test_guide.py`, 8 passed); the UI suite, which `make` stopped before, run after: 133 passed |

**Not run:** the viewer inside another page's frame (`?embed=1` was looked at in its own tab
only), and a clip's link; both are otherwise covered by the UI tests. The page was not looked at
in a second browser engine.

## Fixes after the review of R2 (R3)

**Status: done** · 11 December 2026

A review of everything through `ce81ef0` reproduced four gateway defects that could wipe out an
agent's write or change how an experiment came out, and one viewer defect (`CHANGES_NEEDED.md`
§14). Sam asked for all five fixed. Decisions 226–230; assumptions 169–171. Each fix has a test
that failed on the old code, except where noted.

| Item | What changed | Tests |
|---|---|---|
| R2-1 | `gateway.py`: a conditional create is locked and resolved under its lock; conditions are locked before resources; a create answered 200 changed nothing; a read before a write that is not 200, 404 or 410 refuses the write with 503 | `test_r2_1_*` (3) in `test_gateway.py`; `test_conditional_create` corrected: it expected the repeated create to count as a change |
| R2-2 | `gateway.py`: an undo is once per resource and only over the version the write made, with `If-Match`; the test FHIR server answers an out-of-date `If-Match` with 409 | `test_r2_2_*` (3); the second and third passed before too and guard what an undo must still do |
| R2-3 | engine `started` answers with the run id; the gateway sends it on each write; the engine answers `stale` for another run's write; the gateway gives up without an undo, 409 | `test_r2_3_*` (2) in `test_gateway.py`; `test_r2_3_*` in `test_gateway_engine.py` |
| R2-4 | `host.py`: `SettleTimeout`; the engine's gateway face answers it `unavailable`, and a `started` that times out gives up its lease | `test_r2_4_*` in `test_gateway_engine.py`, with the real engine: the gateway asks, the engine says "applied", the write stands at 201 |
| R2-5 | `ComparePage.tsx`: Play starts at the runs' start | "R2-5" in `reviewFixes.test.tsx` |

The FHIR guide's `variations.md` gains the 409 row and what an undo touches.

**Self-checks**

| Check | Result |
|---|---|
| `make ci` green | **Pass** — Python: 810 passed, 14 warnings in 301.88s; 129 UI tests; lint, mypy and licence headers clean |

**Not run:** a live HAPI and NATS deployment. HAPI's answer to a conditional create that matched
(200) and to an out-of-date `If-Match` (409) is what the test server imitates; HAPI is known to
answer both this way, but that was not checked against a running HAPI in this round.

---

# Part 2.5 — the conditions real hospital failures grow from (M1–M13)

`DEVELOPMENT_PLAN_PART2_5.md`. Built on `full-hospital-expansion` after R3 (`93dbe0e`), straight
through, one local `M<N>:` commit a phase; nothing pushed, merged or tagged. Decisions from 231,
assumptions from 172.

## M1 — Start: the audit, and the scenario harness

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| The part 2 fixes are committed (`93dbe0e`, R3); Sam's decisions for part 2.5 recorded | `DECISIONS.md` §26 (231–235) |
| The audit of G1–G15, each with file and line, tried on invented hospitals | `findings/M1-audit.md`; `engine/wardsim_world/tests/test_audit_m1.py` |
| The plan's "Today" column corrected where it was wrong (G2, G5, G9, G14) | `DEVELOPMENT_PLAN_PART2_5.md` §4 |
| The harness: run an invented hospital over seeds, answer from the log alone | `engine/wardsim_world/wardsim_world/harness.py`; `test_harness.py` |
| The neutrality scan extended with the words of the stories, not a second scan | `SCENARIO_WORDS` in `engine/wardsim_content/tests/test_content.py` |
| Shipped runs held byte-identical by a test | `content/tests/test_runs_unchanged.py`, digests at `93dbe0e` |
| Fields added later to an entity are not written while at their default | `quiet()` in `wardsim_kernel/truth.py`; `test_truth.py` |
| `CHANGES_NEEDED.md`: the list found after R1 renumbered §12 (look round §13, review of R2 §14); references updated | `CHANGES_NEEDED.md`, `DECISIONS.md`, `PROGRESS.md`, `REVIEW_PART2.md`, `STRESS.md`, `UI_LOOK.md`, `PROMPT_UI_LOOK.md`, three test comments |

**Self-checks**

| Check | Result |
|---|---|
| The audit covers all fifteen, each with evidence | **Pass** — `findings/M1-audit.md`; four capabilities shown working in `test_audit_m1.py` |
| The harness finds a failure planted by hand in a hand-written log, and none in a clean one | **Pass** — `test_the_harness_finds_a_failure_planted_in_a_hand_written_log_and_none_in_a_clean_one` |
| The scan fails when a story's word is named in an engine module | **Pass** — `test_the_neutrality_test_fails_when_a_story_is_named_in_an_engine_module`; the engine, services and shared packages pass it |
| `make ci` green | **Pass** — 827 Python tests in 5 min 11 s, 129 UI tests; lint, mypy, licence headers clean |

**`CLAUDE.md`.** Pointing `CLAUDE.md` at part 2.5 was refused at first by the session's permission
check; it was made after M13, once Sam allowed it.

## M2 — Research re-verified, and the register rows

**Status: done** · 11 December 2026 (the source checks ran as a separate research task beside
M3 and M4; committed after M3)

| What | Where |
|---|---|
| Every figure in `K2` a §3 candidate depends on and not marked opened, looked for in full text | `research/findings/K/K3-verified.md` (98 sources) |
| The discrepancies `K2` lists, settled where a source opened | `K3-verified.md`, "Discrepancies" |
| 72 register rows (`m2_…`) for the conditions M12 will set, across every stage; 11 `Assumed` with a range and the reasoning | `parameter-register.csv` (rows 156–227); `register-roles.csv`; the draft is kept as `K3-register-rows.csv` |

**What opened and what did not.** 33 sources confirmed, 6 corrected or clarified, **59 could not
be opened**: BMJ, Elsevier (Annals of Emergency Medicine), Wiley, NEJM, JAMA, Springer and a
university repository answered 403 or a login wall to automated reading, including for papers
with free copies; PubMed Central began serving a browser check partway through, and it was not
bypassed. As the plan says, a figure that could not be opened is not used: no row cites one.

**Corrections that matter for M12.** Patients placed off service: 33% is right, but the longer
stay is 0.1–0.3 day across the 25th–75th percentiles, not "up to a day" (Kohn). No mortality
effect either way (Stylianou: lower adjusted odds, put down to healthier patients being chosen).
NCEPOD's 56% "not acted on" is of the 237 cases advisors answered. The prompting study's odds ratio
0.36 is unit mortality (hospital 0.34). The pages-to-off-duty 47% is urgent plus emergency pages.

**Sources wanted for Sam to fetch** (the full list is in `K3-verified.md`): Barwise 2016 (I1),
Hands 2013 (M2), Roy 2005 (B3), Venkatesh 2015, Lane-Fall 2020, Horwitz 2009 (B5), Coppa 2021
(K4), Janke JAMA 2026 and Coil 2016 (A4), Blagev 2014 (K6), the insulin–meal timing paper (L2),
the Chest 2013 clot-risk programme (M4), Greenberg, Egorova, Rennie (L4, L5), Sorita, Saint,
Tejedor (D7, N1), Kripalani 2007 (H6), O'Malley 2011 (K2), Morrison 2012 (L6), Moore 2007 (K7),
Westbrook 2010 and Tai-Seale 2019 (I3), Jones 2022 and Singer 2011 (J1), CHECKLIST-ICU 2016.

**Self-checks**

| Check | Result |
|---|---|
| No row added in this phase cites a source that was not opened | **Pass** — each row's source is one opened in M2 or marked [O] in `K2`; the rest are `Assumed` |
| The `K3` table accounts for every figure the candidates use | **Pass** — every figure of `K2`'s two re-verification tables has a row or a settled discrepancy |
| The register keeps one role a row | **Pass** — `test_the_register_has_one_role_for_every_row` (227 rows) |

The figures were checked by a research task working from the plan's brief; this session read
the result, the counts and the rows' sources before merging, and did not reopen each source.

## M3 — Responsibility apart from location; placement outside the patient's service

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| Teams: units with staff and no places, responsible for patients wherever they lie; a patient becomes a team's at the decision to admit; the team's people travel to them and do the steps marked theirs | `schema.py` `Team`, `Step.who_from`; `wardsim_world/teams.py`; `world.py` (`_person_for`, `_dispatch`, `_advance`, `request_service`) |
| Taking up: a chain of the team's unit; before it ends the team, the unit the patient is in, or nobody acts (`acting_before`) | `Team.take_up`, `Team.acting_before`; log `team_assigned`, `taken_up`, `waiting_for why=no_acting_owner` |
| Placement outside the patient's service, a plug-in family with a contract test: `default` (never), `after_wait`, `preference` | `interfaces.py` `Placement`; `defaults.py`; `contracts.py`; log `placed_outside_service` with the cause |
| A unit's own rule the team cannot meet: `requires` on a `team_or_unit` role | log `waiting_for why=qualification_outside_team` |
| Cover at a change of shift passes a member's list; whether the cover knows the patients is content's (M5 reads it) | `Team.cover_knows_patients`; log `team_cover` |
| Content checks: a team is a unit; roles from a team exist in some team; take-up chain and template exist | `loader.py` `check_package` |

The team is written to the record by a template content names (`Team.documents_as`, written when
the team takes the patient up); the hospital's template, with its codes verified, comes in M12.

**Self-checks** (`engine/wardsim_world/tests/test_teams.py`; an invented hospital of a front door,
two wards of one service each taking one level, two teams)

| Check | Result |
|---|---|
| Placement "never": no patient lies outside their service; shipped runs identical | **Pass** — no `placed_outside_service` over two seeds; `test_runs_unchanged.py` green |
| "After a wait" with one ward kept full: patients placed outside, their team travels to them, and their team's steps start later than for patients on their home ward, over five seeds | **Pass** — placed in every seed; `team_travel` to the other ward in every seed; mean minutes from admission to the team's review about 10.6 outside against 6.6 at home |
| A host-unit rule the team cannot meet: the step waits for a host clinician and the log names what it waits for; without the rule it does not | **Pass** — `qualification_outside_team` names the role and `q1`; only host staff sign |
| "Nobody acts until taken up": steps wait, the log says no acting owner | **Pass** — `no_acting_owner` in every seed; no review before `taken_up`; none with the team acting |
| The placement rules keep their contract | **Pass** — `test_plugins.py` (every implementation) |
| `make ci` green | **Pass** — 835 Python tests in 5 min 12 s, 129 UI tests |

## M4 — Whose work comes first

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| What an ordering can see: whose patient to the chooser (`relation`), where the work came from (`source`), whether anyone waits on it (`waited_on`), and how long it has waited | `interfaces.py` `ReadyStep`; `world.py` `_ready_view`, `_relation`, `_source`, `_waited_on` |
| New orderings beside the old: `own_first`, `source_order` (parameter `source-order`, keyed by `unit`), `waited_on_first` — any unit, step or service unit may name them | `defaults.py` `FirstComeByRole` |
| Put off or declined, a plug-in family with a contract: `default` (takes everything), `by_rate` (`decline-share`, `put-off-share`, `put-off-for`, keyed by `relation`) | `interfaces.py` `Deferral`; `defaults.py` `DeferByRate`; `contracts.py`; log `declined`, `put_off` with who, why and who asked |
| Someone who declined or put off a step is never drawn in to do it by another's choosing | `world.py` `_refused_by` |

**Self-checks** (`engine/wardsim_world/tests/test_teams.py`, the M3 hospital and a small one with a
service unit)

| Check | Result |
|---|---|
| With "own patients first" and the host-unit rule, the outside patient's sign-off comes after the host's own patients, later by an amount the harness reports; with first come it does not | **Pass** — over five seeds the extra wait of outside patients against home ones is larger under `own_first` by more than a quarter of an hour (the test prints both) |
| A declined request is logged with who and why, and reaches someone else or waits | **Pass** — `declined` names the host clinician and `declined: other`; declined steps later done were done by the other clinician |
| A service unit set to prefer one source shows the other's waits grow under load and not when idle | **Pass** — at 130 a day the second source waits over twice as long as the first and over half an hour; at 10 a day both under ten minutes |
| Shipped runs unchanged | **Pass** — `test_runs_unchanged.py` |
| `make ci` green (M2 and M4 together, one run) | **Pass** — 840 Python tests in 5 min 13 s, 129 UI tests |

## M5 — So, recorded, known; work sent on and passed on

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| Facts with three moments: true at a point (`UnitDefinition.facts`), recorded by a step (`Step.records`) or by the knowing behaviour, known by each person separately (present, told, read) | `schema.py` `Fact`; `wardsim_world/knowing.py`; log `fact_true`, `fact_recorded`, `fact_unrecorded`, `came_to_know` (who, how) |
| A step waits until someone of a role knows (`Step.needs_known`); whoever does it must know; those who would do it read the record when it next comes up, after the behaviour's delay | `knowing.py` `ready`, `may_do`; `world.py` `_knows_for`; log `waiting_for why=not_known` |
| A plug-in family `knowing`, with a contract: `default` (recorded and read at once, everything passes, the sender knows who is responsible, all act) and `imperfect` (`fact-record-share`, `fact-record-delay`, `fact-read-delay`, `handover-pass-share` by `how`, `rota-stale-share`, `shared-act-share`, `misaddressed-forward`, `misaddressed-lost`) | `interfaces.py` `Knowing`; `defaults.py` `KnownImperfectly` |
| Passing work on: at a shift's handover, when a team's patients pass to cover (nothing passes when the cover does not know them), and when a step is taken over part-way | `knowing.py` `pass_on`, `interrupted_restart`; log `passed_on`, `lost_at_handover` |
| Telling: a step tells a fact to whoever the sender believes holds a role (`Step.tells`); the belief may be out of date; someone away gets it on return, or it is forwarded or lost; sent to several, each may leave it | `knowing.py` `tell`, `_deliver`; log `sent`, `not_there`, `not_acted` |

**Self-checks** (`engine/wardsim_world/tests/test_knowing.py`)

| Check | Result |
|---|---|
| A fact becomes true, is recorded later, and the next step starts only when the role that must act knows; the harness reports the three gaps; recorded and read at once gives zero gaps and the same run as one without the feature | **Pass** — true→recorded at least the half-hour recording step; recorded→known at least the 20-minute reading, median 20; no step before its doer knew; at once: gaps zero and every step starts when it did without facts |
| Handover loss: some items unknown to the next person until rediscovered; the rate matches the setting over many seeds; a mid-task change of person shows the same | **Pass** — passed share within 0.08 of 0.6 over six seeds and more than a hundred items; lost facts found again later by reading; a step taken over part-way is done by the second person when the setting passes all, and waits when it passes none |
| Work sent to two is acted on less often than work sent to one, by the setting | **Pass** — one recipient: all acted on; two at 0.5: within 0.12 of half |
| An agent that reads the record sees exactly what is recorded and nothing of who knows what | **Pass** — the fact's template is written exactly when it is recorded and at no other time; nothing written names knowledge |
| `make ci` green | **Pass** — 847 Python tests in 5 min 19 s, 129 UI tests |

**Not tested beyond the contract:** an out-of-date belief about who is responsible and a message
to someone away (`rota-stale-share`, `misaddressed-…`) are covered by the plug-in's contract test
and used in M6 (results to the believed owner); their effect on a run is shown there.

## M6 — Loops that may never close; things needed to finish

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| Intentions: a step leaves one (`Step.intends`); content says it becomes a `task` (a request for a service, worked and so closed), a `message` (to whoever the sender believes holds a role, by M5's rules), or a `line` (in the record only, closed if someone doing a step for the patient reads it and acts). No due time; it may outlast the stay | `schema.py` `Intention`; `wardsim_world/intentions.py`; entity `Intention`; log `intended`, `closed` (who, how, how long open), `not_acted` |
| A result of an asked service is an intention to look at it (`AsksFor.result`), sent to the asker's believed owner; after the asker's case has ended it is only a line | `intentions.py` `request_done` |
| Closing, a plug-in family with a contract: `default` (whatever is come across is closed; what is sent arrives), `by_rate` (`intention-close-share` by `becomes`, `document-received-share`) | `interfaces.py` `Closing`; `defaults.py` `CloseByRate` |
| Things needed to finish: `Step.needs` — several services or documents together; a need marked `later` stops holding the step and becomes an intention | `intentions.py` `needs_met`, `step_started`; log `waiting_for why=needs` |
| Outside parties: a stand-in with `hours`, a "not yet" share and a number of places | `schema.py` `StandIn`; `world.py` `_outside_start`, `_until_open`; log `not_yet`, `waiting_for why=outside_party_full` |
| Documents as things: started, completed, sent and received or lost (`Step.document`), each written to the record by a template content names | entity `Document`; log `document` |

**Self-checks** (`engine/wardsim_world/tests/test_intentions.py`)

| Check | Result |
|---|---|
| An intention recorded as a line and owned by nobody stays open for the rest of the run unless a reader acts; the same intention made a task is done; the share closed follows the settings | **Pass** — with no reader none of the intentions closed; as tasks every answered one closed; with a reader closing three in ten, within 0.1 of 0.3 |
| A result returning after its asker has gone off duty is seen late or never, by the plug-in | **Pass** — `wait`: closed only on their return, over an hour later; `lost`: never closed |
| A finish needing four things got one after another is later than the same four got together | **Pass** — one hour together, four one after another |
| An outside party that answers only in working hours holds a step over a night | **Pass** — asked at 18:00 on Monday, answered at 09:00 on Tuesday |
| An agent can find every open intention from the record alone | **Pass** — every intention is written when made and when closed: what the record shows open is what is open |
| A need that can wait lets its step go | **Pass** |
| `make ci` green | **Pass** — 855 Python tests in 5 min 14 s, 129 UI tests |

## M7 — Things in step; slots with conditions

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| Timetables: a unit's named recurring times from `hours` parameters, independent of each other and of shifts | `schema.py` `Timetable`; `wardsim_world/timing.py` `moments` |
| Windows: a step must start within a window before or after a timetable moment or another step's finish; out of window it waits, is done anyway (`out_of_step`, and a consequence drawn at a rate content names), or is skipped | `schema.py` `Window`; `timing.py` `check`; log `out_of_step` with the cause, `waiting_for why=window`, the consequence by the name content gives it |
| Two together: a step for several people waits for all; with `together` it is done by the first role alone, put off, or dropped when they are not all free in time | `schema.py` `Together`; `timing.py`; log `done_apart`, `put_off`, `dropped` |
| Conditions on a booked slot (facts true, documents complete), checked when the slot comes; unmet, `slot_lost` names the condition and the slot is booked again a day later. The table-drawn cancellation of H43 stays for causes the model does not hold | `Books.conditions`; `world.py` `_slot_lost_now`, `_rebook`; `timing.py` `slot_unmet` |

What an agent can read beforehand: a slot's conditions are facts and documents, which reach the
record through their own templates (M5, M6); a window's other event is a timetable in content or a
step whose finish the record shows. The record holds no separate "at risk" mark (decision 261).

**Self-checks** (`engine/wardsim_world/tests/test_timing.py`)

| Check | Result |
|---|---|
| Two tasks set to be done together are done apart at the rate their roles' timetables miss each other, and the log says so; aligning the timetables removes it | **Pass** — the second role's hours three hours after the first's window: every pair out of step, with the consequence at the rate set (here 1); aligned: none |
| A step in the window of a timetable is `out_of_step` when that event moves and the step's own schedule does not | **Pass** — the round at 10:00: in step at 12:00; moved to 08:00: `out_of_step`, "outside the window of timetable rounds" |
| A slot whose preparation ran late is lost and rebooked; one on time is kept; the share lost follows the lateness, not a table | **Pass** — preparation of one hour: kept; of three hours: lost ("not ready: fact prepared") and booked again |
| A step for two waits for both, and is done by one when the other is not free in time | **Pass** — ready at ten minutes, done by the first role alone at forty |
| `make ci` green | **Pass** — 859 Python tests in 5 min 11 s, 129 UI tests |

## M8 — Dues that lapse; things in force until ended

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| Dues: recurring work a patient carries in a unit (`UnitDefinition.dues`), every so long or raised by the patient at a rate (help asked for); each time a small case worked like any step, its visibility its urgency | `schema.py` `Due`; `wardsim_world/upkeep.py`; log `due` |
| Dropping under load, a plug-in family with a contract: `default` (nothing dropped), `least_visible` (`due-lapse-load`: above it, a due not begun in time is dropped if none waiting for the role is less visible). A lapse raises nothing for staff; `due_lapsed` gives the load; help not given in time is done alone (`acted_alone`); either may draw a consequence content names | `interfaces.py` `Upkeep`, `DueView`; `defaults.py` `LeastVisibleFirst` |
| In force until ended: `Step.need_ends` marks held things no longer needed; they stay until a step releases them (a review, on a round); the gap is logged, and a patient waiting for one is linked to it | log `need_ended`, `held_past_need` (seconds), `waiting_for why=held_past_need` (`thing`, `held_for`) |
| Not where recorded: a device's move may not be written down (`location-recorded-share`); with `equipment-find-time` a step takes time to find its mobile devices, more (`equipment-find-time-wrong`) when the record is wrong | `Equipment.recorded_at`; log `device_sought` |
| Things that travel: `Step.gives` puts a patient's thing in a unit's keeping; at a move it follows at once, late (`thing-follow-delay`) or only when asked for; `Step.needs_things` waits for it | `Patient.things`; log `thing_left_behind`, `thing_asked_for`, `thing_arrived` |

**Self-checks** (`engine/wardsim_world/tests/test_upkeep.py`)

| Check | Result |
|---|---|
| With staffing lowered, dues lapse, least visible first; restored, they do not; the log gives each lapse and the load | **Pass** — one nurse: lapses in every seed, more of the less visible due, every one with a load above the setting, consequences at the rate set; eight nurses: none |
| A thing in force stays after the need ends until a review; a second patient who needs it waits meanwhile, and the log links the two | **Pass** — held until the 09:00 round; `held_past_need` gives the gap; the second patient's wait names the pump and the first patient |
| After a move, a step needing the patient's things waits by the plug-in's rule | **Pass** — "asked": waits for the 45-minute fetch; "now": no wait |
| Nothing lapses and nothing outstays its need when the behaviour is plain | **Pass** — the plain behaviour with one nurse: no lapse; a release at the step that ends the need: no `held_past_need` |
| `make ci` green | **Pass** — 864 Python tests in 5 min 27 s, 129 UI tests |

**Not shown in a run here:** a device's location going stale and the time to find it are covered by
the plug-in's contract; the hospital uses them from M12, where the harness reports them.

## M9 — A condition that changes; a signal that may not be answered

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| A course over time (`Journey.course`): an abstract level, in the truth only, that holds, or for a drawn share rises at a rate from an onset | `schema.py` `CourseOverTime`; `wardsim_world/course.py`; `Patient.course`; log `worsening`, `level_crossed` (both truth only) |
| Seen only when looked at: a due marked `observes` reveals the level then and writes it by its template | `Due.observes`, `Due.documents_as`; log `observed` |
| A called-for response (`UnitDefinition.calls`: the recorded level, the responder service, a worry level, the day's hours); whether the call is made, how soon, and whether a worry counts are a plug-in family with a contract: `default` (at once on the number, never on a worry), `by_rate` (`call-miss-share`, `call-delay`, `worry-counts-share`, by day and night) | `interfaces.py` `Calling`, `CallView`; `defaults.py` `CallByRate`; log `trigger`, `call_made`, `call_not_made` |
| The responder is a service like any other; a step marked `treats` holds or improves the course | `Step.treats`; log `treated` |
| No response in time: from the moment the level truly reached the unit's calling level, a consequence is drawn each hour at `consequence` × hours waited, logged as a plain fact under content's name | `Calls.consequence`, `consequence_is` |

**Self-checks** (`engine/wardsim_world/tests/test_course.py`; an invented ward where half the
patients worsen, observed two-hourly, with a responder)

| Check | Result |
|---|---|
| A patient who worsens is found at the next observation and not before; with observations lapsing the finding is later; the harness reports the gap from true onset to record | **Pass** — every trigger at an observation; four to under six hours from onset on average (crossing at four, looked at two-hourly); with one nurse and observations lapsing, a smaller share found at all, and later |
| With "call at once" every trigger is answered; with a delay or a miss rate the time from trigger to response grows, and consequences are more frequent | **Pass** — every trigger called and treated (but those still on their way at the end); a miss of one in two and a two-hour delay: response more than an hour later on average, more consequences |
| At night, with fewer staff and a lower call rate, the same patients fare worse than by day | **Pass** — the share harmed among patients whose worsening began at night is larger than among those by day |
| With no courses set, runs equal those before the phase | **Pass** — no level, observation or trigger; `test_runs_unchanged.py` |
| `make ci` green | **Pass** — 870 Python tests in 5 min 27 s, 129 UI tests |

**Found:** an overloaded unit whose dues never lapse keeps a growing queue, and dispatch slows with
it (a two-day run of the test ward with one nurse took over a minute). Logged in `CHANGES_NEEDED.md`
§15 for M12, which runs the whole hospital with these conditions.

## M10 — Hours and cover by day and night

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| A shift may run only on some days of the week (`Shift.days`, by the day it starts); a reduced day is a day with fewer people on its shifts. Units' opening, timetables and outside parties already take days (hours parameters) | `schema.py` `Shift`; `world.py` `_in_shift`, `_shift_boundaries`, `_shift_spans` (the roster ahead) |
| Cover: a team member doing a step for a patient whose regular is someone else is `cover`; a step marked `can_wait` may be put off to the regular by the deferral behaviour (`put-off-share` keyed `cover`); a cover who does not know the patients reads first (M5's `cover_knows_patients`) | `Step.can_wait`, `ReadyStep.can_wait`; `Patient.regular`; `world.py` `_relation`; `defaults.py` `DeferByRate` |

**Self-checks** (`engine/wardsim_world/tests/test_hours.py`)

| Check | Result |
|---|---|
| An order placed on a reduced day waits longer than the same order on a full day, by about the setting | **Pass** — with one person at the weekend against two in the week, weekend orders wait more than twice as long (and over ten minutes more) |
| A decision that can wait is put off to the regular team under cover, and not otherwise | **Pass** — the night cover put off all three and the regular did them the next morning; with no deferral behaviour, nothing was put off |
| `make ci` green | **Pass** — 872 Python tests in 5 min 31 s, 129 UI tests (the M1 audit's pin on shifts updated: M10 gives them days) |

## M11 — What a message costs

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| Every message a person gets counts — an agent's, a fact told (M5), an intention sent (M6) — and every direct contact: reading takes time owed against their next step; their load is the messages in a recent window; past a threshold their steps take longer | `wardsim_world/attention.py`; `Person.load_times`, `Person.owed`; `world.py` (`deliver_message`, a step's time) |
| A message may be read and not acted on, more so under load and when sent to several; a direct contact needs both free at once, takes both people's time and is acted on more often (`Tell.by`, `Intention.by`: `message` or `direct`) | `attention.py` `receive`, `contact`; log `message_read` (who, about what, load, seconds, acted), `direct_contact` |
| A plug-in family with a contract: `default` (free, always acted on: the world before) and `costly` (`message-read-time`, `direct-contact-time`, `load-window`, `load-threshold`, `load-slowing`, `act-share` by how, `load-act-drop`, `shared-act-factor`, `direct-retry`) | `interfaces.py` `Attention`; `defaults.py` `TellingCosts` |

What an agent's own messages change: they count toward the receiver's load and reading time; the
agent still gets its reply as before (the plan's "read and not acted on" is applied to what the
hospital's own people send each other; decision 274).

**Self-checks** (`engine/wardsim_world/tests/test_attention.py`)

| Check | Result |
|---|---|
| A person sent many messages in an hour does their steps more slowly than the same person sent none; the harness shows the relation over seeds | **Pass** — twenty-minute steps take exactly twenty with no messages, over 25 on average at ten an hour; each message logged with the load |
| The same request is acted on more often by direct contact than by message, and costs more time, by the settings | **Pass** — acted on about half the time by message (setting 0.5) and markedly more by contact (0.9); every contact took longer than any message |
| With load cost zero and everything acted on, runs equal those before the phase | **Pass** — the `costly` behaviour with no settings gives the same step times as the default; `test_runs_unchanged.py` |
| `make ci` green | **Pass** — 877 Python tests in 5 min 29 s, 129 UI tests |

**Not done:** "where the wrong-record behaviour is on, their entries go wrong more often" under load.
The documentation plug-in decides what goes wrong without knowing who writes it under what load;
joining the two is `CHANGES_NEEDED.md` §15.3.

## M12 — The hospital given these conditions

**Status: done** · 11 December 2026

| What | Where |
|---|---|
| New packages beside the shipped ones, each extending one and changing none: `community-200-conditions` (two inpatient teams, a responder, a ward with its own sign-off rule (Assumed), observations and help due on the wards, readiness as a fact, follow-ups and results as intentions, two tasks in step in critical care, a two-person check before an operation), `community-adults-conditions` (a course over time: 4.4% worsen), `conditions` (extends `shift-frictions`, binds all seven part 2.5 behaviours) | `content/hospitals/community-200-conditions`, `content/populations/community-adults-conditions`, `content/behaviours/conditions`; READMEs say what and why |
| A manifest for the whole hospital with these conditions | `content/runs/hospital-two-weeks-conditions.yaml` |
| Vocabulary additions (no version change: additions only): roles `inpatient-physician`, `intensivist`, `response-nurse`; service `rapid-response`; point `declared-ready` | `content/vocabulary/` |
| Code systems for the new record entries, in the guide | `docs/fhir-ig/input/fsh/content-community-200.fsh` (`condition-level`, `intention`); `wardsim content verify-codes`: the one standard code (`v3-ActCode#IMP`) verified on tx.fhir.org |
| Two weeks over five seeds, counted from the log | `findings/M12-scenarios.md`, `M12-scenarios.json`, `findings/scripts/m12_scenarios.py` |
| A content test: the packages fit, extend without changing, and every mechanism is at work in two days | `content/tests/test_conditions.py` |

**Self-checks**

| Check | Result |
|---|---|
| Every candidate in §3 occurs unscripted in the shipped hospital, or the report says why not | **Pass** — fifteen candidate groups arose; the rest are listed with the reason (`M12-scenarios.md`, "What did not arise") |
| The spread by stage is set beside §3's; no stage with candidates is empty | **Pass** — every stage has at least one; the ward stay leads |
| The old manifests run as before (byte-identical) | **Pass** — `test_runs_unchanged.py` |
| `findings/M12-scenarios.md`: each candidate, how often, the register figure, an example a reader can open | **Pass** |
| No tuning | **Pass** — two content faults were fixed (readiness that could never reach the nurse; no shift handover), both before counting and both said in the report |
| `make ci` green | **Pass** — 888 of 889 Python tests passed (5 min 29 s), UI 129, lint, mypy and licences clean; the one failure, the guide's variations page not yet listing the two new code systems, was fixed and its file run again alone (`services/api/tests/test_guide.py`, 8 passed) |

## M13 — The viewer, the documents, the hand-over

**Status: done** · 11 December 2026 (the browser check run after the M13 commit)

| What | Where |
|---|---|
| The patient panel: the responsible team and member beside where they lie, marked when they lie outside their service or nobody is acting yet; why each waiting step waits (from the log); facts and when recorded; open loops and how long open; things kept past need; dues dropped; under the Truth lens, who knows each fact and the true course beside the observations. The person panel: their message load under the Truth lens. None of it names a content term | `ui/src/viewer/panels/Conditions.tsx`, `conditionsModel.ts`, `Panels.tsx`; `Conditions.test.tsx`; the neutrality test passes |
| The agent guide: what an agent can now read (`CareTeam`, the observed level, readiness, open `Task`s) and what it cannot (who knows what, anyone's load, the true course); the FHIR guide's variations list the two new code systems | `docs/fhir-ig/input/pagecontent/agent-guide.md`, `variations.md`, `fsh/content-community-200.fsh` |
| `CHANGES_NEEDED.md` §11 closed against the phases; §16, what part 2.5 left for later | `CHANGES_NEEDED.md` |
| `ARCHITECTURE.md` (the seven plug-ins, the part 2.5 capabilities, quiet fields), `DOMAIN.md` §16, `CHANGELOG.md` 0.7.5 | |
| Part 3's plan: the new facts of harm and load as guard measures; the settings a calibration may move | `DEVELOPMENT_PLAN_PART3.md` §4.2 |
| `REVIEW_PART2_5.md`; version 0.7.5 in every package (the workspace, each Python package, the UI, the API, the contracts, the Helm chart) | |

**Self-checks**

| Check | Result |
|---|---|
| Two examples from M12 can be followed — Sam's story, and a ward patient who worsens at night, is found late and is answered late | **Pass, checked once in a browser** (`STRESS.md`, "Part 2.5"): the ward's own rule and the wait it causes, and the night patient's true course against what was observed, are read off the panel. The ward's own rule arose without placement outside the service in that seed. Two small viewer defects found and logged (§15.5, §15.6) |
| The viewer names nothing a hospital is made of | **Pass** — `neutrality.test.ts` |
| `make ci` green | **Pass** — 888 of 889 Python tests (5 min 29 s), lint, mypy and licences clean; the one failure, the OpenAPI document still saying 0.7.0, was fixed with `make openapi` and its file run again alone (`test_guide.py`, 8 passed); the UI suite, which `make` stopped before, run after: 133 passed |

**Left in the backlog, not folded in:** V6 (live view indexes have no lookups) and §13.3, §13.4,
§13.6 (viewer polish): part 2.5's own viewer work came first. §13.5 waits on Sam.

## Fixes after the review of part 2.5 (R4)

**Status: done** · 14 December 2026

A code review of the sixteen commits after `93dbe0e` found six defects (`CHANGES_NEEDED.md` §17;
decisions 282–287). Each has a test that failed before its fix, in
`engine/wardsim_world/tests/test_review_part2_5.py`; the last needed preparation to finish between
the lost slot and its replacement before it failed, which is the path the review described.
Fixing the fourth found a fifth fault on its path (a patient who became a team's before reaching
any unit was never taken up), fixed with it. `.claude/launch.json` was taken out of the commit
that had added it (`1c1c9fe`, now `dbd4bd0`); the local copy is unchanged and uncommitted.

M12's five two-week runs were taken again; `findings/M12-scenarios.md` and `.json` are updated.
Only cover losses moved materially (14,786 → 271); the rest are within a few counts of before.

| Check | Result |
|---|---|
| Each fix has a test that failed first | **Pass** — six tests, `test_review_*` |
| Shipped runs byte-identical | **Pass** — `test_runs_unchanged.py` |
| `make ci` green | **Pass** — 895 Python tests in 6 min 22 s, 135 UI tests; lint, mypy and licences clean |

**A second review, of `458b05c`** (`CHANGES_NEEDED.md` §17.7–17.10; decisions 288–290). Three
defects and a miscount, each reproduced first (`test_review_7`, `8`, `9`; the second needed both
patients still in care before it failed). M12's five runs taken again: results read and not acted
on now count only results (40%); readiness never recorded 31%; facts lost at a shift's handover
46%; cover losses 249; placement outside the service in one seed of five.
`make ci` green: 898 Python tests in 6 min 12 s, 135 UI tests; lint, mypy and licences clean.

**A third review, of `479357c`** (`CHANGES_NEEDED.md` §17.11–17.12; decisions 291–292). Two
defects in configurations no shipped or conditions content uses — a step needing two facts known
by two different people, and a booked clinician — each reproduced first (`test_review_10`, `11`)
and fixed.
M12 is unaffected: seed 1's two-week counts, taken again, are identical to those in
`M12-scenarios.json`. `make ci` green: 900 Python tests in 5 min 54 s, 135 UI tests.

**A fourth review, of `3b58762`** (`CHANGES_NEEDED.md` §17.13; decision 293). A booked clinician
could read a result and start a booked step from home. Reproduced once the step was tried by
another clinician of the same role (`test_review_12`); fixed in the booked path and the chart read.
`make ci` green: 901 Python tests in 5 min 40 s, 135 UI tests.

**A fifth review, of `2bcd892`** (`CHANGES_NEEDED.md` §17.14–17.16). Three findings on the
conditions manifest. Sam chose to log them and move on: §17.14 (a `CareTeam` never updated on cover
nor ended on release) and §17.16 (a median rounding) are open, and marked in `REVIEW_PART2_5.md`;
§17.15, the agent guide's query for open intentions, was corrected.

## R5 — the two open findings of the fifth review, fixed before the merge

**Status: done** · 14 December 2026

Sam asked for §17.14 and §17.16 fixed before part 2.5 is merged to `main`. Decision 294.

| Item | What changed | Tests |
|---|---|---|
| 17.14 | `Team` gains `documents_cover_as` and `documents_release_as` (`schema.py`, checked by the loader); `teams.py` writes them at cover and at release, only for a patient taken up. The conditions hospital's `inpatient-team` templates update the `CareTeam`'s `participant` and end it; take-up writes the whole resource. The agent guide says so, and how to find only a team still responsible (`&status=active`) | `test_review_14` (invented hospital: day and night members, a stay that ends); failed on the old `teams.py` with the day member still named after cover |
| 17.16 | `m12_scenarios.py` takes the median of the unrounded waits | M12's five two-week runs taken again: seed 4's median is 3.63 (was 3.64); **every other count is identical**, so writing the team to the record changes nothing the world does |

The shipped manifests are untouched (`test_runs_unchanged.py`).

**Self-checks**

| Check | Result |
|---|---|
| `make ci` green | **Pass** — 902 Python tests in 5 min 57 s, 135 UI tests; lint, mypy and licences clean |

## The viewer's look, second pass (UI)

**Status: done** · 14 December 2026

Sam's choice after seeing the first pass (decision 295): what is free is drawn empty, panels are
white, the acuity ramp is brighter. `UI_LOOK.md`, "A second pass"; pictures in `ui-look/second/`.

| Check | Result |
|---|---|
| `make ci` green | **Pass** — 902 Python tests, 135 UI tests; lint, mypy and licence headers clean |
| The board in a real browser at 1280 and 800 pixels | **Pass** — a finished run replayed (API and UI only; no engine was running, so nothing live was looked at) |

## CI on Linux: the byte-identical check made platform-steady

**Status: done** · 14 December 2026

The PR's first CI run (GitHub, Linux) failed only `test_runs_unchanged.py`, all eight cases: the
same number of log entries, a different digest. Reproduced in a Linux container. Of 61,919 entries
one sampled number differed, in its last bit (`4051.9565365494323` on macOS, `4051.956536549433` on
Linux): the two systems' maths libraries round it differently. No event, time or order differed.
The digest now hashes each number to ten significant figures. The new digests are the same on
macOS and on Linux, and the code of `93dbe0e` (before part 2.5) gives the same ones, so the shipped
runs are still unchanged since then. CI runs pytest in parallel as `make test` does
(`-n auto --dist loadfile`); the serial run took 49 minutes.

A seed gives the same run on one platform byte for byte; across platforms a number may differ in
its last bit, which could in principle tip a near-tie. None was seen.

---

# Part 3 — judges, a calibrator, and trials (H61–H73)

`DEVELOPMENT_PLAN_PART3.md`, built on the branch `part-3-judges-calibrator` (decision A5) in four
large local commits (decision A6): H61–H64, H65–H67, H68–H70, H71–H73. Each phase is recorded
here with its self-checks; `make ci` ran once before each commit.

## H61 — Start: decisions, the contracts, the walls, the skeletons, pinned bundles

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| Bundles pinned before any change: the H44 soak (seed 44, scripted client) and M12's five conditions runs, with what each reproduces | `findings/H61-pinned.md`, `findings/pinned/`; bundles under `working/pinned/` |
| Decisions a–x and A1–A6 as **[D]**, the plan's and the build's assumptions as **[A]** | `DECISIONS.md` §29 (296–326), `ASSUMPTIONS.md` 204–214 |
| `CLAUDE.md`: part 3 is the current plan, on `part-3-judges-calibrator`; judge, calibrator and standards are outsiders; four large commits | `CLAUDE.md` (the edit was accepted) |
| `judge/wardsim_judge` and `calibrator/wardsim_calibrator` as workspace members, with lint, `mypy --strict` and tests; `standards/` | `judge/`, `calibrator/`, root `pyproject.toml`, `Makefile` |
| The walls, as tests: the simulator names no judge, calibrator or standard and holds no targets; the judge and the calibrator import only the contracts; the calibrator imports no judge; standards hold no code | `judge/tests/test_walls.py` |
| The run bundle and run set contracts, with JSON Schema | `wardsim_contracts/bundle.py`, `run_set.py`; `make schema` |
| In every bundle: `identity.json` (build, the effective run specification and its digest, mechanisms on, measured window, at close the simulation digest) and `opening.ndjson` (the opening state as log entries: one `create` per entity of the start snapshot, then the points each patient present had passed in the warm-up) | `wardsim_engine/host.py`, `build.py`, `warmup.py`; `World.mechanisms()` |
| `wardsim run inspect` shows the identity; `wardsim run diff` says whether two bundles are the same run and what their specifications differ in; `wardsim run convert` brings an older bundle to the contract without changing its log | `wardsim_engine/cli.py`, `identity.py` |
| A judge opens a bundle through the contract only, and refuses an older one naming the conversion | `wardsim_judge/bundles.py` |
| A small bundle of the invented hospital for `make ci` | `judge/tests/fixtures/bundle-invented/` |

**Self-checks**

| Check | Result |
|---|---|
| Each wall test fails when deliberately broken | **Pass** — a judge import in `engine/`, a WardSim import in `judge/`, a judge import in `calibrator/`, a `.py` under `standards/`, and a YAML of figures under `content/` each failed its wall; all undone |
| A real bundle validates against the bundle contract | **Pass** — `test_bundle_identity.py` (every log line as a `LogEntryEnvelope`) |
| The same manifest and seed in two processes: different run ids, the same simulation digest | **Pass** — two `wardsim run start` subprocesses |
| Alike but for the calendar start, or one disruption script: different run identities for the same seed | **Pass** — `hospital-four-weeks-plain` and `-disrupted` with seed 44, a later start, one script |
| The pinned bundles converted, simulation digests recorded | **Pass** — `H61-pinned.md`; the log of each unchanged |

## H62 — Running sets of runs with no services; the same run both ways; warm-up

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| `wardsim run start <manifest> --seed …`: no services, nothing attached unless `--attach scripted-client` (told its role, place and waiting status by the run set's `attachOptions`), with a configuration, overrides by name or address, a warm-up, length and start | `wardsim_engine/runner.py`, `cli.py` |
| `wardsim run set <file>`: each seed its own process, in parallel up to a limit; a finished run reused only when build, run-specification digest and seed all match (the digest is worked out before running and checked against the run's own); the run-set index; a failed run reported | `runner.py` |
| The same run both ways: through the operator's control face with the manifest's own clock, and through `run start` | `test_run_sets.py` |
| The run-set path never loads a snapshot made elsewhere: each run warms up under its own configuration, overrides and seed; the operator's restore is unchanged | `runner.py`, `control.py` |
| A snapshot of the conditions hospital continues as an unbroken run | `test_run_sets.py` |
| `scripts/soak.py` kept as the engine's performance measure (decision 321) | |

**Timing** (decision A3). A two-week run of the conditions hospital from empty: 157–216 s of wall
clock each with five to ten running at once on 14 cores (M3-class laptop); a 28-day run 540–600 s
with five at once. The budget for H70 and H71 is set from these.

**Self-checks**

| Check | Result |
|---|---|
| Five seeds: five bundles and an index; again: nothing run; a changed start or disruption: all five again | **Pass** — `test_run_sets.py` |
| Nothing attached unless the run set says so, and the bundle says which | **Pass** |
| The both-ways test | **Pass** — the same simulation digest. No broker here (`nats-server` is not installed): the "live" side is the host driven through the control face, which is what the bridge calls (decision 320) |
| An override in a run set applies to the warm-up too | **Pass** — more patients in the opening state when the arrival rate is moved by address |
| Restored snapshot of the conditions hospital continues the same world | **Pass, with two differences logged** — the scheduler's event numbers on steps and the `involves` annotation differ after a restore; the world does not (`CHANGES_NEEDED.md` §18.1, decision 322) |
| Ward occupancy shows no upward drift over the first measured week, over five seeds | **Fails for the uncalibrated conditions hospital** — see "Warm-up" below. Fallback taken: a 28-day warm-up (decision 327); checked again on the calibrated configuration in H71 |

**Warm-up — a finding.** Five runs of the conditions hospital from empty for 56 days
(`findings/pinned/h62-bed-occupancy-56d.json`, `findings/scripts/h62_warmup.py`). Ward-bed
occupancy, weekly mean over the five seeds:

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Ward beds held | 31% | 57% | 65% | 72% | 78% | 84% | 86% | 89% |

It is still rising after eight weeks, and two seeds pass 95% in week 8. **The uncalibrated
conditions hospital has no steady state within two months**: beds are needed faster than they are
given up, and the hospital fills. That is not something a warm-up can fix: it is a gap between
what patients need (stays, admissions) and what the hospital releases (discharge), which the
calibration's hospital stage has the levers for (the stays held back from the population stage,
discharge settings), and goes to `CHANGES_NEEDED.md` §18.2. The register's figure is 75.3% of
staffed beds. The fallback taken (decision 327): a **28-day warm-up** for calibration and trial
runs — by then occupancy is near the register's level and the steepest climb is over — with the
drift reported in every starting-point report, and the steady-state check repeated on the
calibrated configuration in H71. A 56-day run writes a 3.4 GB log; a two-week run after a 28-day
warm-up takes about ten minutes with five at once.

## H63 — A structural gap: operating lists booked by expected length

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| The register row `scheduled_vs_actual_case_duration` (37% of elective cases exceed their booked time; one opened source, Saudi Arabia, Low) | `research/parameter-register.csv`, `register-roles.csv` |
| A booking may take its own case's expected length: the quantile of the case's own duration distribution (drawn by name at booking, so the course the patient will have) plus an allowance. General engine change, off until content asks; no kind of unit named | `Books.expected_from`, `expected_quantile`, `expected_plus`; `World._expected_length`; `parameters.quantile` |
| Turned on in `community-200-conditions` only: the 63% quantile of the operation length, plus 35 minutes' turnover | `units/operating-suite.yaml`, `parameters.yaml` (`or-booking-quantile`, Low; `or-booking-allowance`, Assumed) |

**Self-checks**

| Check | Result |
|---|---|
| The share of lists running past their end moves toward its register row, reported beside it | **Pass** — days the latest room ran past 15:30, two weeks from empty, mean of five seeds: **86.7% before, 62.2% after**; the register's `late_start_minutes` row says the latest room overruns on 58.9% of days. First cases within five minutes of their slot: 48.6% before, 49.2% after (76% in its row; unchanged by this). Nothing tuned |
| The H27 baseline and the shipped runs hold | **Pass** — `test_runs_unchanged.py` |

## H64 — Tunable values with addresses, ranges and constraints; configurations chosen at run time

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| An address for every number: `<kind>/<parameter>[@<key>]/<field>[/<entry>]`; for each, its type, unit, range (written, or the Assumed default of half to twice), step and constraints (a share table keeps its sum, low stays below high, a count is whole and at least one); reading, writing and refusing a value that breaks a range or constraint, with the reason | `wardsim_content/tunable.py` |
| Overrides by address in a run set or manifest; beyond a range only if marked `beyond_range` (never in a calibration) | `tunable.apply_addresses`, `runner.manifest_for` |
| Only Assumed and Low values move; Medium and High are listed as fixed (A1). Numeric ranges written for the Low values whose register rows give numbers | `Parameter.range`; `community-200`, `community-adults`, `human-limits` parameters (decision 325) |
| Staffing reachable: the conditions hospital's staffing as 46 `staff_count` parameters with the same values; physical capacity stays a literal, so no address reaches it (A2; decisions 324) | `community-200-conditions/hospital.yaml`, `parameters.yaml`; `UnitInstance.staff` may name a parameter |
| `Parameter.calibrated` (value replaced, standard, calibration, digest) beside `traces_to`; no content test looks under `calibrator/` | `schema.py` |
| A configuration chosen at run time: `content/configurations/<name>.yaml` (hospital, population and behaviour by id and hash), checked by a content test; the run commands, the operator's control (`run_create` takes `configuration`, `hospital`, `population`, `behaviour`) and the viewer's operator bar take one; a package stands in only for one it extends | `wardsim_content/configurations.py`, `control.with_configuration`, `OperatorBar.tsx`, API `RunCreateRequest` |
| `wardsim content tunable <configuration>` | `wardsim_content/cli.py` |

**Self-checks**

| Check | Result |
|---|---|
| Shipped runs byte-identical before and after | **Pass** — `test_runs_unchanged.py` |
| `wardsim content tunable` lists every tunable value with address, value, type, unit, range, constraints and confidence, by package kind | **Pass** — 278 movable numbers in the conditions configuration |
| A keyed share, a table entry and a distribution field moved by address; a sum-to-one break refused with the reason; a bed count and a High value refused, a staffing count accepted | **Pass** — `test_tunable.py` |
| An invented hospital extended by a package changing two values runs the base's disruption, and the bundle names the package chosen | **Pass** — `fixture-a-tuned` by the configuration `fixture-tuned`, `test_run_sets.py` |
| The viewer offers the choice (browser) | **Not run in a browser**: the API needs NATS and no broker is installed here. The operator bar's configuration choice is covered by `operatorConfiguration.test.tsx`; noted in `STRESS.md` |

## H65 — Research: the standards

**Status: done** · 14–15 December 2026 (a research pass in a delegated session; every source opened)

| What | Where |
|---|---|
| The national standard: 11 who-arrives figures (triage levels 1–5, three reasons for visit, share admitted, share of admissions to critical care — NHAMCS 2022, ages 15+; clinic non-attendance — one Illinois network) and 3 what-happens figures (adult ward and critical-care occupancy — NHSN weekly, Dec 2025–Nov 2026; critical-care stay median — eICU) | `standards/us-national/` (`standard.yaml`, `sources.csv` 11 rows, `README.md`) |
| California, extending the national standard: the month pattern of adult ED visits not admitted (HCAI 2022–24, ages 19+), ward and critical-care occupancy; every national figure it lacks filled by the parent's (`use: parent`, with why) | `standards/us-california/` (9 source rows); no `inputs.yaml` — the Title 22 §70217 ratios are already the base packages' (wards 5, critical care 2), and the ED 1:4 and recovery 1:2 do not map onto one address (said in its README) |
| What each figure measures, what was considered and left out, the guards, the wanted list | `research/findings/J/J1-national.md`, `J2-california.md`, `J3-comparability.md`, `J4-guards.md`; `standards/README.md` |

**Self-checks**

| Check | Result |
|---|---|
| Both standards valid against the standard contract, in two parts; no source row without an opened source | **Pass** — `load_standard` on both; 20 rows, all opened (dated 14 December 2026, the machine's date) |
| The comparability table accounts for every figure considered | **Pass** — `J3-comparability.md`: usable, not usable, and what would make each usable |

**What the research found, for the review.**
- **The national what-happens part is thin.** Every national ED time (CMS OP-18b, OP-22,
  NHAMCS Table 3), LWBS and boarding figure found is of all ages or is a hospital-level median,
  so none is a target for an adult simulator (rule 8). The ED part of what happens is empty;
  occupancy and the critical-care stay remain.
- **No guard has a figure.** Published rates are per patient-day, per call or per handover, and
  often not American; the judge's guards are per-day counts. `J4-guards.md` gives a direction for
  each, and a 4-hour boarding threshold a calibration could adopt as a limit.
- **The NHAMCS 2022 public-use file** would add most of what is missing (adult ED times,
  boarding, LWBS, waits by triage level, hour and weekday curves). It is free, but a data
  download: **not downloaded without Sam's approval** (on the "Needs Sam" list).
- "Adults" is taken to cover a source's 15+, 18+ or 19+ cut (decision 328). A mix share — a
  triage level, a reason, a month — is not a point passed: the standards write it in `numerator`
  as `need:<need>=<value>` or `arrived@month=<n>`, a convention the judge reads (decision 329).
- The research's proposals for the contract and the model are in `CHANGES_NEEDED.md` §18.3–18.7.

## H66 — Measures

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| The forms — duration (median, mean, quantile; or a share at most or at least a threshold), share, rate, count, time-weighted level (of places, or of things held open such as intentions), share of days — each over a cohort, between named points (and `booked-start`, `later:a|b`, `event:<name>`), with the handling of what was under way at the window's start and still in care at its end; one pass, starting from the opening entries, without holding the log | `judge/wardsim_judge/measures.py` |
| The same over a population sample, for who-arrives measures | `judge/wardsim_judge/population.py` (built with H69) |
| Measure definitions as data: the hospital's (36, outcomes and guards, with the mechanism each depends on) and who-arrives (24, written to match the standards' figures) | `judge/measures/community-200.yaml`, `arrivals.yaml` |
| `scripts/soak_report.py` moved onto the library and deleted | `findings/scripts/h66_reproduce.py` |
| `wardsim-judge describe`, to the judge-description contract | `wardsim_contracts/judgement.py`; `wardsim_judge/judging.py` |
| No fact was missing from the log for a guard: every guard counts an event the engine already notes | |

**Self-checks**

| Check | Result |
|---|---|
| On the pinned bundles the library reproduces the outputs recorded in H61 | **Pass** — 43 of 43: every line of the H44 soak report, and M12's counts on all five seeds (`findings/pinned/h66-reproduced.md`) |
| A bed held for the whole window with no event in it is 100%; an intention open before the window and never closed counts as open; a stay begun before the window enters occupancy but not a duration needing both ends | **Pass** — `judge/tests/test_measures.py` |
| A measure whose mechanism is off is `inactive`, not zero | **Pass** |
| Four weeks of log measured in under 30 s with flat memory | **Pass** — the H44 bundle (836 MB, 891,478 entries, all 36 measures): 5.2 s, 43 MB peak |
| A test per form on a hand-written log, with an empty window, too few cases and patients still in care | **Pass** — `test_measures.py` (11 tests) |

## H67 — Judging against a standard

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| A standard loaded and checked against its contract: every figure names a source row that exists and was opened, and a complete measure specification; anything but aggregate figures is refused (the contract has no place for a path or a patient) | `wardsim_contracts/standard.py` |
| Matching field for field; `not_comparable` with the differing fields named; a standard that extends another resolved, each figure saying which standard it came from; `no_figure` for a measure the standard has no figure for | `wardsim_judge/judging.py` |
| `wardsim-judge standard`: one configuration and one run specification only; per measure the value by seed, mean, spread, cases, status, figure, band and difference in bands; the judgement (stable order, no timestamps) and a report with outcomes and guards apart and everything not compared listed | `judging.py`, `report.py`, `commands.py` |
| `wardsim-judge population` over samples, against who arrives | `population.py` |

**Self-checks**

| Check | Result |
|---|---|
| The same inputs give a byte-identical judgement twice, valid against its contract | **Pass** — `judge/tests/test_judging.py` |
| A figure whose statistic differs is `not_comparable`; too few cases `too_few`; a mechanism off `inactive` | **Pass** |
| A standard naming a missing source, an incomplete specification, or a path, an order of steps or a time for one patient is refused | **Pass** |
| A standard extending another shows each figure's standard; a measure with no figure is `no_figure` | **Pass** |
| The uncalibrated conditions hospital judged over five seeds | see "Judged" below |

**Judged: the uncalibrated conditions hospital against `us-national`** — five seeds, a 28-day
warm-up and two weeks measured (`findings/H67/uncalibrated-us-national.md`, `.json`). How far
from national, and where:

| Figure | Hospital (mean of 5) | Seeds | National | Band | Where |
|---|---|---|---|---|---|
| Ward beds occupied | 80.8% | 75–88% | 76.0% | 72.8–78.0% | above, 0.53 band-widths |
| Critical-care beds occupied | 53.1% | 36–90% | 72.9% | 70.8–75.6% | below, 3.7 band-widths |
| Critical-care stay, median | — | — | 1.57 days | 1.2–2.0 | **too few**: 21 stays on one seed, 30 needed |

The other 36 measures are reported with no figure (the national standard has none for them):
among them an ED stay of 200 minutes for patients sent home and 439 for those admitted, boarding
208 minutes (median), 3.1% leaving unseen, and every guard. Two findings for H71: two weeks
gives **too few critical-care stays** to compare (a setting of the run, plan §7); and
critical-care occupancy varies from seed to seed far more than its band is wide (sd 21 points
against a 5-point band), so five seeds cannot pin it down.

## H68 — Judging a pair; a trial shown end to end

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| `wardsim-judge baseline`, taking two run-set indexes: the common specification and the declared difference read from them, checked against the bundles' identities (difference in nothing else, the same build, the same seeds), refused otherwise naming what differed; "none" allowed | `judge/wardsim_judge/pairs.py` |
| Per measure: the paired difference by seed, its mean, a 95% interval from the paired differences (Student's t), "no difference shown" when it spans zero; the report leads with any guard that moved the wrong way, then outcomes, then every guard, with the number of seeds and the method | `pairs.py`, `report.py` |
| Markers, descriptive: one per test run at the first moment a named running count crosses its threshold where the baseline's has not (or the reverse), at each disruption, and at the first request from what is attached; one file per test run in the form the viewer reads | `pairs.make_markers`; `--markers`, `--thresholds` |
| Two demonstrations, five seeds each on `hospital-two-weeks-conditions` (a 14-day warm-up, one week measured): the surge script as the declared difference; and the scripted client attached, the baseline with no services | `findings/H68/surge-pair.md`, `attached-pair.md`, `.json`, `thresholds.yaml` |

**Self-checks**

| Check | Result |
|---|---|
| A set paired with itself, difference "none", is accepted and shows zero on every measure | **Pass** — `judge/tests/test_pairs.py` |
| The disruption pair is accepted and shows the disruption where it should | **Pass** — the surge: 5.6 more arrivals a day (95% interval 2.5 to 8.7), ED waits and stays up, 1.0 point more leaving unseen, ward and critical-care occupancy up; the wait guards for triage 1–2 and 3–5 moved the wrong way and lead the report. Its markers sit at "Surge begins" and "Surge ends" and at the threshold crossing of facts lost at handover. **Not checked in a browser** (no NATS server here; `STRESS.md`) |
| The scripted-client pair is accepted | **Pass** — no difference shown on any measure: one simple client placing waiting patients every 30 minutes does not move averages over five seeds |
| Refused with the reason: different seeds; an undeclared parameter change; a different warm-up or calendar start; a declared difference the bundles do not show | **Pass** — `test_pairs.py` |
| (found on the way) A baseline made on another simulator build is refused | **Pass** — the first baseline was made before an edit to the content library; the judge refused the pair ("differ in build"), and the baseline was run again on the same build |

## H69 — Generating a population; the population calibrated

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| `wardsim population sample <population> --start --days --seed [--bookings source=n] [--overrides file] --out file`: the same named draws a run uses, with no hospital; arrivals with their times (through the hour, weekday and month curves from the calendar start); bookings by ordinal with their patients and whether kept, no times | `engine/wardsim_world/wardsim_world/sample.py`; `wardsim_engine/population.py`; contract `wardsim_contracts/population.py` |
| Stage one in the calibrator: preflight (the conversions' units), generate and judge, set what is given (inside the range, else a gap), fit what is not (a pattern search; a group that keeps its sum moved together), check on new seeds; the package if anything changed; the population result always | `calibrator/wardsim_calibrator/population.py` |
| The national population: `community-adults-conditions` against `us-national` | `calibrator/calibrations/conditions-us-national-arrivals/` (`report.md`, `population-result.json`) |

**Self-checks**

| Check | Result |
|---|---|
| A sample predicts a run: every arrival in the sample with the same time and patient; booking *k* the same patient in a run; two clinic schedules give different numbers of booked patients and the same characteristics, booking for booking; a different calendar start a different sample and identity | **Pass** — `services/sim-engine/tests/test_population_sample.py` (against one-day runs of the conditions hospital) |
| A candidate is sampled by overrides alone; the identity changes with them | **Pass** |
| The population result is written when nothing changed, names the base, lists frozen and held-back addresses | **Pass** — `calibrator/tests/test_population_stage.py`, and the national run |
| A year sampled in under a minute | **Pass** — 9.4 s for 365 days of the conditions population with 12,000 bookings |
| One setting wrong against an invented standard: found, set through "what sets what", reported before and after; a conversion whose units disagree refused; three shares that sum to one fitted by joint moves, still summing to one | **Pass** — `test_population_stage.py` |
| The national report: every who-arrives figure, generated value, difference | **Pass** — nine of eleven inside their bands. **Chest pain** is generated for 10% of adult arrivals against 6.3% and **abdominal pain** for 7.6% against 9.0%: the all-ages complaint table (High) is applied to the "other" journeys *and* every possible-ACS patient comes with chest pain, so chest pain is counted twice (`CHANGES_NEEDED.md` §18.8). Every setting behind these figures is Medium or High, so nothing moved: **ending "unchanged"**, the base population is stage two's |
| A hospital calibration naming a frozen population setting is refused | **Pass** — `calibrator/tests/test_hospital_stage.py` |

## H70 — The hospital calibrator, proved with two judges

**Status: done** · 15 December 2026

| What | Where |
|---|---|
| Stage two: specification, preflight (the budget split and the most it can cost), starting point, screening, a pattern search, validation, revision, the final check, the four endings; runs through `wardsim run set`, judging through the judge command named in the specification | `calibrator/wardsim_calibrator/hospital.py`, `spec.py`, `objective.py`, `outside.py` |
| The outputs: packages through `wardsim content extend`, `content/configurations/<name>.yaml`, the record (`provenance.json`, `report.md`, `unreached.md`, `ledger.json`); `wardsim-calibrate check` | `writing.py`, `finish.py`, `commands.py` |
| A second judge, written against the contracts only, sharing no code with `wardsim_judge` | `calibrator/tests/fakes/second_judge.py` |

**Self-checks** (`calibrator/tests/test_hospital_stage.py` with a stand-in simulator — reached by
command, as the real one is — and the second judge; `test_end_to_end.py` with the real simulator
and `wardsim-judge` on the invented hospital)

| Check | Result |
|---|---|
| A standard made at known settings: every required measure inside its band on tuning, validation and final seeds; fitted | **Pass** |
| The same calibrator, unchanged, completes a calibration with the second judge | **Pass** — the stage-two tests all use it |
| A calibration scripts nothing: an address naming a step, a bed count or a frozen value is refused; the packages hold parameter values only | **Pass** — and `test_tunable.py` for the simulator's own `extend` |
| Defaults for length and seeds | **Pass** |
| Each ending by a test: fitted; partly fitted (a figure no setting can reach), writing its configuration; not fitted (a final check made to fail); interrupted by the operator, then resumed to the same result; interrupted by a budget too small, resumed with `--add-budget` to the same result as the larger budget; nothing run twice; the identity unchanged | **Pass** |
| Coverage does not change the ending | **Pass** — a judge reporting one more measure: the same ending and count of targets met; only the coverage line differs |
| A held-back population value that moves is not lost; stage one's package unchanged; a run from the configuration alone has the simulation digest of the winning candidate's run | **Pass** — `test_end_to_end.py`, with the real simulator: the configuration's run and the candidate's run (overrides on the base) are the same run |
| Screening a constrained group: each member has an effect, none, or no valid probe | **Pass** |
| Losing a measure does not win; a guard that cannot be computed or is past its limit puts a candidate out | **Pass** |
| Preflight refuses a budget with no search left | **Pass** |
| A judgement is not reused for a different happening; baseline and test swapped is a different judgement | **Pass** — `judge/tests/test_judging.py`, `test_pairs.py` |
| The same specification and seed give the same packages, byte for byte; they load through the ordinary loader | **Pass** |
| `check` reports a match, and a stale base after a change | **Pass** |

## H71, H72 — in progress: the two calibrations, and what running them found

**Status: in progress** · 15 December 2026

The regional calibration is done; the national one is running. Running them for real found four
things, fixed here:

| Found | Fix | Where |
|---|---|---|
| A third of the national screening candidates hung on one seed for an hour, twice each: an **engine livelock**. `OutsideAfterWait`'s "ask again in" was too small to move the clock at day 24 (2.1 million seconds), so a look fired at the same instant forever | A look is never scheduled at or before now; the next representable moment instead. Shipped runs byte-identical; a test fails without the fix | `World._look_at`; CHANGES_NEEDED 18.9; decisions 342–343 |
| A run past a limit was retried, so two hours lost per hang | `budget.run_limit_minutes` ends a run set, whose whole process group is stopped; no retry of a run past any limit | `outside.py`, `hospital.py`; decision 344 |
| **The disk filled** at 00:27 (456 GB of runs; 2.6 GB a run) and both calibrations died | A judged run is trimmed to its identity, measure files and gzipped logs (0.05 GB); the bundle contract reads `<name>.gz` | `outside.trim`, `wardsim_contracts.bundle.read_entries`; decision 345 |
| **Most runs measured noise** (Sam: "consider if it could be done with less iterations"): twelve values tuned where two moved a figure past the seeds' spread, and a search spent on a figure nothing reaches | A screening effect must pass the pooled seed-by-seed spread; a required figure no value moves toward its band is out of reach, left out of the search's distance and named in the report | `hospital.screen`, `focus`; decisions 346–347 |

**The regional calibration (`conditions-us-california`)** — on the build before the fix
(`e7909f69`); 59 runs of a budget of 180, none in the search:

| Check | Result |
|---|---|
| Ending | **Partly fitted**: 1 of 2 required figures inside its band on the final seeds |
| Ward occupancy | 75.5% (band 75.5–80.9%) — inside, at the band's edge; the starting point already met it on the tuning seeds, so no value moved |
| Critical-care occupancy | 49.3% (band 70.4–75.4%) — **out of reach**: only the intensivist count moves it past the noise, and away from its band |
| Values tuned | 5 (screening kept them), against 12 before decision 346 |

Still to do: the national calibration; the regional final check run again on the fixed build;
then H71–H73 as planned.

## Lever audit (15 December 2026, branch `claude/lever-audit-a8131b`)

Outside the plan: can something attached to a run change what happens? Yes — see
`LEVER_AUDIT.md`. Attach options and an attached script are now part of a run's identity; a
script can be attached (`attached: [script]`); a warm-up can be kept (`WARDSIM_WARM_UP_CACHE`,
opt-in). Five write tests in `content/tests/test_lever_writes.py`; blunt scripts and a ceiling in
`scripts/levers/`; 15 levers judged against one baseline (14 d warm-up, 7 d, seeds 11–15),
three stopped unfinished. Proposals in `CHANGES_NEEDED.md` §19; decisions L1–L7.

## Part 3 frozen (15 December 2026)

**Status: frozen part-done** (decision 348)

- **What went to `main`:**
  - H61–H70, done.
  - H71–H72, in progress (above).
  - The lever audit.
- **Not started:** H73.
- **How the branches were joined:**
  - The lever audit's branch merged `part-3-judges-calibrator` (`4dbd35f`) into itself (`18ea20f`).
  - `part-3-judges-calibrator` was fast-forwarded to `18ea20f`.
- **What is left:** `REVIEW_PART3.md` §6, carried over to a later branch.
- **Next:** a trial runner, on its own branch from `main`.

# Part 4 — the trial runner (H74–H85)

**Status: built (15 December 2026), real-stack checks batched** (`REVIEW_PART4.md` §2). The plan is `DEVELOPMENT_PLAN_PART4.md`, on the branch
`part-4-trial-runner`, cut from `main` at `a9e7264` (the merge of PR #2, which holds part 3 and the
lever audit) on 15 December 2026. Sam answered all ten of its questions on 15 December 2026
(decisions T6–T15, `DECISIONS.md` §32); building waits for his word to start.

- **Set up (15 December 2026):** the plan moved from `working/trial-runner/PLAN.md` into
  `docs/`; its decisions and assumptions into `DECISIONS.md` §32 (349–373) and `ASSUMPTIONS.md`
  (229–238); what planning found into `CHANGES_NEEDED.md` §21; the plan then checked against the
  code on `main` and corrected (its §8, §9 and §11 say what was found).
- **Started 15 December 2026** on Sam's word. §0 gained "Working fast" (commit `9c84d88`).

## H74 — Start

**Status: done.** `trial/` is a workspace member; `wardsim-trial check <spec>` loads and checks a
specification and runs nothing. Contracts in `shared/wardsim_contracts`: `attachment.py` (the
declaration, the run card, the return card, and which fields may be kept), `trial.py` (the
specification, an outcome, the ledger, the pin) and the run-set index's form 2 (`repeat`,
`health`, `dependent`; form 1 still read). JSON Schema from `make schema`.

| Acceptance | Result |
|---|---|
| The wall tests fail when a forbidden import or word is added, and pass without | **Passes** (`trial/tests/test_walls.py`: rule 1 imports and names, rule 2 words about what a system is made of, each with a broken case) |
| `check` accepts the two examples and refuses, with the reason, a service with no `alive`, an `env` giving a value, a comparison naming no arm | **Passes** (`trial/tests/test_check.py`, with eight more refusals: credentials in addresses, carried state with repeats, an undeclared given stack, a malformed commit, missing files) |
| Shipped runs unchanged | **Passes** (`content/tests/test_runs_unchanged.py` in `make ci`) |

Found: the judge's wall scans `shared/` for the judge's name, so the trial contract gives no
default judge command; the runner supplies it.

## H75 — Live runs from a run set

**Status: done.** `manifest_for` and `choose_configuration` moved beside `settings_from_manifest`
in `wardsim_engine/control.py`; `settings_for_run_set` is the one path from a run set and a seed
to a run, used by `wardsim run set` and the control face, with `run_one`'s clock rule (nothing
attached: `UNATTENDED`). `POST /api/sim/runs` takes `runSet`, `seed`, `clock`, `attachments`,
`attempt`; answers at once; the run is made on a thread; `GET /api/sim/state` says `made` and
the attempt id; asked again with one attempt id, the same run. A write between made and started
is refused (`not_started`, 409). The build on the observer's health; the bundle download. The
scripted client's docstring corrected (§19.12). `openapi.json`, the guide's control page and its
variations page.

| Acceptance | Result |
|---|---|
| A live run from a run set with a warm-up, overrides and a disruption has the run specification digest `wardsim run set` predicts | **Passes**, and the simulation digest equals the headless run's (`services/sim-engine/tests/test_live_run_sets.py`) |
| Making a run with a 28-day warm-up answers in under a second | **Passes**; made later is shown on the 6-hour warm-up (a 28-day warm-up of the fixture hospital takes minutes) |
| A write between made and started is refused | **Passes** (while being made, and once made) |
| A run made the old way is what it was | **Passes** (the existing control and run-set tests, unchanged; the state answer gains fields only for a run made from a run set) |
| One attempt id, one run | **Passes** |

## H76 — The same run on the real stack; the stack itself

**Status: built; real-stack acceptance in part.** The runner's stack: `trial/wardsim_trial/stack/`
(`compose.yaml`, `events.yaml`, `ManagedStack`, `StackClient`); the one-seed sameness check
(`sameness.py`); the outside calls ending a whole process group (`outside.py`). The API refuses
a caller with no credential under `WARDSIM_REQUIRE_IDENTITY=1`; the stored stream is emptied
when a run is made. The acceptance is `trial/acceptance/h76_stack.py`, run from a frozen copy of
the source so its build does not move while part 4 is built.

| Acceptance | Result |
|---|---|
| Sameness on the real stack, both hospitals | **Not yet run.** The first attempt made a run before HAPI had started (fixed: the stack waits for `/readyz`). The second ran out of disk in the podman machine: each project built its own images (fixed: one pair, tagged by build). Freeing the machine's disk needs Sam (below) |
| The runner's gate | The one-seed check is built; its trial-level test is H81's |
| Two runs one after the other hold nothing of each other | Not yet run (as above) |
| The boundary from the system's side | **In part.** With no credential `POST /api/sim/runs`, `/api/sim/start`, `GET /api/observer/health` and `/fhir/Patient` answer 401. From a container on the API's network, the API answers and HAPI cannot be reached. The broker **was** reachable in that run because the event login was on (its port is then published by design); the check is now split, with the login off first. The event login may subscribe to `wardsim.event.>`; publishing to `wardsim.ctrl.start`, `wardsim.query.state` and `wardsim.gateway.started` was refused (`permissions violation`). An `agent` identity on operator and observer endpoints: added to the check, not yet run |
| The development stack untouched | **Passes** for the run that finished: no container or volume outside `wardsim-trial…` changed |
| Timings | Not yet run |

**Needs Sam: the podman machine's disk is full.** H76's runs built six images of about 3 GB in
all (`localhost/wardsim-trial-h76-{fixture,boundary,clean}-{sim-engine,api}:latest`) before the
disk filled, which may also affect other containers on this machine. Removing them was refused to
this session. They can be removed with `podman rmi` on those six names; the stack now builds one
pair of images per simulator build.

## H77 — One identity per agent

**Status: done; real-stack checks not yet run.** `services/api/wardsim_api/tokens.py`: a bearer
token that is a JWT is checked against the issuers of the run's attachments (from the engine's
`attachments` query, kept two seconds): asymmetric algorithms only, `exp` and `iss` required, an
audience only if declared, the agent from `sub` or the declared claim. A valid one is
`<label>:<agent id>`, role `agent`, carrying its attachment. Keys at an address are fetched when
first needed and again for an unseen key; keys given as a file are handed in by the runner
(`POST /api/sim/attachments/{label}/keys`), kept with the run in the engine, public members only.
PyJWT and `cryptography` added (`docs/DEPENDENCIES.md`). The gateway sends its request id to the
FHIR server as `X-Request-ID`.

| Acceptance | Result |
|---|---|
| A thousand subjects each write under their own actor; none registered | **Passes** (`services/api/tests/test_agent_tokens.py`: a thousand agents, each its own caller; the only key call is the one hand-in). "Two hundred first seen mid-run" is the same path: no agent is known before its first token |
| Refused with the reason: unsigned, another key, expired, another issuer, a role claimed | **Passes**, and a token signed with a shared secret |
| Three issuers by the same check | **Two of three pass**: a key pair a fake made itself, a key address served by a fake provider. **Keycloak not yet run** (needs the stack) |
| A key made after the run, a key rotated mid-run | **Pass** |
| Nothing makes a private key or signs a token outside tests | **Passes** (`trial/tests/test_walls.py`, with broken cases) |
| An attachment's token cannot reach the operator or the observer | **Passes** (403 on start, reset, runs, health, log) |
| The table alone; the development default open; a trial stack closed | **Passes** |

Not yet checked: whether HAPI 7.4.0 logs `X-Request-ID` (needs the stack).

## H78 — Correlation

**Status: done.** An attachment's request must carry `X-WardSim-Run` naming the run in hand, and
none is taken once that run has ended (409, with the reason). `GET /api/stream` takes an identity,
resumes from `Last-Event-ID` out of the stored stream (an ordered JetStream consumer from the
start of the run, skipping what was seen), narrows by `?subject=`, and an attachment's stream is
bound to its run. The gateway counts writes in hand; `POST /api/sim/drain` waits for none.
`traceparent`/`tracestate` go on the `work/start`, `work/finish` and `timer_set` log entries.
`POST /api/sim/notes` writes a run-lifecycle entry. The convention is in the agent guide.

| Acceptance | Result |
|---|---|
| A bundle and a fake system's log join, nothing left over | **In part**: every agent entry carries its actor and trace context (`services/sim-engine/tests/test_correlation.py`); the whole join is H83's, with the sample's own log |
| A left-over process: a request for the last run, and one with no stamp, refused; its stream closed | **Passes** for the requests (`test_agent_tokens.py::test_h78…`); the stream's closing is in its code, checked on the stack later |
| A write in flight while a run ends is waited for before the next is made | **Passes** for the drain (`services/api/tests/test_correlation.py`) |
| A follower that reconnects misses nothing and sees nothing twice | **Passes** on its logic; on the stack later |
| Notes are in the log; the simulation digest is unchanged | **Passes** |

## H79 — The clock when attached

**Status: built without "seen"; the gate not yet measured.** `wardsim_engine/following.py`: with
something attached, the clock waits a tail only after an instant that published a followed
subject (declared `follows`, or a stream's `?subject=` told to the engine as `follow` and
`unfollow`). A lease from an attachment must carry `after`; the engine writes a `lease_answers`
clock entry saying whether it was late. With nothing attached, none of this is on.

| Acceptance | Result |
|---|---|
| Nobody following: no tail, the run's digest unchanged | **Passes** (`services/sim-engine/tests/test_clock_attached.py`) |
| A follower of one subject: tails only after it | **Passes**: one counted per followed instant, none for the other publishes |
| A lease from an attachment with no sequence is refused; one from the table is not | **Passes**; one naming an event not yet published is refused too |
| The gate's numbers recorded, the decision by T7 | **Not yet**: the measurement is on the real stack (H76's disk). Until it is made, "seen" is **not built** and the plain tail and filtering stand; this is recorded as the gate's default, not as its result |
| A short tail makes late leases, counted | **Passes** (no tail: late leases; a one-second tail: none) |
| A lease past its time to live, and one whose instant was left, counted | **Passes** for the late lease; one past its time to live is the clock's existing `lease_expired` entry |
| The "seen" lines | Do not apply until the gate is passed |

## H80 — The lifecycle

**Status: done with fakes.** `trial/wardsim_trial/lifecycle.py`: make, prepare (with `reset`
first when an arm starts fresh that way), ready, start, watch (state, `alive`, the wall-clock
limit, a stop asked for), stop with grace, close; both forms of every hook; keys given as a file
handed in when they appear or change. The outcome is read from the stack and the bundle's log:
`hold-limit` from the clock's `max_hold_reached`, `silent` when no entry's actor is the
attachment's, `ran-degraded` from late leases, unanswered leases, events not published, a return
card saying so, or a stop not answered. The run card on disk keeps no run-time field; output goes
to a scratch folder outside the record; a launched system writes its return card beside its run
card. Fakes: `trial/tests/fakes/` (a stack with a small HTTP face, a launched system whose
behaviour comes from its options, a service in the test).

| Acceptance | Result |
|---|---|
| Each fake gives exactly its outcome, stopped and closed, nothing left running, the next run clean | **Passes**: `ran`, `not-ready`, `lost`, `hold-limit`, `silent`, `ran-degraded` (stop ignored); a run after a lost one is clean (`trial/tests/test_lifecycle.py`) |
| A system on another address, reached only by HTTP, runs a whole run | **Passes**; and one that stops answering `alive` is `lost` |
| A system that takes five minutes to prepare delays only the clock's start | **Passes at two and a half seconds** (a reset hook that sleeps): ready waits, the run's own length does not change. Five minutes is in the batch of real-stack checks |
| A secret put everywhere is found nowhere by default, and only under `kept/` when asked | **Passes**: output, error, return card notes, version, claims, commit, images, a trace address with a password and a query, and the specification's own version and claims. Asked for, it is in `kept/` (and in the kept return card's claims and notes, which the specification asked to keep) |
| A system's whole process group is ended | **Passes** (`outside.end_group`, used for every hook) |

`interrupted` and `resume` moved to H81 (plan §11).

## H82 — The judge's part (built before H81)

**Status: done.** Throughput measures (`operations-per-day`, `ed-seen-per-day`,
`ward-admissions-per-day`, `critical-care-admissions-per-day`, `departures-per-day`, role
`throughput`) in `judge/measures/community-200.yaml`; a pair names a measure available on one
side only (`onlyOn`); `dues-dropped-per-day` counts `due_lapsed`; the interruption guards depend
on `plugin:response=interrupting`. Repeats averaged within a seed, with the spread within each
seed; a pair of dependent runs gets differences and no interval. The pair report in the order of
§4.13 sections 2–6. Judge version 0.9.0. `JUDGE.md`; `CHANGES_NEEDED.md` 19.1, 19.2, 19.5, 19.6
done.

| Acceptance | Result |
|---|---|
| On `mark-or`, the first finding is that no operation was done, the theatre measures available on the baseline only | **Passes** on 0.9.0: operations done −7.77 a day (all of them); four theatre measures "on the baseline only" (`findings/part4-levers-again.md`) |
| On `bed-early`, ED patients seen falls, and the imaging improvement sits under the line | **Passes**: emergency patients seen −75.7 a day under "The hospital did not do the same work"; imaging −40.8 minutes in the outcomes below it. The run is the audit's: 3,867 tasks, the same differences |
| Judgements of standards unchanged but for the measures added | **Passes** (`judge/tests`, unchanged but for the new measures) |
| Repeats, dependent runs, the report's order | **Pass** (`judge/tests/test_pairs_part4.py`) |

## H81 — The trial

**Status: done with fakes.** `trial/wardsim_trial/trial.py` and the CLI: `plan`, `run`,
`resume`, `add-seeds`, `judge`, `report`. Baselines headless (reused by identity, warm-ups kept)
unless the gate of T15 says otherwise; a ledger written ahead of every step; reconciliation on
resume; a pin; carried state in a fixed order; the pair's indexes with only the seeds valid on
both sides; the report's sections 1 and 7 around each comparison's judge report.

| Acceptance | Result |
|---|---|
| Five seeds unattended to a report; stopped after two and resumed: three more, nothing twice; two seeds added later run only those, on both arms | **Passes** (`trial/tests/test_trial.py`) |
| A seed `lost` is left out on both sides and is the report's first line; two valid seeds give `incomplete` and no judgement | **Passes** |
| A against B, and one system with two option blocks, each a judged pair; three repeats give the spread | **Passes** for the pairs (with a fake judge); the spread is H82's, tested there |
| Carried state: out of run k is into run k+1; repeats refused; differences and no interval | **Passes** (the pair is marked `dependent`; the judge gives no interval, H82) |
| Crash recovery at both points | **Passes**: a run the stack accepted before the ledger saved it is found by its attempt id, closed as `interrupted`, run again, not charged, and no second run made for that attempt |
| A given stack holding someone else's run is left untouched | **Passes** |
| The pin refuses a changed content package, clock setting, option block, source file, image | **Passes** for each, for `resume` and `add-seeds`. A changed judge judges again (it is not pinned) |
| Three repeats, one timed out: the seed left out of that arm, completion 2 of 3, the comparison headed with its seeds | **Passes** |
| The gate: an engine patched to differ sends baselines to the stack, and no headless bundle is compared | **Passes** |
| The whole from a folder outside the repository | **Passes** |

## H83 — The sample system and its trial

**Status: built; its comparison waits for the stack.** `samples/early-beds/`: its own
`pyproject.toml`, `early_beds.py` (imports nothing of WardSim's: the standard library and PyJWT),
`README.md`, `trial.yaml` (five seeds, a week) and `trial-short.yaml` (two seeds, two days,
carried state). A dispatcher follows the stream and its timers; a case agent per new patient,
minted mid-run; every request names the run and carries a trace; every lease says what it
answers; a return card at stop; its own key pair made at `up`, the public half handed in by the
runner. Labelled "test instrument: harms on purpose" in its README's first line, its trials'
names, its options (and so the runner's notes in its bundles' logs) and its reports.

| Acceptance | Result |
|---|---|
| The checks of §4.14 | **Half done.** The in-process lever on 0.9.0: 3,867 tasks, the moves above (`findings/part4-levers-again.md`). The sample on the stack is in the batch (`REVIEW_PART4.md` §2) |
| The sample used every part of the contract | By construction and by its code; seen in a bundle once it runs on the stack |
| Run from the sample's own folder with one command | `uv run wardsim-trial run samples/early-beds/trial-short.yaml` — not yet run (the stack) |
| It imports nothing of WardSim's; it is labelled | **Passes** (`trial/tests/test_walls.py::test_rule_9…`) |

## H84 — The guide; watching a test run

**Status: done; the viewer on a trial stack not yet seen.** `ATTACHING.md` (every example run by
`services/api/tests/test_attaching_guide.py`: two declarations, the run card, three request
bodies, a token minted in Python and accepted by the API's check, and a minimal system copied from
the guide that attaches to a run and runs it). `TRIALS.md` rewritten around the runner, the
hand-made way kept as an appendix. `--viewer`: the trial stack's `viewer` profile, an observer's
token in the viewer's proxy (`ui/nginx.conf.template`, nothing added in development), the trace
link from the specification. The judge's markers from the specification's thresholds.

| Acceptance | Result |
|---|---|
| A second fake system, written from the guide alone, attaches and runs | **Passes** |
| A test run watched live in the viewer, played back with its markers | **Not yet run** (the batch) |

## H85 — Documents, release, hand-over

**Status: done.** Version 0.9.0 everywhere (build `0.9.0+840672b7094c0088`). `ARCHITECTURE.md`
§12.2 (the fourth outsider); `CHANGELOG.md`; `REVIEW_PART4.md`; `CHANGES_NEEDED.md` §22; the
assumptions taken while building, `DECISIONS.md` 374–382 and `ASSUMPTIONS.md` 239–247.

| Acceptance | Result |
|---|---|
| `make ci` green | Recorded with the `H83–H85:` commit |
| Nothing pushed, merged or tagged | **Holds** |


## Part 4 — the real-stack batch and the code review's fixes (16 December 2026)

The podman disk was freed by Sam. At his word ("shorter tests"), the batch was cut to what
answers the most in the least time; the two-week timing run, the conditions hospital's sameness
with a 14-day warm-up, and the full sample trial were not run. The code review
(`findings/part4-code-review.md`, `CHANGES_NEEDED.md` §23) was fixed in full, with a test each.

| Check | Result |
|---|---|
| H76 boundary | **Passes**: 401 without a credential on every endpoint; an agent's token 403 on every operator's and observer's endpoint; from a container only the API answers (HAPI, NATS unreachable); the event login may not publish to `ctrl`, `query`, `gateway` |
| H76 clean runs | **Passes**: the second run's record holds none of the first's patients |
| H76 sameness, fixture hospital | Seeds 1 and 3 the same; **seed 2 differed**, by the record server's version count only. Fixed (decision 384); all three the same with the fix |
| H76 sameness, conditions hospital | **Failed to make the run**: HAPI refused `Location/` (an empty reference). Fixed (decision 385); the sample trial's gate then found the conditions hospital the same on the stack and headless |
| H77 Keycloak | **Passes**: Keycloak 26.0's client-credentials token (RS256, agent in `azp`) accepted by the API's own check from the issuer and key address alone; a tampered token and another issuer refused (`working/part4-h77/`) |
| H79 gate | **"Seen" is earned** (decision 386): tails 48% and 56% of wall time with filtering on; no late lease. Not built (§23.13) |
| H83 short sample trial on the stack | **Passes** on the fixed build: gate the same; both runs `ran`; 2,635 and 2,775 requests, none refused; judged and reported. The first attempt found 18 leases refused as "not yet published" (§23.12, fixed) |
| H84 viewer | Up during both trials; **not looked at in a browser** |
| Code review findings 1–10 and the smaller list | **Fixed**, each with a test; finding 4 confirmed by a test that fails on the old code |
| Not run | The two-week timing; HAPI's emptying after a long run; `X-Request-ID` in HAPI's log; the stream's delay; a five-minute `prepare`; the full sample comparison on the stack |

## Part 4 — the second review's fixes (16 December 2026)

A second review of PR #3 (`findings/part4-code-review-2.md`, `CHANGES_NEEDED.md` §24) found ten
things; all are fixed, each with a test (decisions 387–392):

| # | Fixed |
|---|---|
| 1 | A key set is never written to the run log: its label, member count and `kid`s only |
| 2 | Services log the broker's address without its login; the managed stack passes the login apart (`WARDSIM_NATS_USER`, `WARDSIM_NATS_PASSWORD`) |
| 3 | A return card in the state folder is read and removed; `state/` is ignored by git; the sample writes its card beside its run card |
| 4 | A given stack must refuse no and wrong credentials; the viewer's proxy adds its token to reads only; an observer never writes |
| 5 | A gateway that will not drain stops the trial before the next run |
| 6 | The run a request named is carried to the engine, which refuses (`stale`) a call in another run |
| 7 | A trial owns only the exact attempt ids its record wrote down |
| 8 | A refused judgement returns `refused` (the CLI exits 3), and old judgement files are removed first |
| 9 | A failed simulator command never passes an earlier index for its own |
| 10 | `standard:` is refused at `check` until it is built |

Also: CI on `main` was red since the part 2.5 merge from a test that counted another test's view
build (fixed), and the README said 0.7.0 (now 0.9.0). Not re-run on the real stack after these
fixes; the stack-facing ones (2, 4b, 6) are covered by unit tests.

## The documentation cleanup (16 December 2026) — and this file is frozen

On the local branch `docs-cleanup`, cut from `main` at `4eb7f21` after part 4 merged; four
commits, not pushed. The plan was Sam's, agreed 16 December 2026 (decision 394).

- **Deleted** (all at the tag `v0.5.0`): the nine v0.5 documents, `docs/FHIR.md`, `dev_prompts/`.
  What they still held went first into `DEPENDENCIES.md` (the open-source-only rule) and
  `deploy/README.md` (service names, bring-up order, health, the API's settings).
- **Moved** with `git mv`, paths rewritten by a script: the old `docs/full-hospital/` is now
  `docs/`, `docs/guides/` and `docs/history/` (this file is `docs/history/PROGRESS.md`). Part 1's
  plan and review were renamed `DEVELOPMENT_PLAN_PART1.md` and `REVIEW_PART1.md`. No numbered
  section of any document changed its number.
- **Rewritten:** the openings of `ARCHITECTURE.md`, `DOMAIN.md` and `CLAUDE.md`;
  `DEPENDENCIES.md` audited for 0.9.0; `SECURITY.md`, `CONTRIBUTING.md`, `NOTICE`, the README's
  table; a new index, `docs/README.md`; the list of open sections at the top of
  `CHANGES_NEEDED.md`, and its §26.
- **A link check** kept as a test: `content/tests/test_doc_links.py`.

**Every content identity moved, and why.** Eleven files inside hashed folders named the old
paths: seven in content packages (`community-200`'s README and `parameters.yaml`,
`community-200-conditions`' README, the `parameters.yaml` of `community-adults`, `human-limits`
and `shift-frictions`, `plain`'s README) and four in standards (README and `standard.yaml` of
`us-national` and `us-california`). Sam decided to fix them in the move. A package's hash takes
every byte of its folder and goes into the run specification's digest, so every run-spec digest,
every kept warm-up's key and every base hash a calibration records has moved. **Committed
calibrations now report stale** under `wardsim-calibrate check`; kept warm-ups will be made
again; a trial part-run before the move cannot be resumed after it. No run behaves differently:
`content/tests/test_runs_unchanged.py` passes with no pinned value changed. No calibration, ledger
or pinned digest was changed to hide it. The hash covering more than a run can see is
`CHANGES_NEEDED.md` §26.1.

| Check | Result |
|---|---|
| `make ci` before the move's commit | **1 failed, 1139 passed.** The failure: `engine/wardsim_content/tests/test_tunable.py::test_every_shipped_configuration_names_packages_that_exist`. It pins the generated configuration `content/configurations/community-200-conditions-us-california.yaml` to the hashes of its hospital, population and behaviour packages; all three moved. Left red, as a calibration's output (`CHANGES_NEEDED.md` §26.2) |
| `make ci` before the rewrite and the link check | **1 failed, 1141 passed**: the same test, no other. `make ci` stops at the first failing step, so the rest was run by hand: vitest 136 passed; `tsc` clean; licence headers OK |
| `make ig` (the plan said `make guide`; the target is `ig`) | **Builds**: SUSHI 3.21.1, 0 errors, the one known warning |
| `content/tests/test_runs_unchanged.py` | **Passes**; the file is unchanged |
| The link check | **Passes**. On first run it found a link to `nats.conf` (removed after R1), now plain text, and three backticked paths to deleted or future files |
| `git grep full-hospital` | The changelog and `docs/history/`, and four lines of `DECISIONS.md` naming the branch `full-hospital-expansion`: a record, and a branch's name, not a path; left as written |

**This file is now frozen.** Every phase of parts 1 to 4 is done or frozen. The next plan starts a
new, short `PROGRESS.md` beside `docs/ARCHITECTURE.md`.
