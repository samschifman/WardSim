# Handoff: WardSim as a full hospital simulation

Written 8 December 2026 for a Claude Code session working in this repository. It carries over two days of design discussion between Sam and Claude that took place outside this repository.

**Updated 9 December 2026** to match `ARCHITECTURE.md` draft 5. Since this was first written, the development plan has been written, content has been organised into packages (`DECISIONS.md` §15), and that design has been reviewed and revised (`DECISIONS.md` §16). Sections 1, 2, 5, 6, 7 and 8 below reflect that.

## 1. What is happening

WardSim is being extended from a scripted operating-room simulator into a simulation of a whole hospital that multiple AI agents can be run against. The design is agreed in outline. Nothing has been built. The development plan is written (`DEVELOPMENT_PLAN_PART1.md`, phases H0–H26); **the next job is to build against it** (section 5).

Today's code is version 0.5.1 on `main`. The `v0.5.0` tag preserves the current version, and Sam has agreed the new version may break existing scenario packs and tool names.

## 2. What is in this folder

| File | What it is | How to treat it |
|---|---|---|
| `ARCHITECTURE.md` | Draft 5 of the new architecture: what the simulator consists of and how it functions. Drafts 4 and 5 organised content into hospital, population and behaviour packages bound by a run manifest (7.2, 11) | The working architecture. Much of sections 5 to 15 is Claude's proposal that Sam has not reviewed line by line. Lines marked **Decided** are Sam's. The "Changed since" lists at the top say what each draft altered |
| `DEVELOPMENT_PLAN_PART1.md` | The build order, phases H0–H26, and what happens to the v0.5 code. §0 says how the plan is worked; §5 is the content-package design with the assignment of all 82 register rows | What to build next, and in what order |
| `DECISIONS.md` | Every decision from the discussion, each marked by who made it. §14 covers the plan, §15 content packages, §16 the changes made after the review of that design | The authority when anything is unclear. Read the status marks. Everything in §16 is **[P]** |
| `FHIR_COVERAGE.md` | How each agent interaction maps to a FHIR resource, and what HAPI already supplies | Reference |
| `PLAN_NOTES.md` | Build order, early checks, and what happens to each part of today's code | Raw material for the plan; superseded by `DEVELOPMENT_PLAN_PART1.md` where they differ |
| `research/parameter-register.csv` | 82 parameters with values, ranges, sources, and confidence | The numbers the simulator runs on. **A register row is a measured quantity, not a model parameter:** each has a role (input, stand-in input, comparison figure, not modelled), and only the first two are ever loaded. See `DEVELOPMENT_PLAN_PART1.md` §5.3; phase H0 writes the roles out as `research/register-roles.csv` |
| `research/parameter-dictionary.csv` | A definition and needed form for each parameter | Reference |
| `working/research/tables/` (not committed) | Derived tables: arrival curves, triage shares, length-of-stay fits, and others. Written there by the scripts in `research/analysis/` | Inputs for content, by way of the parameter register |
| `research/findings/` | New research entries, including the nine patient journeys (`G/`) | Inputs for content |
| `research/prior-art/` | Notes on related simulators, and a synthesis | Background |
| `research/RESEARCH_REPORT.md`, `datasets.md`, `independent-check.md` | What the research found, what data exists, how it was checked | Background |

The existing `docs/ARCHITECTURE.md` and `docs/DEVELOPMENT_PLAN.md` still describe the code as it stands. Do not overwrite them yet.

Not copied here: the raw downloaded data files and the analysis scripts that produced the tables. They are in Sam's separate Agentic-Healthcare project folder (`research/pass2/tables/_inputs/` and `research/pass2/analysis/`). Bringing the scripts in properly, with licence headers and lint, is phase H0 of the plan.

## 3. Status marks

`DECISIONS.md` and `PLAN_NOTES.md` mark every line:

- **[D]** Decided by Sam. Do not reopen without a reason.
- **[P]** Proposed by Claude; Sam did not object but did not explicitly confirm. Check with him before building on it heavily.
- **[A]** A working assumption put to Sam as "unless you object".
- **[O]** Open.
- **[F]** Wanted in future; the design must not block it.

## 4. The rules that are fixed

The nine design rules are in `ARCHITECTURE.md` section 2. The ones most easily broken while building:

- **The simulator does not judge.** It records counts, times, and durations. No scores, no "good" or "bad", no comparison against targets for evaluation.
- **No model inside the simulator.**
- **The engine names no kind of unit or service.** An emergency department is content, described in a unit definition. Content packs may carry their own code; the engine may not know about them.
- **Problems come from causes.** No drawn delays for anything agents are meant to address.
- **Truth and record are separate.** Agents see only the record and what simulated people tell them.
- **Agents act through FHIR.** Every variation from standard FHIR is documented.

Three consequences of the package design that are just as easy to break (`ARCHITECTURE.md` 7.2):

