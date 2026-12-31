# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What WardSim is

A FHIR-backed **hospital simulator** for proving out multi-agent systems. It plays the role of the
hospital so external agents can **read** the record, **subscribe** to updates, and **act** on the
world. **WardSim contains no agents and no AI, and it does not judge** — it is the world agents act
upon. Do not add agent/LLM/orchestration logic, scores or targets here.

**What is true now** (30 December 2026, release 0.13.1, tag `v0.13.1`, on `main`; 0.13.0
is the tag `v0.13.0`). Parts 1 to 5
are built and merged to `main`: the engine and a whole reference hospital, its viewer, the general
conditions documented hospital failures grow from (part 2.5), outside the simulator a judge, a
calibrator, standards and a trial runner, and (part 5) a patient whose clinical state changes over
time and can be read in the record, for WardLab's scenario 1. Part 3 is frozen part-done; what is
left is `REVIEW_PART3.md` §6, to resume on a branch of its own. Part 4's review is open
(`REVIEW_PART4.md`). **Part 6 is under way** (`docs/history/plans/DEVELOPMENT_PLAN_PART6.md`, record
`docs/PROGRESS.md`): stage A (H99–H103) is reviewed and released as 0.11.0
(`docs/history/reviews/REVIEW_PART6A.md`; what it left open is `CHANGES_NEEDED.md` §35); stage B
(H104–H117: richer wards and getting home) is released as 0.12.0
(`docs/history/reviews/REVIEW_PART6B.md`; open items `CHANGES_NEEDED.md` §37). **The four older clinical
manifests give other runs from 0.12.0 than before** (decision 491).
0.13.1 corrected the bed office: a hold on a bed that has gone to
another, what the record and the judge say of beds, and the guides (decisions §45, 540–548; `CHANGES_NEEDED.md` §41, whose 41.1 and 41.2 are Sam's).
Stage C (H118–H128: scenario 5, the right bed at the right time) is released as 0.13.0 (`docs/history/plans/DEVELOPMENT_PLAN_PART6C.md`,
`docs/history/reviews/REVIEW_PART6C.md`; decisions §43; open items `CHANGES_NEEDED.md` §39).
Stage D (H129–H141: scenario 4, nothing falls through the cracks: ward blood tests, who hears of a result, a doctor's list with an order) is
built on the branch `part-6d-results` and **not yet reviewed, merged or released** (`docs/history/plans/DEVELOPMENT_PLAN_PART6D.md`,
`docs/history/reviews/REVIEW_PART6D.md`; decisions §44; open items `CHANGES_NEEDED.md` §40).
0.12.1 changed the trial runner and the judge's marks only: an arm that is a test instrument may be told its
paired baseline (decisions §42, 492–495; `CHANGES_NEEDED.md` §38, with what it left open).
0.11.1 changed tests only: the nightly's slow tier, each test held to decision 397 and inside
its limit (decisions §40, 470–471; `CHANGES_NEEDED.md` §36). It follows from
building agent systems against WardSim and fixing what that turns up (decision 393). 0.10.1 did the first round of that: WardLab's
requests (`CHANGES_NEEDED.md` §33, decisions §37) and the viewer's navigation, a restyled Record and
a patient's story (§31, §32, decisions §36, `docs/history/ui-0.10.1.md`); what each left open is in
§32 and §33. 0.10.2 answered WardLab's week-trial requests in the trial runner (`CHANGES_NEEDED.md`
§34, decisions §38); what it left open is §34.6–34.8. How it got here —
every plan, review and the record of each phase — is in `docs/history/`.

**Part 5** (`docs/history/plans/DEVELOPMENT_PLAN_PART5.md`, phases H86–H98, merged from
`part-5-clinical-course`; review `docs/history/reviews/REVIEW_PART5.md`, with two outside reviews'
fixes in decisions 431 and 432). Its record is `docs/history/PROGRESS_PART5.md`; its standing rules for clinical
modelling are its §2 (decision 412), and they hold for any clinical content. A clinical
early-warning score defined in content is a reading of the patient, not a judgement: it is
allowed; scores of how well anyone did stay outside.

- The judge, the calibrator, the standards and the trial runner (`judge/`, `calibrator/`,
  `standards/`, `trial/`) are **outsiders**: they read what the simulator writes and reach it by
  command only; the simulator does not judge.
- **No scenario, speciality, medicine or test is named in `engine/`, `services/` or `shared/`**.
  Everything part 2.5 added is off until content turns it on, and runs of the shipped manifests
  stay byte-identical (`content/tests/test_runs_unchanged.py`).
- The v0.5 operating-room simulator (scenario engine, command catalogue, MCP, scorecards, scenario
  packs) was retired in phase H22 and is at the tag `v0.5.0`, with its documents. Do not bring any
  of it back.

## Authoritative docs — read before non-trivial work

`docs/README.md` is the index of every document.

- **`docs/ARCHITECTURE.md`** — the design: kernel, world, plug-ins, content packages,
  the record, the gateway, events, the control and observer faces, and the outsiders. Code cites
  its sections by number: never renumber them (nor those of `DECISIONS.md`, `CHANGES_NEEDED.md`,
  `VIEWER_DESIGN.md`, nor any assumption's number).
- **`docs/DECISIONS.md`, `docs/ASSUMPTIONS.md`** — what was decided and assumed. Keep them
  current: code and docs must not diverge.
- **`docs/CHANGES_NEEDED.md`** — the running list of changes found to be needed in
  the engine, the content, the API and the UI. **Add to it whenever a need is found**, with where
  it came from. It is a backlog, not a plan; its top lists the sections with open items.
- **`docs/guides/`** — attaching an agent system, trials, the judge, the calibrator, STRESS,
  embedding the viewer, the viewer's look.
- **`docs/VIEWER_DESIGN.md`** — the viewer's design, and where what was built differs.
- **`docs/fhir-ig/`** — the FHIR implementation guide source: the agent guide, every variation
  from standard FHIR, the event stream, and the profiles, extensions and code systems as FHIR
  Shorthand. Tests fail if it drifts from the simulator; keep it true when behaviour changes.
  **Never hand-write/hallucinate codes**; verify them on a FHIR terminology server
  (`uv run wardsim content verify-codes`; default `tx.fhir.org/r4`).
- **`docs/DOMAIN.md`** — hospital operations grounding. **Read before authoring content**; content
  must be researched and realistic, and every number traces to a row of
  `docs/research/parameter-register.csv`.
- **`docs/history/`** — the plans (`plans/DEVELOPMENT_PLAN_PART1.md` to `_PART4.md`; part 1's §0 is
  how a plan is run, and each later plan inherits it), the reviews, and `PROGRESS.md`, the record
  of every phase of parts 1 to 4, frozen. A new plan starts a new, short `PROGRESS.md` beside `docs/ARCHITECTURE.md`.
  `findings/M1-audit.md` says what the engine had for each capability; `wardsim_world/harness.py`
  is how a phase's acceptance reads a run's log.

## Big-picture architecture

- **uv workspace monorepo.** Libraries under `engine/` (`wardsim_kernel`, `wardsim_plugins`,
  `wardsim_content`, `wardsim_world`, `wardsim_record`); services under `services/` (`sim-engine`
  hosting `wardsim_engine`, and `api`); shared packages under `shared/`; the UI under `ui/`;
  content under `content/`.
- **The engine names no kind of unit or service** (design rule 9). A test scans `engine/`,
  `services/` and `shared/` for such names and fails if it finds one outside test fixtures. What a
  hospital is lives in `content/`: hospital, population and behaviour packages, the shared
  vocabularies, and run manifests. Adding a unit should need no engine change; test fixtures use
  invented names only.
- **`shared/wardsim_contracts`** holds what the two services must agree on: the run lifecycle and
  the CloudEvents envelope.
- **Runtime topology:** `sim-engine` (the kernel's clock, the world, the record writer) and `api`
  (FastAPI: operator controls, the FHIR gateway, SSE, the observer face) talk over **NATS**; the
  record is **HAPI FHIR + PostgreSQL**; a **React/Vite** UI consumes the API.
- **Invariants that shape everything:** the truth and the record are separate, and agents see only
  the record; agents are external and cannot control the clock, choose a run or reset (operator
  only); the same seed and the same resolved parameters give the same run; numbers live in data
  with a traced source, never in code; behaviour that may change is a plug-in with a contract test.
- **The FHIR record is the one place for descriptive data** (Sam, 10 December 2026): a patient's
  name, birth date and record number, a person's name and qualifications, a device's kind and
  owner, a place's name. Content supplies it, the documenter writes it, and the viewer and agents
  read it from the record. Do not repeat it in the engine's model unless the engine's own
  behaviour needs it, and then keep only the code. `CHANGES_NEEDED.md` §0.
- **Open-source only:** every dependency must be OSI-approved. Redis is intentionally avoided in
  favor of NATS.

## Common commands

The canonical toolchain is **Python 3.12 + uv**, **Node 20 + pnpm**, pydantic v2. Targets:

```bash
make install        # uv sync + (cd ui && pnpm install)
make lint           # ruff check + eslint
make format         # ruff format
make typecheck      # mypy --strict (tests are excluded) + tsc for the UI
make test           # pytest (all Python packages) + vitest (UI); the slow tier is left out
make test-slow      # the slow tier (multi-week runs, whole calibrations); nightly in CI
make check-links    # every link and docs/ path in tracked markdown resolves
make check-licenses # SPDX header check (enforced on code + yaml)
make schema         # regenerate contract and content JSON Schema -> build/schema/
make ci             # everything CI runs: licences + links + lint + typecheck (Python and UI) + test
```

Run a **single Python test** (note the workspace path):
```bash
uv run pytest engine/wardsim_kernel/tests/test_clock.py -k horizon
```
Run a **single UI test**:
```bash
cd ui && pnpm exec vitest run src/version.test.ts
```

After changing contracts, run `make schema` and update any consumers. Keep `make ci` green.

## How work is done here

Rules from Sam (8 and 9 December 2026) that override the habits most sessions default to. They are
recorded in `docs/DECISIONS.md` §14 and §17, and `docs/history/plans/DEVELOPMENT_PLAN_PART1.md`
§0 is the full version — read it before doing any plan work.

1. **Do not stop for small incremental reviews.** Sam does not want a small amount of code, then a
   review, then another small amount. Each part of a plan has **one review, after its last
   phase**. Build straight through. A phase's **Acceptance** criteria are self-checks to
   run and record, not review gates. Never ask "shall I continue?", never end a session by offering
   a choice of what to do next — the next thing is the next phase.
2. **Commit locally; never push, merge to `main` or tag without Sam's explicit approval.** Make a
   local checkpoint commit after each **group** of phases (part 4 made four large commits), not
   after every phase. Nothing leaves the machine and
   nothing reaches `main` until he has reviewed it.
3. **Assume, log, continue.** When a question comes up, pick the most defensible answer, record it
   in `DECISIONS.md` with an **[A]** mark and the reasoning, add it to `ASSUMPTIONS.md`, and carry
   on. If a check finds against a recorded decision, take the fallback the plan names, log it
   prominently, and carry on.
4. **Stop early only** for something unsafe, outward-facing or irreversible, or when no workable
   path exists at all. A failed acceptance check, a missing credential or broken tooling is logged
   in `PROGRESS.md` and worked around.
5. **Resume without asking.** A session that starts mid-plan reads the plan's `PROGRESS.md`,
   `ASSUMPTIONS.md` and `git log`, and continues from the first phase not marked done.

## Git workflow & branching

- **A plan is built on one branch of its own**, cut from `main`, with a few large local commits,
  each naming its phases (`H74–H76: …`). Never work directly on `main`. Earlier branches are in
  `docs/history/` and `git log`.
- The branch **merges to `main` with `--no-ff`** once, and only when Sam says to, per rule 2 above.
- Keep `make ci` green and run it **once before each checkpoint commit**. Between commits run
  tests only after a significant change or when feedback is really needed, and only the files
  the change touches (Sam, 15 December 2026).
- End commit messages with: `Co-Authored-By: [MODEL NAME AND VERSION] <noreply@anthropic.com>`, for example `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.
- Pushing changes under `.github/workflows/` requires the `gh` token to have the `workflow`
  scope (`gh auth refresh -h github.com -s workflow`).
- Don't commit generated artifacts (`build/schema/`, `node_modules/`) — they're gitignored; a
  `ui/pnpm-lock.yaml` should be committed once first generated.

## Conventions

- **SPDX header on every source file** (`.py/.ts/.tsx/.js/.jsx/.mjs/.cjs/.yml/.yaml`):
  `SPDX-License-Identifier: Apache-2.0` in the file's comment syntax. Enforced by
  `scripts/check_license_headers.py`; markdown/JSON are exempt.
- Match existing module structure and the shapes in `docs/ARCHITECTURE.md` rather than
  inventing parallel ones.
- **Tests** (decisions 396–398; the full rules are in `CONTRIBUTING.md`, "The tests"): wait for a
  state or an event (`wait_until`), never for a length of time, and assert nothing about how long
  something took; end every host, server, thread and process a test starts (`make_host`,
  `EngineHost.close()`); pin a value only when it is the contract; test a document by running its
  examples, not by matching its words; fix or remove a flaky test the day it is seen, never retry
  or skip it; a new test over ten seconds goes in the slow tier (`@pytest.mark.slow`, run nightly)
  or its commit says why; a regression test lives in its feature's file under a name that says
  what it protects.
