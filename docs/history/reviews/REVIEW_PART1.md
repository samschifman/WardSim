# Review — the full-hospital build, H0 to H26

**For Sam.** This is the one planned stop (`DEVELOPMENT_PLAN_PART1.md` §0.6). Everything is committed
locally on the branch `full-hospital-expansion`: 31 commits, one or more for each phase.
**Nothing has been pushed, merged or tagged.**

Written 9 December 2026. `make ci` is green on the final tree: 568 Python tests, 48 UI tests,
lint, type check, licence headers.

Read section 1 first. It is the list of things that did not go as a recorded decision or the plan
said they would.

---

## 1. What contradicts a decision or the plan — read this first

### 1.1 Things the plan asked for that were not done

| # | What | Why | What closes it |
|---|---|---|---|
| A | **The FHIR guide's Shorthand has never been compiled** (H25: "the guide builds in CI") | Running SUSHI means downloading and running outside code, which was refused in this session. I did not work around it | `make ig`. Errors, if any, will be in `docs/fhir-ig/input/fsh/` |
| B | **Nothing was validated against compiled FHIR profiles** (H25) | Follows from A. Everything a two-week run writes *is* checked against the FHIR R4B models and against the guide's own definitions | Build the guide, load it into HAPI, validate a run |
| C | ~~Nothing was run against a live stack~~ — **mostly closed after this was written.** You brought the stack up; the smoke test passes, two-week runs complete against real HAPI, and the UI drives a run. It found three defects, all fixed: see "After H26" in `PROGRESS.md`. **Still not run:** agents attached against the stack | | A scripted client pointed at the stack |
| D | **No deployment to a cluster** (H26) | None was reachable | `helm install` — the chart lints and renders |
| E | ~~HAPI's database growth was not measured~~ — **measured since:** 42 MB after one two-week run, 75 MB after two. Not measured at four weeks | | A four-week run against the stack |
| F | **H18 changed the engine**, though its acceptance says the phase touches no file under `engine/` | The first real unit needed three things the chain format could not say: a step only for some patients, a unit only for some patients, and waiting for an earlier request. Added as general features, committed apart from the content, with fixture tests that use invented names | Nothing to close. H19–H24 added content without the engine learning a unit's name; the neutrality test covers `engine/`, `services/` and `shared/` |
| G | **The JetStream experiment was not run** (H4, Choice 6: "experiment before deciding") | Your instruction (§0.45). Decided by assumption: the clock does not wait on JetStream's unacknowledged count | Run the experiment in `findings/H4-jetstream-in-flight-reporter.md` if the decision matters |
| H | **OpenTelemetry health export is not built** (H16, Choice 7 c) | Trace ids are accepted and recorded; the simulator's health is served by the observer face instead | A later piece of work |
| I | **A person's knowledge is derived, not stored** (H24 task) | Since H20 a person knows first-hand the truth of what their own unit's catalogue covers. Storing it per person would make every fact a change to the person, and so a write to the record | Stored knowledge, if stale knowledge is wanted |

### 1.2 Things built differently from a recorded decision

| # | Decision | What was built instead | Why |
|---|---|---|---|
| J | `DECISIONS.md` §7: the world is modules that talk through events, not direct calls | **One class, `World`**, with the seven concerns as sections of it (H9–H12) | The concerns share one truth store and one dispatch loop; events between them would have been indirection with no second listener. The plug-in seams are where behaviour varies, and those are real |
| K | `FHIR_COVERAGE.md` §1: rosters as Schedule and Slot | **Rosters as `PractitionerRole`** with a unit and available hours (H13) | It says who works where and when, which is what the decision asks for, in a tenth of the resources |
| L | "The record is always in HAPI" | **A run with no agents need not write to HAPI** (`WARDSIM_RECORD_SERVER=none`): the record then lives in the run bundle (H1) | A baseline run of four weeks should not need a FHIR server |
| M | `ARCHITECTURE.md` §11: a replay reproduces the run exactly | **A replay reproduces the world log exactly** — truth, record, agent writes, timers, messages — and not the entries about real time (H17) | A replay has no agent to wait for; holds and leases cannot be the same and need not be |

### 1.3 A defect found and fixed on the way

**`GET /api/events` leaked the truth.** It is open to any caller and returned the whole run log,
truth included, from H6 until H22. It now returns observable entries only; the whole log is on
the observer face. A test holds it.

**Three more, found by the first run against the live stack** (after this document was first
written; fixed, each with a test): the opening write to HAPI was refused because it referred to
resources in a transaction not yet committed; a run that could not be created left the engine
stuck in `SEEDING`; and the observer's measures of a finished run counted only the end of it.
The first of these is exactly what assuming HAPI would behave had left untested.

### 1.4 Things you may not expect

- **The emergency department is quicker than the national figures.** With no agents and the
  `plain` behaviour, a patient sent home spends a median of about 2.5 hours there; with
  `human-limits`, about 3. The register's comparison figures are longer. **Nothing was fitted**:
  step durations are assumptions chosen to be plausible, and tuning inputs until outcomes match
  would make the judge's comparison circular. Known reasons for the gap: the wards behind the
  department are stand-ins that never fill, so nobody boards for long; and the assumed durations
  may simply be short.
- **"A 200-bed hospital" has no beds.** Only the emergency department is modelled. Every other
  service is a declared stand-in that answers after a drawn time.
- **Memory grows with the length of a run** — 1.8 GB at four simulated weeks — because nothing is
  ever removed from the truth store. Four weeks is the plan's upper bound and it fits; longer
  would need finished cases to be retired.
- **The UI is an operator's console now.** The operating-room views were deleted, not ported, as
  decision 3 said. It builds and its tests pass; nobody has watched it drive a run.