- **A chain never draws a clinical fact.** It branches on a patient need the population drew, named in the shared needs vocabulary. An engine field named for one unit's decision is a breach of the rule above.
- **Comparison figures are never loaded.** Length of stay in the emergency department, the rate of leaving without being seen, occupancy: a run produces these, and the judge compares them.
- **Loading never invents a stand-in.** A hospital package declares its own, each with its drawn time.

## 5. The development plan

**Done:** `docs/history/plans/DEVELOPMENT_PLAN_PART1.md` exists. Work proceeds from phase H0, following its §0. The brief it was written to is kept below for the record.

- **Style:** follow the existing `docs/DEVELOPMENT_PLAN.md`: small single-deliverable phases, each with a Goal, Tasks, Acceptance, the risk it retires, what it depends on, and a rough size.
- **Before writing,** read the code the plan will change, not just its structure: `services/sim-engine/wardsim_sim/` (especially `clock.py`, `engine.py`, `scenario_runner.py`, `effects.py`, `builtin_handlers.py`, `metrics_computer.py`, `persistence.py`), `services/api/`, `shared/`, the tests, and the CI setup. `PLAN_NOTES.md` section 4 is Claude's reading of what happens to each part, made from a skim; correct it where the code says otherwise.
- **Put the early checks near the front** (`PLAN_NOTES.md` section 3): HAPI batch-write speed, the gateway's handling of awkward FHIR writes, an operating-room unit definition on paper to test the step vocabulary, and JetStream acknowledgements as a reporter of work in flight.
- **Order:** groundwork first, then an emergency department as the first content, then outward. Sam has said the order beyond that does not need deciding yet.
- **Keep order and migration out of the architecture document.** Sam was clear that it describes what is built and how it functions. Order belongs in the plan.
- **Do not change code until Sam has agreed the plan.** Running read-only checks and experiments is fine. *(Now governed by `DEVELOPMENT_PLAN_PART1.md` §0.)*

## 6. How Sam wants to work

Set out by Sam on 8 and 9 December (`DECISIONS.md` §14.9–§14.11 and §17; `DEVELOPMENT_PLAN_PART1.md` §0 is the full version). They replace the earlier "ask questions as you go" guidance for build work.

- **One review, at the end.** Build H0 to H26 straight through and hand over one change set. No review after a phase or at a milestone, and no "shall I continue?".
- **Commit locally, never push.** One branch, `full-hospital-expansion`, with a local checkpoint commit per phase. Never push, merge to `main` or tag without his explicit approval.
- **Assume and log.** When a question comes up, take the most defensible answer, record it in `DECISIONS.md` with an **[A]** mark and in `ASSUMPTIONS.md`, and carry on.
- **Take the fallback.** If an early check finds against a recorded decision, take the fallback the phase names, log it prominently, and carry on. Stop only for something unsafe or irreversible, or when no workable path exists.
- **Resume without asking.** A session starting mid-plan reads `PROGRESS.md` and `git log` and continues from the first phase not done.
- When he asks for options, give several, with a recommendation.
- Keep a clear line between what he has decided and what you are proposing.

## 7. Still open

1. Sam's review of the rest of `ARCHITECTURE.md` beyond the choices he has confirmed — now including the package design: `DECISIONS.md` §15.13–§15.16 and all of §16 are **[P]**. Three to look at first: the rulings on the nine contested register rows (§16.20), snapshot loading under a changed population (§16.26), and the wording for a target used by simulated staff (§16.29).
2. How much EHR-style access control is wanted. The mechanism is identified (`FHIR_COVERAGE.md` section 6); the depth is not decided.
3. Dataset applications that need Sam: PhysioNet credentialing, the MOVER surgical data agreement, a contact for the national surgical quality file. Deferred to the operating-room work (`DECISIONS.md` §14.6). Until they arrive, surgery, recovery, and transport values stay assumptions.
4. Whether one FHIR transaction per simulated instant is fast enough over four simulated weeks. Phase H1 measures it.

## 8. Things Claude was least sure of

- Whether the step vocabulary (`ARCHITECTURE.md` 6.1) can describe an operating room without pack code.
- Whether writing world logic as callbacks with explicit state, the price of snapshots, will feel natural for long patient journeys.
- Whether one FHIR batch per simulated instant keeps HAPI comfortable under load.
- How much of today's operating-room logic survives the move into a unit definition.
- Whether the boundary of the behaviour package holds once real content exists: any package may contribute a plug-in implementation, and the behaviour package binds it.
- Whether the three shared vocabularies (services, patient needs, roles) are enough of an interface between the packages, and how much revalidation each change to them costs.
- That calibration is joint: a population tuned against one hospital is uncalibrated against another.

## 9. What is not part of this

The agent system that will run against the simulator, and the judge that evaluates runs, are separate work. The simulator provides the interfaces they need and nothing more.