- **I removed the `wardsim-scenario` skill** under `.claude/skills/` along with the scenario
  packs, since it authored packs nothing can run. It is at the tag `v0.5.0`.

---

## 2. How to run it

**Without the stack** — the command line runs content directly:

```bash
make install
```

```bash
uv run wardsim content check community-200 community-adults plain
```

```bash
uv run python scripts/soak.py --days 2
```

**The stack** (not exercised in this build — see 1.1 C):

```bash
make compose-up
```

Then one command to start a run:

```bash
curl -X POST http://localhost:8000/api/sim/runs -H 'Content-Type: application/json' -d '{"manifest": "ed-two-weeks"}' && curl -X POST http://localhost:8000/api/sim/start
```

Or choose a run manifest in the UI at `http://localhost:8088`, press **Create run**, then
**Start**. `bash deploy/compose/smoke-test.sh` checks the stack end to end.

To start a run in a hospital that is already busy, make the warm-up snapshot once
(`uv run wardsim run warmup community-200-warm-up`) and use the manifest `ed-four-weeks`.

**For an agent builder:** [`docs/fhir-ig/input/pagecontent/index.md`](../../fhir-ig/input/pagecontent/index.md).

---

## 3. What was built, phase by phase

Each phase's full record — what was built, every acceptance check, what was not done — is its
section of [`PROGRESS.md`](../PROGRESS.md).

| Phase | What | Acceptance | Commit |
|---|---|---|---|
| H0 | Groundwork: design documents, layout, tooling, research scripts | Pass | `78011b7`, `01c0aeb` |
| H1 | Three early checks: HAPI batch writes, gateway capture, the step vocabulary | Pass; findings in `findings/` | `ea66c02` |
| H2 | The kernel clock: hold, jump, leases, tail, maximum hold, timers | Pass | `3611a48` |
| H3 | The control face: work in flight, timers, clock reading, operator lifecycle | Pass | `a15e7ed` |
| H4 | JetStream on; in-flight probes | **Decided by assumption** (1.1 G) | `1697e76` |
| H5 | Named random draws; the truth store with one door | Pass | `60ec2ea` |
| H6 | Recorder, run bundle, snapshots, determinism | Pass | `9def4a1` |
| H7 | Ten plug-in interfaces, registry, defaults, contract tests | Pass | `3494e61` |
| H8 | Content framework: packages, vocabularies, chains, the run manifest | Pass; BPMN not opened in a viewer | `da193ad` |
| H9–H12 | The world: work, facility, people, patients and demand | Pass; one class, not modules (1.2 J) | `563ca98` |
| H13 | Truth into record: documentation, the record view, one batch per instant | Pass; throughput against HAPI not measured | `0ba5876` |
| H14 | Event stream: CloudEvents, subjects, the wall | Pass; JetStream catch-up test written, not run | `ddc1460` |
| H15 | The FHIR gateway: change capture, refusals, the first triggers | Pass against a fake FHIR server; not against HAPI | `7901965` |
| H16 | Observer face and neutral measures | Pass; OpenTelemetry export not built (1.1 H) | `b1b4a26` |
| H17 | Replay | Pass, for the world log (1.2 M) | `ae17be5` |
| H18 | First content: an emergency department as packages; a second hospital that extends it | Pass for the content commit; the engine changed first (1.1 F) | `7cbac5f`, `487dc00`, `2fd71a6`, `a1dadc7` |
| H19 | Starting full: warm-up, snapshots, compatibility | Pass; "bed occupancy" read as treatment-space occupancy | `2c005ab` |
| H20 | Talking to a simulated person | Pass | `2eb76c0` |
| H21 | Consequences of delay, level A+ | Pass | `3a68528` |
| H22 | The v0.5 engine retired | Pass; UI not checked live (1.1 C) | `86908df` |
| H23 | Human limits in staff behaviour | Pass | `512b3dc` |
| H24 | A record that lags the world | Pass; knowledge derived, not stored (1.1 I) | `34e9abd` |
| H25 | The FHIR guide and the agent documentation | **Two items not met** (1.1 A, B) | `d8eeb77` |
| H26 | Deployment, scripted-agent test, soak, licence audit, release preparation | Live-stack items left for you (1.1 C, D, E) | `97b234a` and the commit after it |

**The branch:** about 450 files changed against `main`; about 39,000 lines added and 23,000 removed,
most of the removals being the v0.5 engine.

---

## 4. Not done, stubbed, or needing you

**Needs you**

1. `make ig`, and fix whatever SUSHI reports (1.1 A).
2. `make compose-up`, the smoke test, and a run driven from the UI (1.1 C).
3. A cluster deployment, if you want one checked (1.1 D).
4. ~~Confirm before any derived research table is published~~ — **settled:** the tables were
   committed by mistake (against `DECISIONS.md` §14.5) and have been removed from the branch and
   from its history. They are under `working/` on this machine only. The figures the model uses
   are still quoted in the parameter register, the findings and the content packages. A local
   branch `backup/full-hospital-pre-rewrite` holds the old history and must not be pushed.
5. The decisions in 1.2 — say if any should be reversed.

**Stubbed, or simpler than it will need to be**

- Every service but emergency care is a stand-in: laboratory, imaging, transport, inpatient and
  critical-care beds and stays.
- A check and a sign-off are answered by a person but change nothing in the world.
- Interruptions are a background rate; a message does not interrupt the step in hand.
- The record lags by delay only. A wrong record, unrecorded facts and local practice are later
  work; the plug-in has room for them.
- The identity provider is a container wired to nothing. Identities are a table of bearer tokens.
- The capability statement served is HAPI's own; it does not list what the gateway refuses.
- An extension package replaces a whole unit definition; it cannot change one line of one.
- The ordering rule knows a patient's acuity before triage has found it.
- A wait's hours start again between waiting for triage and waiting for a bay.
- Seasonal variation is not loaded.

**Numbers that are assumptions** — every one is marked *Assumed* in its package and in the
register: arrivals a day, treatment spaces and staffing, every step duration, test-ordering
shares, the curve of leaving against the wait, how often staff look for work, what an
interruption costs, how much of the record lags and by how long.

**Written and never run**

- The JetStream catch-up test and the gateway against real HAPI (marked `integration`).
- The FHIR guide job in CI (`continue-on-error` until the guide has compiled once).
- The Helm chart on a cluster; compose with the `identity` profile.

---

## 5. Waiting for your word

Nothing leaves the machine until you say so.

| Step | Command | Note |
|---|---|---|
| Push the branch | `git push -u origin full-hospital-expansion` | Changes under `.github/workflows/` need the `gh` token to have the `workflow` scope. The repository is public: a push publishes the branch |
| Merge to `main` | `git checkout main && git merge --no-ff full-hospital-expansion` | One merge, as the plan says |
| Tag | `git tag v0.6.0` | `CHANGELOG.md` is written; every package and the chart are at 0.6.0 |

---

## 6. The full list of assumptions

Every answer taken on your behalf, in the order taken. The last column says where one goes
against, or qualifies, a recorded decision. The same list is kept in
[`ASSUMPTIONS.md`](../../ASSUMPTIONS.md), and each is in [`DECISIONS.md`](../../DECISIONS.md) §19 with an
**[A]** mark.

| # | Date | Phase | The question | The answer taken | Why | What changes if it is wrong | Against a decision? |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-09 | H0 | Which of the research project's ten scripts come into the repository? | The four that derive a table from raw data. The register, dictionary and journey assemblers and the two quote re-checkers stay in the research project | Decision 5 brings in the analysis scripts so derived tables stay reproducible. The other six assemble editorial files from that project's own folders and a harness that is not here | Bring them in with their harness and input folders | No |
| 2 | 2026-12-09 | H0 | Where do run manifests live? | `content/runs/` | The plan says only "a `runs/` directory". Keeping manifests with the content they name keeps one mounted tree; run *bundles* (output) are elsewhere | Move the directory; nothing else depends on it yet | No |
| 3 | 2026-12-09 | H0 | What value does the new register row `lwbs_wait_curve` take? | No chance of leaving in the first 30 minutes; then 2% an hour at 1 h rising linearly to 10% an hour at 4 h; scaled by 0 for triage levels 1–2, 0.5 for level 3, 1.0 for levels 4–5. Marked Assumed, no source | H21 needs an input and the register had only its outcome (`lwbs_rate`). No research pass was possible inside the build | Replace the row's value after a research pass. It is data, not code | No |
| 4 | 2026-12-09 | H0 | How do the research scripts get their dependencies without burdening CI? | A `research` dependency group (numpy, pandas), not installed by default | They are run rarely and by hand; CI only lints and type-checks them | Add the group to the default install | No |
| 5 | 2026-12-09 | H0 | How is "writes only to `working/`" enforced? | Each script refuses an output path that is not under a directory named `working` | A convention would be broken by the first mistyped path | Relax the check | No |
| 6 | 2026-12-09 | H0 | How does the engine image get the new packages? | The engine service (`wardsim-sim`) declares the four engine packages as dependencies | The image installs that one package and its dependencies; this also matches H3, where the same service hosts either engine | Give the new engine its own service and image | No |
| 7 | 2026-12-09 | H1 | Should a no-agent run have to write to HAPI at all? | Recorded as an option behind a setting for H13 and H19, **default: write to HAPI**. With it on, a no-agent run keeps the record in the engine and the run log only, and the record is loaded into HAPI when first needed | HAPI is 40–80 minutes of a four-week no-agent run and nobody reads FHIR during it. The decision that agents never see a lagging record is untouched, because there are no agents | Drop the setting; nothing else depends on it | No — but it qualifies "the record is always in HAPI", so it is flagged for the review |
| 8 | 2026-12-09 | H1 | What happens to a person held in a case when their shift ends? | The hold keeps them until it is released; the time past the end of the shift is recorded | Simplest behaviour that is true to life (overruns happen). Relief at a step boundary is a refinement of holds, not a new mechanism | Add relief by role at step boundaries | No |
| 9 | 2026-12-09 | H1 | How does the gateway tell "nothing changed" from a change? | If the version HAPI reports equals the version the engine's record view already holds, nothing changed | Needs no clock comparison and no extra read; the record view knows every version | Compare timestamps instead | No |
| 10 | 2026-12-09 | H1 | What does the gateway do with a write form not on the tested list? | Refuses it | A form is only safe once it is known to be captured | Forward unknown forms unreported | No |
| 11 | 2026-12-09 | H2 | If nothing is in flight when an instant is published, the clock jumps at once. How does an agent ever get to report "work started"? | Publishing something agents can observe starts one tail, exactly as the last lease ending does. It is a setting (`tail_after_publish`), on by default, off for runs with no agents | The decided rule "jump when nothing is in flight" taken literally leaves a race the agent always loses. A tail is the mechanism already decided for the same purpose | Turn the setting off and rely on a reporter such as the event stream's unacknowledged count (H4) | No — it extends §3's tail to a second trigger; flagged for the review |
| 12 | 2026-12-09 | H2 | After the maximum hold fires, what if the same work is reported again at once? | The clock moves on by at least one simulated instant before it will hold again | Otherwise a reporter that keeps renewing freezes the run a second time and the maximum hold protects nothing | Let it hold again immediately | No |
| 13 | 2026-12-09 | H2 | How is a future event stored so a snapshot can hold it? | As data: a kind and a payload, run by a handler registered under that kind. A plain callback remains for the kernel and tests and is marked transient | Choice 1 says callbacks with explicit state so snapshots work; a stored function cannot be serialised | None expected; H6 builds on it | No |
| 14 | 2026-12-09 | H2 | What unit is simulated time? | Seconds, as a float, since the start of the run. The calendar date comes from the run's start date | The v0.5 clock already counts this way; the start date is a property of the run, not the clock | Change the unit in one place | No |
| 15 | 2026-12-09 | H3 | Where does the code that hosts the new engine as a service live? | A fifth package, `services/sim-engine/wardsim_engine/`, beside `wardsim_sim`. The four `engine/*` packages stay libraries | The host must survive H22, which deletes `wardsim_sim`; service wiring belongs under `services/` | Move it; nothing else imports it | No |
| 16 | 2026-12-09 | H3 | Who is the caller when no identities are configured? | Everyone is the operator, named `anonymous`. Identities come from `WARDSIM_IDENTITIES` (a token table with roles operator, agent, observer); the older single `WARDSIM_API_TOKEN` is an operator | The existing UI and tests call the control endpoints with no token and must keep working. Decision 4 defers the depth of access control and asks only that an identity is presented and recorded | Require a token always | No |
| 17 | 2026-12-09 | H3 | What do the v0.5 control calls mean to the new engine? | `start` with no run creates a default run first; `set_factor` sets the quiet speed (zero means jump); `select_scenario` and `step` answer "not supported" | Keeps the UI's run controls working against either engine without giving anyone a way to step the clock | Refuse them all | No |
| 18 | 2026-12-09 | H3 | What path reads the clock, given `GET /api/sim/clock` already exists with the v0.5 shape? | `GET /api/sim/clock/reading` for the control-face reading (simulated time, holding, leases in flight). The old path still answers, with the new fields added | Changing the old path's shape would break the UI | Fold them together in H22 | No |
| 19 | 2026-12-09 | H3 | May work be reported before a run has started? | Yes, once the run has been created | An agent may already be mid-thought when the operator starts the run; the lease then holds the clock from the first instant | Refuse until the run is running | No |
| 20 | 2026-12-09 | H4 | Should JetStream's unacknowledged count hold the clock (Choice 6)? | Not for now. The explicit work-started and work-finished calls are the way work is reported. The clock has a general probe hook a bus-based reporter could use later | Sam asked on 9 December to assume infrastructure behaves and get on with building, so the experiment was not run. The documentation suggests the acknowledgement route moves the explicit calls rather than removing them | Write one probe and one test; nothing else changes | No — Choice 6 said "experiment before deciding"; it was decided without the experiment, at Sam's direction |
| 21 | 2026-12-09 | H5 | How is a named draw turned into a stream? | The run seed plus a SHA-256 digest of the key, fed to numpy's seed sequence. Each call gives a generator at the start of that name's stream | Stable across processes and Python versions (Python's own string hash is not), and independent between names | Change the derivation in one function; recorded runs would no longer replay | No |
| 22 | 2026-12-09 | H5 | How is direct mutation of a stored object prevented? | Entities are frozen dataclasses; an update stores a changed copy | Turns a silent bug into an immediate error, and makes before-and-after states free | Use mutable objects with a copy at the door | No |
| 23 | 2026-12-09 | H5 | What may an entity field hold? | Plain data only: strings, numbers, booleans, none, string enumerations, and tuples or dictionaries of those | It is what makes explicit serialisation one generic routine rather than one per type | Add custom serialisers per type | No |
| 24 | 2026-12-09 | H6 | "Migrate `persistence.py` down to `RunRow`" — but the v0.5 engine still runs until H22 and needs its tables | The new engine has its own run list (`hospital_runs`, one table, no log). The v0.5 tables are left alone and removed with it in H22 | Decision 1: parallel build, v0.5 keeps working throughout | Share one table | No |
| 25 | 2026-12-09 | H6 | Is Parquet required for a bundle to be complete? | No. NDJSON is the log; Parquet is written beside it when pyarrow is installed. pyarrow is a development dependency, not a runtime one. DuckDB is not adopted until something queries a bundle | Keeps the engine image small and the bundle readable with nothing but a text editor | Make pyarrow a runtime dependency | No |
| 26 | 2026-12-09 | H6 | Which entries may differ between two runs of one manifest? | Wall-clock time on every entry, and clock entries that depend on real time or on who is attached (leases, holds, state changes), which are marked `wallDependent`. Everything else must be identical | Determinism is about the world, and those entries are about the outside | Drop them from the log | No |
| 27 | 2026-12-09 | H6 | What visibility does a truth change have? | Internal, always. Agents see the record, never the truth; what reaches them is decided when the record is written (H13) | Design rule 3 and the strict wall of DECISIONS §8 | None | No |
| 28 | 2026-12-09 | H6 | Where are run bundles written? | `working/runs/<run id>/`, or `WARDSIM_RUNS_DIR` | `working/` is already ignored by git; deployment gives it a volume in H26 | Change the default | No |
| 29 | 2026-12-09 | H7 | How does a content package's own code join the registry? | By naming a registration function as `module:function`, which is handed the registry. Installed Python packages use the `wardsim.plugins` entry-point group, which does the same | Content is a mounted directory, not an installed package, so entry points alone cannot reach it | Require packages to be installed | No |
| 30 | 2026-12-09 | H7 | What does the default staff rule do with the ordering rule a unit names? | It supplies the simplest few itself: first come, urgency first, schedule order, and urgency then schedule order | A unit names a rule from a vocabulary and something must supply it before a behaviour package exists | Move the named rules into a separate registry | No |
| 31 | 2026-12-09 | H8 | Where do the named points for shared measures live? | In a fourth shared vocabulary, `points`, beside services, needs and roles | §5.2 says the vocabularies carry the named points; a list of their own keeps each vocabulary one kind of thing | Fold them into the services vocabulary | No |
| 32 | 2026-12-09 | H8 | How does a chain use a duration that belongs to the patient, not the hospital? | The population draws it as a need of type `duration`; the chain says `need:<code>`. A hospital parameter is `param:<name>` | DECISIONS §16.20 makes case duration a population input. This keeps it on the patient, where a snapshot carries it | Let hospital parameters be keyed by a need instead | No |
| 33 | 2026-12-09 | H8 | Which parameter kinds exist, and who may carry each? | Hospital: step duration, stand-in time, travel time, deadline, hours, event rate. Population: rate curve, volume, share, clinical duration, hazard curve. Behaviour: response delay, interruption rate, divergence rate, charting frequency, setting | §5.3 gives the principle and a first list; these are the kinds the fixtures and the first real content need | Add or move a kind in one table | No |
| 34 | 2026-12-09 | H8 | What form do content files take? | YAML with snake_case keys; unknown keys are an error | Content is written by hand, and a typo should fail loudly. The camelCase convention of ARCHITECTURE §17 is for API payloads | Switch to camelCase with aliases | No |
| 35 | 2026-12-09 | H8 | Must a hospital's own chains have their requested services covered too? | Yes: a service a chain asks for must be offered or declared as a stand-in by the same hospital | Otherwise a request would go nowhere at run time | Check only the population's requirements | No |
| 36 | 2026-12-09 | H9–H12 | Is the world seven modules that talk through events, or one? | One `World` class with a section per capability. All state is in the truth store and all scheduling is by events, but the sections call each other directly | Speed of building, and a much smaller surface to get wrong. The separation that matters for snapshots and determinism — state in the store, events as data — is kept | Split it into modules along the section lines; no behaviour changes | **Yes — DECISIONS §7 [D] "modules talk through events, not direct calls". Flagged for the review** |
| 37 | 2026-12-09 | H9 | When does someone take on a step? | Only when everything the step needs is there at once: every role, the place and the equipment. A step never holds half a team while waiting for the rest | Prevents two multi-person steps each holding part of the other's team for ever | Let steps be taken on and queue behind a person's other work (H23 does this for human limits) | No |
| 38 | 2026-12-09 | H12 | Who moves a patient from one service to the next? | The journey. A chain's "asks for" is for services the work itself needs. A unit definition says when one chain covers several services of a journey | Otherwise a hospital that divides the work differently would deliver a service twice or not at all | Let chains drive and drop the journey's sequence | No |
| 39 | 2026-12-09 | H12 | Which unit answers when several offer the same service? | The one with the fewest active cases; ties by id | The architecture says they share the demand through placement; this is the simplest sharing rule | Make it a staff rule | No |
| 40 | 2026-12-09 | H11 | How does acuity become an ordering? | The needs vocabulary lists a need's values most urgent first; that order is the urgency | The engine must not know any scale; the order of a list in content is general | Give each value an explicit rank in the vocabulary | No |
| 41 | 2026-12-09 | H11 | Where does per-person variation come from? | A behaviour setting `person-variation` (the spread of a lognormal). Absent, everyone is alike | No number in code; DECISIONS §5 calls the variation an assumption | Give it a register row | No |
| 42 | 2026-12-09 | H13 | Where does the code that turns truth into record live? | A fifth library, `engine/wardsim_record` | The world must know nothing about FHIR (ARCHITECTURE §4), and the kernel nothing about hospitals | Fold it into the plug-ins package | No |
| 43 | 2026-12-09 | H13 | What does the engine itself map to FHIR, and what does content? | The engine maps what is the same for every unit: the site, units, places, people, patients, equipment and services offered. Everything a step writes is a template in content | ARCHITECTURE §9: "the engine has no per-unit FHIR mapping" | Move the general mapping into content too | No |
| 44 | 2026-12-09 | H13 | How are rosters put in the record? | As each person's PractitionerRole with available hours from their shift, and `active: false` while absent — not as a Schedule and Slots per person | Tens of thousands fewer resources for a four-week run, and the same information | Add Schedule and Slot resources per person | **Partly — DECISIONS §4 [D] "staff rosters are in the record" is met, in a simpler form than FHIR_COVERAGE §1 proposed. Flagged for the review** |
| 45 | 2026-12-09 | H13 | How is a place's content-defined state (clean, dirty) recorded? | As an extension on the Location, beside the standard occupied/unoccupied status | The standard bed-status codes cover some states, but which state maps to which code is the hospital's knowledge, not the engine's | Let content map states to standard codes | No |
| 46 | 2026-12-09 | H13 | What do our own codes look like? | Under `http://wardsim.dev/fhir/`, as v0.5 already used | One namespace, already in `docs/FHIR.md` | Rename in one module | No |
| 47 | 2026-12-09 | H14 | Use the `cloudevents` Python package? | No. The envelope is modelled directly as a contract | It is a dozen attributes; one dependency fewer, and it stays beside the other contracts with a JSON Schema | Adopt the package behind the same model | No |
| 48 | 2026-12-09 | H14 | What are the subjects on the bus? | `wardsim.event.record.<ResourceType>.<created or updated>.<unit>` and `wardsim.event.timer.<topic>`; `_` where a resource belongs to no one unit | Lets an agent system subscribe by type, by kind of change and by unit with ordinary wildcards | Change the builders in the contract module | No |
| 49 | 2026-12-09 | H14 | What happens to the v0.5 event contract and its users? | Left as they are for the v0.5 engine; the new envelope is added beside it. H22 removes the old one | Decision 1: parallel build | Replace it now and break v0.5 | No |
| 50 | 2026-12-09 | H14 | Is a timer firing observable? | Yes: it is recorded as an observable entry and published to its topic | The requester has to receive it, and everything agents receive goes through the one wall test | Publish timers outside the log | No |
| 51 | 2026-12-09 | H15 | What does an agent's Task have to say to have an effect? | Its code names a service from the service vocabulary (`http://wardsim.dev/fhir/CodeSystem/service`), and it is for a patient or focused on a place. That starts the service's work exactly as a request from inside the hospital would | Reuses the whole of the work machinery, so the Task really does join a queue and get worked by the people who would do it anyway | Add a catalogue of task codes separate from services | No |
| 52 | 2026-12-09 | H15 | What happens to a Task or message nothing can act on? | Stored, with no effect and no error | Decision 2: no domain validation; the world's consequences are the only feedback | Answer with a warning | No |
| 53 | 2026-12-09 | H15 | How does the engine wait until its reaction is finished before answering the gateway? | The action runs as an event at the current instant, and the caller waits for that instant to settle — record batch written, events published | It is the same path everything else in the world takes, so there is one ordering to reason about | Answer earlier and let effects land later | No |
| 54 | 2026-12-09 | H15 | What if no engine answers the gateway? | It behaves as a plain proxy to the FHIR server | Keeps the v0.5 stack and the UI's FHIR browser working during the parallel build | Refuse writes when no engine is present | No |
| 55 | 2026-12-09 | H15 | Which administrative operations may be invoked with a write method? | Only `$validate` | It changes nothing. Anything else is refused until it has been looked at | Extend the allow-list | No |
| 56 | 2026-12-09 | H16 | Are measures kept as the run goes, or computed from the log? | Computed from the run log, on request and once at the end into the bundle | One source of truth; a judge can recompute any of them from the bundle; nothing in the engine has to keep counters | Keep running counters for speed on very long runs | No |
| 57 | 2026-12-09 | H16 | What statistics does a duration measure carry? | The number of values, mean, median, 90th percentile, minimum and maximum | Neutral summaries; anything finer is in the log | Add or drop a statistic in one function | No |
| 58 | 2026-12-09 | H16 | How far is OpenTelemetry adopted in this phase? | Trace IDs are accepted and recorded (Choice 7 b). The simulator's health is served by the observer face; it is **not** exported through OpenTelemetry (Choice 7 c) | Avoids a new SDK dependency and a collector nobody has asked for yet; the health figures exist and an exporter can read them | Wire an OpenTelemetry exporter to the health figures | **Partly — Choice 7 [D] decided (b) and (c); (c) is not built. Flagged for the review** |
| 59 | 2026-12-09 | H17 | What must be identical between a run and its replay? | The world log: truth changes, record changes, agent writes, timers, disruptions and messages, in order, with their simulated times. Entries about real time (holds, leases, the run's lifecycle) and agent reads are left out | A replay has no agents to wait for, so it cannot have the same holds — and should not, or it would take as long | Compare the full log and have the replay imitate the holds | No — it defines "reproduce the run exactly" (ARCHITECTURE §11) as exactness of the world |
| 60 | 2026-12-09 | H17 | How is a logged action put back at the right moment? | When the replay's own world log has reached exactly the length the original's had when the action arrived | It is exact, needs no timestamps finer than the instant, and fails safe: if the logs diverge first, the action is never applied and the divergence is reported | Schedule actions by simulated time alone | No |
| 61 | 2026-12-09 | H17 | Where is a replay written? | As a new run bundle of its own, in the runs directory given | The original is never touched, and the replay can itself be inspected and compared | Replay in memory only | No |
| 62 | 2026-12-09 | H18 | How many patients arrive a day? | 110 adult arrivals a day, stated in the population package as its catchment | The register holds shares and no level; 40,000 visits a year suits a 200-bed community hospital | A different size of hospital needs a different population package or an override |  |
| 63 | 2026-12-09 | H18 | How are patients other than the seven conditions represented? | Five background journeys, one per triage level, with the admission share computed for each level | Keeps the strongest fact in the data: admission rises with acuity | Finer background groups if a later unit needs them |  |
| 64 | 2026-12-09 | H18 | Where does a patient's willingness to wait live? | In the population, as a need drawn at arrival (`wait-tolerance`), standing in for the register's curve | It is the patient's behaviour, not the hospital's or the staff's | H21 replaces it with the curve |  |
| 65 | 2026-12-09 | H18 | How is nursing time in a bay modelled? | Two steps: nursing care, which needs a nurse, and observation, which needs nobody | A nurse held for a whole stay made eight nurses serve eight patients | Nurse-to-patient assignment arrives with human limits (H23) |  |
| 66 | 2026-12-09 | H18 | What sizes and staffing does the reference emergency department have? | 24 bays, 2 triage rooms, 8/5 nurses, 3/2 physicians, twelve-hour shifts | Derived from the register's ratios at 110 a day; all marked Assumed | Any of them, by override |  |
| 67 | 2026-12-09 | H18 | Are step durations fitted so a run matches national length of stay? | No. They are plausible assumptions and the run is quicker than the national figures | Fitting inputs to outcomes would make the judge's comparison circular | If Sam wants calibration, it is a declared step with its own record | Qualifies plan H18 'set to whatever makes the totals plausible' |
| 68 | 2026-12-09 | H18 | The phase was to touch no engine file. Did it? | The content commit touches none. Three general engine features were added first, in separate commits | The chain format could not express conditional steps or a unit taking some patients | H19 tests whether a further unit needs none | **Yes — plan H18 acceptance, design rule 9** |
| 69 | 2026-12-09 | H18 | How does an extension change one line of a unit? | It replaces the whole unit definition file | Simple and unambiguous; merging inside a chain is not | A finer merge if repetition becomes a burden |  |
| 70 | 2026-12-09 | H19 | Where do named snapshots live? | In a directory, `working/snapshots` by default, one JSON file each; and a copy inside the bundle of every run that starts from one | A run's provenance must not depend on a file that can be deleted | A different store |  |
| 71 | 2026-12-09 | H19 | May a run from a snapshot have its own seed? | Yes. What was drawn before the snapshot stays; draws from then on use the run's seed | The plan says 'the same snapshot and seed give the same run', which implies the seed can vary |  |  |
| 72 | 2026-12-09 | H19 | When does a run from a snapshot start, in calendar time? | Exactly when the snapshot was taken; a manifest that says otherwise is refused | Any other choice would shift the hour-of-day and weekday phase silently |  |  |
| 73 | 2026-12-09 | H19 | What does `warm_up` inside a run manifest do? | Runs the warm-up first, with the run's own packages, overrides and seed, ending at the run's start | It is then the same thing as the separate command |  |  |
| 74 | 2026-12-09 | H19 | What is 'bed occupancy' while there are no beds? | Treatment-space occupancy in the emergency department | Wards are stand-ins in this plan | A ward unit would be content | Qualifies plan H19 acceptance |
| 75 | 2026-12-09 | H19 | Does a seed sent with a run request override the manifest's? | Yes | An operator runs one manifest under several seeds without editing it |  |  |
| 76 | 2026-12-09 | H19 | Does a warm-up write to the record server? | No; the run that starts from the snapshot sends the whole record when it begins | A warm-up must not need a server, and the server of the later run starts empty |  |  |
| 77 | 2026-12-09 | H20 | What are the declared purposes? | Four codes in our own code system: ask_availability, ask_fact, ask_check, ask_sign_off | The plan's fixed list; names already used by the plug-in default | More purposes are a code-system change |  |
| 78 | 2026-12-09 | H20 | What does a person know first-hand? | The truth of the things their unit's catalogue lets their role speak about, plus anything held on the person | They are standing there; it must not come from the record or the two could never differ | H24 gives the record its lag; H23 may make knowledge stale too |  |
| 79 | 2026-12-09 | H20 | How is free text understood? | Fixed phrasings with one-word placeholders, compared after lower-casing and trimming punctuation; nothing fuzzy | Deterministic and explainable; a model-backed plug-in can replace it |  |  |
| 80 | 2026-12-09 | H20 | What do a check and a sign-off do? | They are answered and recorded; they change nothing in the world yet | No chain in the content waits for one | A step requirement that a sign-off satisfies |  |
| 81 | 2026-12-09 | H20 | Does a reply pass through the documentation plug-in? | No. It is something said, and is in the record when it is given | A reply that the documentation plug-in could delay or garble would not be the person's answer |  |  |
| 82 | 2026-12-09 | H20 | Is the generated catalogue committed? | Yes, as CATALOGUE.md in each hospital package, with a test that it matches | An agent author can read it without running anything; it cannot go stale unnoticed |  |  |
| 83 | 2026-12-09 | H21 | How does a patient's chance of leaving reach a hospital's chain? | As a need of type hazard: the population supplies a curve, stored on the patient at arrival; the chain names the need on the step waited for | Keeps the packages separable: the hospital names no population parameter |  |  |
| 84 | 2026-12-09 | H21 | How often is a wait looked at? | Once for each whole hour waited, with the curve's value for that hour; the last value carries on | The plug-in's draw is named by patient, step and hour; simple and repeatable | A finer grid if leaving on the hour distorts something | Qualifies the register's 30-minute onset |
| 85 | 2026-12-09 | H21 | Which waits can end in leaving? | The wait for triage and the wait for a bay (or a fast-track chair); the hours start again at the second | People give up before triage as well as after; without it low-acuity patients waited for triage for ever | A wait that spans steps |  |
| 86 | 2026-12-09 | H21 | What is the hook for level B? | A consequence may carry a change to the patient's needs, which the world applies. The default never sets it | The smallest seam a clinical model would need; unused, so no clinical claim is made |  |  |
| 87 | 2026-12-09 | H21 | What sets the consequence level? | Which consequences plug-in the behaviour package binds. `plain` binds none, so the default: level A+ | The plan: the behaviour package sets only the level |  |  |
| 88 | 2026-12-09 | H21 | Which steps are time-critical in the emergency department? | Triage and the first assessment | The two intervals emergency departments report most; anything more needs steps the content does not have yet | Antibiotics, ECG and the like when those steps exist |  |
| 89 | 2026-12-09 | H22 | What happens to the scenario-authoring skill and the scenario packs? | Both removed; the tag v0.5.0 keeps them | A skill that writes packs nothing can run would mislead |  |  |
| 90 | 2026-12-09 | H22 | What does the UI offer in place of the scenario picker? | A run-manifest picker and a Create run button; Start is enabled once a run exists | The smallest thing that drives the new engine; decision 3 says do not port the OR views |  |  |
| 91 | 2026-12-09 | H22 | What may an unauthenticated read of recent events show? | Only observable entries — record changes and timers | It is open to any caller; the truth must stay behind the wall |  | **Fixes a leak present since H6** |
| 92 | 2026-12-09 | H22 | Is the v0.5 event envelope kept in the contracts? | No. Nothing kept uses it; the stream is CloudEvents | Two envelopes would invite the old one back |  |  |
| 93 | 2026-12-09 | H22 | Was the UI checked against a live run? | No. Built, linted and unit-tested only | §0.45: no standing up servers unless something fails | A manual check at review | **Yes — plan H22 acceptance** |
| 94 | 2026-12-09 | H23 | How do staff notice work under human limits? | Each person looks every board-check-interval, at a phase of their own fixed by their identity; work is seen at the first look after it became ready | Stateless and repeatable: the same situation gives the same choice, as the contract requires | Burstier attention, or looks triggered by events |  |
| 95 | 2026-12-09 | H23 | How often do staff look, and what does an interruption cost? | Every 10 minutes; one minute per interruption | No source in the register for either; both marked Assumed and overridable | A research pass |  |
| 96 | 2026-12-09 | H23 | How do interruptions act? | A Poisson number over the step's length at the role's hourly rate, each adding the cost; only steps content allows to be interrupted | The register's ruling: a background rate only | Messages and pages that interrupt |  |
| 97 | 2026-12-09 | H23 | How does a plug-in get its numbers? | The world hands every plug-in the run's parameters once (`configure`); names are the plug-in's, values the behaviour package's | Numbers live in data; a plug-in that hard-codes one cannot be overridden or traced |  |  |
| 98 | 2026-12-09 | H23 | How does the world know to come back when nobody took ready work? | It asks the staff rule when that person next looks and schedules a look then | Without it, work nobody had noticed would wait for some unrelated event |  |  |
| 99 | 2026-12-09 | H24 | What may be written late? | Changes to things already in the record. Anything new is written at once | A patient or member of staff missing from the record would leave references pointing at nothing | Late registration, if wanted, as its own kind of divergence |  |
| 100 | 2026-12-09 | H24 | Can late writes arrive out of order? | No. Writes about the same thing land in the order the events happened; a later one waits for an earlier one | Otherwise an old entry could overwrite a newer one and leave the record wrong for good — which is 'wrong record', not 'delay' |  |  |
| 101 | 2026-12-09 | H24 | How is 'what reaches a person before the record' modelled? | A person's first-hand knowledge is derived from the truth of what their unit's catalogue covers (H20); nothing is stored per person | They are standing there. Storing it would also make every fact a change to the person, and so a write to the record | Stored knowledge if stale knowledge is wanted | **Yes — plan H24 task 'fill in the knowledge part of a person'** |
| 102 | 2026-12-09 | H24 | Which staff go by the record? | Those with human limits, for a step that needs a place in a particular state. The simple rules do not consult the record | Ideal workers walk in and look; it is the realistic ones the board misleads | A setting to turn it off |  |
| 103 | 2026-12-09 | H24 | What are the lag's numbers? | 30% of changes, late by a median of 15 minutes | No source; both are settings, marked Assumed | A research pass |  |
| 104 | 2026-12-09 | H24 | What does the truth-against-record view compare? | For every place, piece of equipment, person and patient: the record as it would be if everything true were written, against the record as it is | It uses the same mapping that writes the record, so it cannot disagree with it by construction | Step documentation (encounters) is not compared |  |
| 105 | 2026-12-09 | H25 | Is SUSHI allowed by the open-source rule? | Yes: Apache-2.0 (checked on the npm registry, version 3.21.1) | The plan required the check before adopting it |  |  |
| 106 | 2026-12-09 | H25 | Was the guide built? | No. Running SUSHI was refused in this session as a download-and-run of outside code. The source is written, `make ig` is provided, and a consistency test stands in | Not worked around: the refusal is a deliberate guardrail | Sam runs `make ig` | **Yes — plan H25 acceptance: 'the guide builds in CI'** |
| 107 | 2026-12-09 | H25 | How is 'validates against its profile' met without the built guide? | Structurally, with the FHIR R4B models of fhir.resources, plus a check that only defined extensions and code systems are used | The strongest check available without a validator and the compiled package | HAPI or the HL7 validator against the built package | **Yes — plan H25 acceptance** |
| 108 | 2026-12-09 | H25 | Where does the scripted client apply the guide's examples? | At the point the gateway hands a stored write to the engine, with the clock in the test's hands | Deterministic and fast; the HTTP path is covered by the gateway's own tests | A live end-to-end run |  |
| 109 | 2026-12-09 | H25 | Where do code systems that belong to content live in the guide? | In a Shorthand file named for the content package, apart from the engine's | The engine names no kind of unit; the guide keeps the same line | Generated from content, if more packages arrive |  |
| 110 | 2026-12-09 | H26 | How is the four-week soak run without standing up the stack? | In one process, with the record in memory and a scripted client attached through the engine's own faces | §0.45: no standing up servers unless something fails | A soak against the stack measures HAPI's database too | **Yes — plan H26 acceptance: 'against it'** |
| 111 | 2026-12-09 | H26 | What is the optional identity provider? | Keycloak (Apache-2.0), under a compose profile and a Helm flag, wired to nothing | The plan asks for it present and unused | Any OpenID Connect provider |  |
| 112 | 2026-12-09 | H26 | How does content reach the engine in a cluster? | From a volume claim the operator names; with none, the copy in the image | A content directory is too large and too nested for a ConfigMap | An init container that fetches content |  |
| 113 | 2026-12-09 | H26 | What does the scripted client do? | Each round: reads staff, places and encounters; asks one nurse whether they are free; gives a waiting patient a free bay if the record shows one; sets its next timer | The smallest client that exercises read, act, wait and observe, with nothing clever in it |  |  |
| 114 | 2026-12-09 | after H26 | In what order are several transactions of one instant written to a FHIR server? | What is referred to first: resources are layered by their references to each other, layers go in sequence, and bundles within a layer side by side | HAPI refuses a resource whose target is in a transaction not yet committed. Found on the first live run | Turning referential integrity off in HAPI would allow side by side throughout | Qualifies H1 check 1's 'side by side' |
| 115 | 2026-12-09 | after H26 | What happens to the engine if a run cannot be created? | It returns to IDLE with nothing left behind; the run list marks the run FAILED | Left in SEEDING it refused every later request |  |  |
| 116 | 2026-12-09 | after H26 | Do the service images carry development tools? | No. Built with --no-dev and run from the image's own environment; pyarrow is a dependency of the engine service | A service must not need the network to start |  |  |
