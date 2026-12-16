# Development plan, part 4 — the trial runner

Phases H74–H85. **The current plan, on the branch `part-4-trial-runner`**, cut from `main` at
`a9e7264` (the merge of PR #2) on 15 December 2026. **Built** on Sam's word the same day; what each phase did, and the real-stack checks left for the review, are in `PROGRESS.md` and `REVIEW_PART4.md`.
It was drafted on 15 December 2026 under `working/trial-runner/`, before part 3
(`part-3-judges-calibrator`) and the lever audit (`claude/lever-audit-a8131b`) were merged; both
now are, and §8 lists what depended on that merge. The entries of §10 are in `DECISIONS.md` §32,
`ASSUMPTIONS.md` (229–238), `PROGRESS.md` and `CHANGES_NEEDED.md` §21.

---

## Questions for Sam — all answered

Sam answered all ten on 15 December 2026, after a second model's review of the plan. They are
decisions T6–T15 (§3). Nothing is open before building except Sam's word to start.

| # | Question | Answer |
|---|---|---|
| Q1 | Identity | WardSim only verifies a signed token per agent; the system owns its keys; Keycloak is a tested example issuer (T6) |
| Q2 | The clock | Subject filtering first and by default. "Seen up to N" fits decision 5, is opt-in, and is built only if a real-stack measurement earns it, with three conditions (T7) |
| Q3 | The sample | `bed-early`, harmful on purpose, labelled prominently; a short run of it is the first tutorial (T8) |
| Q4 | A run that went wrong | Invalid runs drop their seed on both sides; `attempts: 1`; all repeats or none; completion beside every result; a runner's own interruption is retried without charging the system, inside the trial's wall-clock budget (T9) |
| Q5 | The seed | Not in the run card; in the trial record. A clean interface, not a secret (T10) |
| Q6 | Carried state | Off by default, and "off" must mean a fresh session or an explicit reset each run. Carrying state in from another trial is deferred. No interval for carried-state runs (T11) |
| Q7 | The stack | The runner's own stack by default, with a real boundary. A supplied stack must be declared dedicated to trials (T12) |
| Q8 | Throughput first | Yes: throughput, completion by arm and measures on one side only come before any outcome (T13) |
| Q9 | Names and places | As proposed (T14) |
| Q10 | Baselines | Real-stack equivalence is a hard gate. Headless baselines only where it has been established; otherwise both arms on the stack and no cached headless baseline in the comparison (T15) |

---

**What this part delivers**

1. **A trial runner**, `wardsim-trial`: an outsider like the judge and the calibrator. From one
   trial specification it runs the baseline set, brings up a stack, attaches a system, runs every
   test run, judges the pairs and writes a report, unattended, and can be stopped and resumed.
2. **An attachment contract**: what any agent system must do to be attached, whatever it is made
   of. A launched command or a service already running.
3. **One identity per agent**, by a standard, without WardSim knowing what an agent is.
4. **A written correlation convention**, so the logs on both sides can be joined.
5. **Live runs made from a run set**, proved to be the same run as the no-services one.
6. **A clock that an attached system can afford.**
7. **A report that shows first whether the hospital did less.**
8. **One sample system**: small, deterministic, no model, a separate program.
9. **A guide** for whoever builds an agent system.

No agent, no model and no agent logic enters WardSim. The simulator still does not judge.

---

## 0. How this plan is worked

§0 of `DEVELOPMENT_PLAN.md` and of parts 2 and 3 apply: build straight through; one review, after
H85; commit locally, never push, merge or tag; assume, log **[A]**, continue; a `CHANGELOG.md`
entry in each phase that changes what an outside party sees. Additions:

- **Four large commits**: H74–H76 (contracts, live runs, sameness), H77–H79 (identity,
  correlation, the clock), H80–H82 (the lifecycle, the trial, the judge's part), H83–H85 (the
  sample, the guide, release). `make ci` once before each.
- **The stack is never the development stack.** Every container this part starts is under the
  project name `wardsim-trial-…` with its own volumes. Podman, not docker. No IDE process is ever
  stopped.
- **Shipped runs stay as they are.** `content/tests/test_runs_unchanged.py` holds. Everything
  added to the engine or the API is off until a run asks for it.
- **Real-stack acceptance is work, not testing**, and is recorded in `PROGRESS.md` with what it
  cost. Tests that need the stack are marked and are not part of `make ci`.

**Working fast** (Sam, 15 December 2026: build as much as possible without stopping; one large
review and comprehensive testing at the end):

1. **Long runs go in the background; building carries on.** A real-stack run, a run set or a
   measurement is started in the background and the next phase is begun while it runs. Only two
   results are waited for, because they change what is built: H76's sameness (where baselines
   run, T15) and H79's gate (whether "seen" is built, T7). Every other long result is recorded
   when it arrives.
2. **The audit's run sets are run again once the simulator stops changing**, after H79 (the last
   phase that changes `engine/` or `services/sim-engine/`), in the background through H80–H82.
   Bundles pair only within one build. H82 and H83 use them.
3. **Warm-ups are kept.** Every run set of the same manifest and seeds is run with one
   `WARDSIM_WARM_UP_CACHE` folder (under `working/`), so each warm-up is made once per build.
4. **Fakes by default.** The runner's tests use a fake simulator, a fake attached system and the
   fixture hospital, in short runs. Only the acceptance lines that name the real stack use it.
5. **Remaining real-stack checks are batched** into one pass before H85's commit: H80's slow
   `prepare`, H84's viewer, and any long check that has not yet been run, recorded in
   `PROGRESS.md`.

## 1. What to read before starting

`CLAUDE.md`; `TRIALS.md`, `JUDGE.md`, `CALIBRATOR.md`; `DEVELOPMENT_PLAN_PART3.md` §2, §4.4,
§4.5, §7; `REVIEW_PART3.md` §6 (what part 3 left, some of which this part meets);
`LEVER_AUDIT.md` and `docs/full-hospital/findings/levers/`; `CHANGES_NEEDED.md` §18–§21;
`docs/fhir-ig/input/pagecontent/agent-guide.md`, `event-stream.md`, `control-and-observer.md`;
`EMBEDDING.md`. Code: `services/sim-engine/wardsim_engine/runner.py`, `control.py`, `host.py`,
`gateway.py`, `events.py`, `warmup.py`, `build.py`, `main.py`;
`observer.py`, `nats_bridge.py`; `services/api/wardsim_api/identity.py`, `gateway.py`, `models.py`,
`routers/control.py`, `routers/stream.py`, `routers/observer.py`;
`engine/wardsim_kernel/wardsim_kernel/clock.py`; `shared/wardsim_contracts` (`run_set.py`,
`bundle.py`); `judge/wardsim_judge/pairs.py`; `calibrator/wardsim_calibrator/outside.py` (how an
outsider calls by command, limits a run and resumes; and the note in `REVIEW_PART3.md` §6 that a
stopped calibrator leaves its run sets going, which the runner must not repeat);
`deploy/compose/compose.yaml`;
`scripts/levers/`.

## 2. Rules that bind every phase

Part 3's rules 1–19 stand. Added:

1. **The runner is an outsider.** `trial/` imports `wardsim_contracts` and nothing else of
   WardSim's. It reaches the simulator by command and by the operator's HTTP face, a judge by
   command, and what is attached by command or network call, never by import. A test enforces it.
2. **WardSim knows almost nothing about what is attached** (Sam, decision 2). Nothing under
   `engine/`, `services/`, `shared/`, `content/`, `ui/`, `judge/` or `trial/` names a model, a
   token count, a cost, a number of agents or how they are organised. An attached system may
   have no model. A test scans for it.
3. **The options block is never read.** It is passed through, and its digest is recorded.
4. **Nothing secret is written down.** A key, a token or a password never enters the trial
   record, a run card kept on disk, a log or a bundle. The record keeps only fields the
   contracts name as safe to keep; anything free-form from the system (its output, its notes,
   its links) is kept only if the specification asks, and is kept apart (§4.11).
4a. **A trial stack has a real boundary.** On a stack a trial runs on, nobody is an operator
   without a credential, and what is attached can reach the API and nothing behind it.
5. **Agents get nothing new.** Every call added to the API is either the operator's, or is as
   neutral as start and finish are: it says nothing about what the caller is and lets it see or
   move nothing more. Agents still cannot control the clock, choose a run or reset.
6. **A run that went wrong is never judged silently as a normal run.** Its outcome says what
   happened, it is left out of the pair, and the report leads with it.
7. **A test run is one execution, not a recipe.** It is never served from a cache by identity.
   What was attached is recorded as what the trial claimed and what the system reported, and is
   marked as unverified.
8. **A report shows whether the hospital did less before it shows anything got better.**
9. **The sample is a stranger.** It imports nothing of WardSim's, not even the contracts, reads
   no truth, and uses only HTTP and the event stream.
10. **Usable from outside this checkout.** A trial specification, its run sets and its record
    live wherever the specification is; every path in it is relative to it.

## 3. Decisions

Sam's (15 December 2026) — record as **[D]**:

| # | Decision |
|---|---|
| T1 | The trial runner lives in WardSim, as an outsider like the judge and the calibrator |
| T2 | WardSim knows almost nothing about what is attached: nothing about models, tokens, cost, how many agents there are or how they are organised. An attached system may have no model. It does its own monitoring |
| T3 | Logs on both sides must be correlatable, through shared identifiers and naming conventions that are written down |
| T4 | WardSim ships one sample system: small, deterministic, no model, drawn from the lever audit. No model or agent logic enters WardSim |
| T5 | Everything already decided stands: the simulator does not judge or restrict agents; agents see only the record; they cannot control the clock, choose a run or reset; the clock holds through a neutral start/finish API and a short tail |
| T6 | **Identity couples the two sides as little as it can.** WardSim only verifies a signed token per agent. What is shared is three facts: the token is a JWT; where the issuer's public keys are; which claims name the issuer and the agent. The system owns its keys and chooses its issuer; WardSim never makes or holds a secret of the system's, never calls it, and needs no call to learn of a new agent. Keycloak is kept under its profile as a tested example issuer; nothing requires it |
| T7 | **The clock.** Subject filtering is built first and is the default. "Seen up to N" is as neutral as start and finish and fits T5; it is opt-in per attachment and **is built only if H79's real-stack measurement earns it**: with filtering on, tail waiting is still more than a fifth of a run's wall time, or any lease arrives late at the default tail. If built: an acknowledgement names its exact subscription; a repeated acknowledgement changes nothing; and **every lease from an attachment's identity says which sequence it answers**, whether or not "seen" is built |
| T8 | **The sample** is the audit's `bed-early`, rewritten: harmful on purpose, a test instrument, labelled so everywhere it appears. A short run of it is the guide's first tutorial |
| T9 | **A run that went wrong** is invalid and its seed is left out on both sides. `attempts: 1` by default. A seed counts for an arm only when every repeat asked for is valid. Completion by arm stands beside every paired result, which describes only the seeds that completed. An interruption of the runner itself, verified from the ledger, is run again without counting against the system, and inside the trial's wall-clock budget |
| T10 | **The seed** is kept out of the run card and in the trial record. This is a clean interface; the system's builder can still know the seed |
| T11 | **Carried state** is off by default. For arms treated as independent, "off" means a fresh session of the system for each run or an explicit reset, declared; an empty folder is not enough for a system that stays up. Within a trial, state is carried in a fixed recorded order and the report gives no interval. Bringing state in from another trial is deferred until there is a use for it |
| T12 | **The stack.** The runner's own stack is the default: only the API reachable, credentials required, the FHIR server and broker private. A supplied stack must be declared dedicated to trials; what the runner cannot verify about it is reported as declared, not verified |
| T13 | **Throughput first.** §19.1, §19.2, §19.5 and §19.6 are built here. Throughput, completion by arm and measures available on one side only come before any outcome comparison |
| T14 | **Names and places**: `trial/`, `wardsim-trial`, `samples/early-beds/`, `ATTACHING.md`, part 4, H74–H85, branch `part-4-trial-runner` |
| T15 | **Baselines.** Equivalence on the real stack is a hard gate. Headless baselines are used only where it has been established for the build and configuration in hand; if it fails, both arms run on the stack and no cached headless baseline enters that comparison |

Sam's proposals, and what this plan does with them:

| Proposal | Verdict |
|---|---|
| The runner reaches the attached system by command or network call, never by import; it imports `wardsim_contracts` only; a test enforces the wall | **Kept** (rule 1). Made stricter for the sample: it imports nothing (rule 9), since a real system may not be in Python |
| The whole interface is an opaque label, how to start it, a ready signal, a stop signal, and an options block passed through unread | **Kept as the core, but it is not the whole.** Six things are missing, each needed by something in the brief (§4.2): what the system is **given**; **two scopes** (once a trial, and once a run), or a system of a thousand containers is rebuilt for every seed; a **liveness** check, without which a service that dies cannot be told from one that is thinking; a **stop that is answered**, with a grace period; **what it gives back**; and a **declaration of carried state**. Secrets must travel apart from the options, because the options are recorded |

Assumed by this plan — recorded as **[A]** in `DECISIONS.md` §32 (364–373) and `ASSUMPTIONS.md`
(229–238), each open to Sam (b–i, q and r of the first draft became decisions T7–T15):

| # | Assumption | What would change it |
|---|---|---|
| a | In an agent's token, `exp` is required; an audience is checked only if the attachment declares one; the agent's id is the `sub` claim unless the attachment names another | A system whose provider cannot issue such a token |
| j | Seeds run one after another. Parallel seeds are described (§4.6) and not built | Sam wants them now |
| k | A write before the clock starts is refused. Today it is stored and never applied, which leaves the record saying something the hospital never saw | — |
| l | The record gets no `Provenance` or `AuditEvent` for an agent's write: the run log is the audit trail, and each would be one more observable event to wait on | Sam wants the record itself to say who wrote |
| m | **On a trial stack** the broker and the FHIR server are not reachable from outside the stack's own services; an attached system uses the HTTP stream. If a system needs the broker, the stack offers a login that may read `wardsim.event.>` and nothing else. The development stack keeps NATS without logins (Sam, Q16 of part 1) | Sam wants trial stacks open as the development one is |
| p | A request from an attachment's identity must name its run (`X-WardSim-Run`); one that does not is refused. Callers from the table are not asked for it | — |
| s | Of what a system says about itself, only structured provenance is kept by default: a commit and image digests, each checked for its form. Its output, free-form version and claims, its return card's free text and its links are kept only if the specification asks | — |
| t | A system that stays up across runs and declares no reset cannot be an arm treated as independent: `check` refuses it | — |
| n | The clock settings a test run is made with are part of its run specification when something is attached, and never when nothing is, so baselines keep their identity | — |
| o | The runner does not publish to a package index. From outside the checkout it is installed from a path or a git address | Sam wants a release |

## 4. The shape of what is built

### 4.1 Where things live

```
trial/
  wardsim_trial/        the specification, the plan, the stack, the lifecycle, the ledger, the report
  tests/                with a fake attached system and a fake simulator among the fixtures
  cli                   `wardsim-trial check | plan | run | resume | add-seeds | judge | report`
samples/
  early-beds/           the sample system: its own pyproject, no WardSim import, its trial.yaml
shared/wardsim_contracts/
  attachment.py         the attachment declaration, the run card, the return card
  trial.py              the trial specification, the trial record, a run's outcome
  run_set.py            run-set index /2 (repeats, validity)
docs/full-hospital/ATTACHING.md      the builder's guide;  TRIALS.md rewritten
docs/fhir-ig/input/pagecontent/attaching.md, agent-guide.md (identity, correlation)
```

A trial's record is written beside its specification (`<spec folder>/trials/<name>/`), wherever
that is. Bundles stay where the stack and the simulator write them and are named in the record.

### 4.2 The attachment contract

**The declaration** (in a trial specification, `wardsim.attachment/1`):

| Field | What |
|---|---|
| `label` | An opaque name, the trial's own. It is the first part of every agent's name in the log. It is not the issuer: the system keeps whatever issuer it has |
| `provenance` | What the trial says was attached, in fields with a fixed form: `commit` (a hexadecimal id) and `images` (digests). Kept, and marked as claims. For a launched command, `sources` may list files whose digest the runner takes itself. A free-form `version` or other `claims` may be given too; they are kept only under `keep: [claims]` |
| `up`, `down` | Once a trial: bring the system's own infrastructure up, and take it down. Optional |
| `prepare` | Once a run: the run exists, its record can be read, the clock has not started |
| `ready` | How the runner learns the system is ready for the clock to start, and the longest it waits |
| `alive` | How the runner learns the system is still there. Optional for a launched process (its exit is the signal); **required for a service** |
| `stop` | Once a run: the run has ended or is being abandoned; with a `grace` in seconds |
| `options` | Passed through unread. Its digest is recorded |
| `env` | Names of environment variables to pass to a launched command. Values are never recorded |
| `identity` | Whose tokens are this attachment's: `issuer` (the string in the tokens' `iss`, as the system already has it) and `keys` (a URL or a file of the issuer's **public** keys). Optionally `audience` (checked only if given) and `agentClaim` (the claim that holds the agent's id; `sub` if not given). The system makes and keeps its own private key; the runner never sees one |
| `follows` | Optional: the stream subjects the system wakes on, and whether it says "seen" (§4.7) |
| `state` | `none` or `within-trial` (§4.9). With `none`, how each run starts fresh: `fresh: process` (the system is the `prepare` command that stays, started anew each run) or `fresh: reset` with a `reset` hook, called before each `prepare` |

Each of `up`, `down`, `prepare`, `stop` is given in one of two forms:

- **`command`**: an argument list, a working folder and a time limit. The run card is a file
  whose path is in `WARDSIM_RUN_CARD`. A `prepare` command may **return** (the system runs
  elsewhere) or **stay** (`stays: true`: it is the system, and the runner holds it for the run).
- **`http`**: a URL the runner POSTs the run card to, and a time limit. Any 2xx is success.

`ready` is one of: the `prepare` command returned zero; a URL that answers 2xx; a file that
appears; a line on the staying process's output. `alive` is the staying process, or a URL polled
at an interval. No call goes from the system to the runner: the runner has no server.

**The run card** (`wardsim.run-card/1`) — what the system is given at `prepare`:

| Field | What |
|---|---|
| `trial`, `arm`, `ordinal`, `attempt` | Which trial, which arm, the run's place in the order, which try |
| `run` | The run id, as every header and event will name it |
| `api`, `fhir`, `stream` | The addresses, as the system can reach them (the specification says how the stack is addressed from the system's side) |
| `label` | The trial's name for the system, as the log will show it |
| `state` | With carried state: a folder or address to read it from and one to write it to. Absent otherwise |
| `options` | The block, as given |
| `grace` | Seconds it will have at `stop` |

It is **not** given the seed, the manifest, the configuration, the length or the calendar start
(T10). It finds the hospital by reading the record, as the agent guide says.

**The lifecycle of one test run**

1. The runner creates the run on the stack from its run set and seed (§4.5). The engine makes the
   warm-up, writes the opening record and says the run is made. The clock is not running.
2. `prepare`, with the run card. The system may read the record for as long as `ready` allows. A
   write now is refused (assumption k).
3. `ready`. If it does not come in time: the run is dropped, outcome `not-ready`.
4. The runner starts the clock. From here it watches the run's state, `alive`, the wall-clock
   limit and the run log's hold events (§4.8).
5. The run reaches its end, or the runner stops it.
6. `stop`, with the reason (`ended`, `abandoned`). The system has `grace` seconds to flush and
   write its return card. Not answering in time is recorded and does not spoil a finished run.
7. The runner closes the run, takes the bundle's identity, writes the outcome.

**The return card** (`wardsim.return-card/1`, optional) — what the system gives back, as a file
in the state folder or the body of its answer to `stop`: `status` (`ok`, `degraded`, `failed`),
`version` and `claims` as it sees itself, `logs` and `traces` (addresses, and a link form with
`{traceId}` the viewer can use), `notes`. The runner reads `status`. **What is kept by
default** is `status` and the structured provenance (`commit`, `images`, each checked for its
form and dropped if it does not have it). A free-form `version` and `claims` are kept only
under `keep: [claims]`. Addresses are kept only with any user name,
password and query removed, and a link form is taken from the specification, not from the card.
`notes` and the card as written are kept only under `keep: [return-card]` (§4.11).

### 4.3 Identity

Today: a fixed table of bearer tokens in `WARDSIM_IDENTITIES`, read by the API. One token is one
caller. A system of a thousand agents, some made mid-run, cannot be listed in advance.

**Decided (T6): WardSim verifies a signed token per agent, and nothing more.**

What the two sides share is three facts:

1. **The token is a JWT** (RFC 7519): a published form with a library in every language. The
   system needs nothing of WardSim's to make one.
2. **Where the issuer's public keys are** (a key set, RFC 7517): one address or file in the
   attachment's declaration.
3. **Which claims mean what**: `iss` is the issuer the declaration names; the agent's id is
   `sub`, or the claim the declaration names.

How it works:

- The system issues tokens however it already does: its own identity provider, a key pair it
  made itself, or the Keycloak in the compose file. WardSim does not know or care which.
- The gateway and the control face check a token's signature against the declared issuer's keys,
  read when first needed and again when a token names a key not yet seen (so a key may be made
  at `up` or `prepare`, and may be rotated). `exp` is required; an audience is checked only if
  declared (assumption a).
- A valid token is a caller with the role `agent` and the id `<label>:<agent id>`. Such a token
  can never be an operator or an observer, whatever it claims.
- **A new agent needs no call to WardSim**: the system issues a token with a new agent id.
  WardSim knows nothing about what an agent id stands for: a person's assistant, a device, a
  case, a rule.
- **WardSim makes and holds no secret of the system's**, never calls the system for identity,
  and the system never registers anything with WardSim.
- Every write, read, lease and timer in the run log already names its caller as `actor` (a lease
  as the `control` entry of its `work/start` call, which is outside the simulation digest). With
  this, the actor is the agent.
- In the record, the agent guide already shows an agent as `Device/<its id>`, the sender of its
  messages; replies come to that reference. That is advice, not a rule: WardSim does not check
  the sender or the form of an agent's id (it does not restrict agents). The guide says an id in
  the characters of a FHIR id makes this work, and the report counts writes whose sender is not
  their caller.
- The table (`WARDSIM_IDENTITIES`) stays for the operator, observers and development.

**Why this, and what Keycloak is doing here.** Part 1 decided identity should use standards and
what HAPI supplies; HAPI has no login or token service, so an identity provider is needed for
that (`DECISIONS.md` §2). The architecture describes two modes: tokens from configuration, or
tokens issued by a provider and verified by the gateway (`ARCHITECTURE.md` §10). Only the first
was built; Keycloak was added in H26 "present and unused" (assumption 111) as the place-holder
for the second. **This is the second mode.** Keycloak then is one possible issuer, not a
requirement: requiring it, with a client per agent, would tie every system to a service WardSim
runs and to its admin interface, and cost a registration and a token request per agent. It stays
under its profile, and H77 proves a token it issues is accepted by the same check, so it is the
worked example of "bring your own issuer" and no longer dead weight.

**Also looked at.** *SMART Backend Services*, the FHIR profile for system-to-system access: the
same signed assertion, exchanged at a token endpoint for an access token; the exchange adds a
round trip per agent and nothing WardSim needs. If conformance is wanted later, a token endpoint
can be put in front of the same check. *HAPI*: the gateway stands in front of it and strips
credentials, so HAPI's own authorisation interceptors see none and are not used. The gateway
passes its request id to HAPI in `X-Request-ID`, so HAPI's own log can be joined (to be checked
on the pinned 7.4.0 in H77). *FHIR `Provenance`*: assumption l.

Libraries: PyJWT and `cryptography`, both OSI-approved; to `docs/DEPENDENCIES.md`.

### 4.4 Correlation

What exists: the run id, simulated time and sequence on every answer (`X-WardSim-Run`,
`-Sim-Time`, `-Sequence`); the gateway's id for a write (`X-WardSim-Request`), which every event
it causes names in `causedby`; W3C `traceparent`, kept on a write's and a read's log entry and on
the events a write causes; `walltime` on every event.

What is missing, and added:

| Gap | Addition |
|---|---|
| The log names one caller for a whole system | The agent's id from its token (§4.3) |
| A system left over from the last run writes into the next | **A request from an attachment's identity must carry `X-WardSim-Run`** (assumption p). One without it, or naming a run that is not the current one, is refused, for reads, writes, leases, timers and the stream alike. A stream is opened for one run and is closed when it ends. Leases and timers already die with their run's clock |
| A write in flight when the run ends lands in the next run's record. Today the gateway writes to the FHIR server first and the engine refuses a write from an ended run afterwards (R2-3), then the gateway undoes it; between the two the record can be emptied for the next run | When a run ends the gateway stops taking an attachment's requests, and **waits for those in flight to finish or be undone** before it answers "drained". The runner makes the next run only after that; the engine does not empty the record while the gateway has work in hand |
| `traceparent` is dropped on `work/start`, `work/finish` and timers | Kept on those entries too, with `tracestate` |
| Nothing in the log says when the system was prepared, ready, stopped or lost | The operator may write a **note** into the run log (`POST /api/sim/notes`, operator only): the runner notes `attached`, `prepared`, `ready`, `stop-asked`, `stopped`, `lost`, each with the label. A note is a run-lifecycle entry: an execution detail, outside the simulation digest |
| A follower that reconnects loses events | `GET /api/stream` honours `Last-Event-ID` (an event's id is `evt-<run>-<sequence>`), replaying from the stored stream (the JetStream stream `WARDSIM_EVENTS`; the HTTP stream today follows core NATS only) |
| The stream of the last run is still stored when the next begins | The stored stream is emptied when a run is made (`nats_bridge.ensure_stream` can purge; today it is called once, at the engine's start, without) |
| `GET /api/stream` takes no identity today, though the guide says any identity | It takes one, as the guide says |

**The written convention** (in `ATTACHING.md` and the agent guide):

| Identifier | Who makes it | Where it appears in WardSim | What the system does with it |
|---|---|---|---|
| Trial, arm, ordinal, attempt | the runner | the trial record, the run card, notes in the run log | puts them on every log line and trace of the run |
| Run id | the simulator | every header, every event (`runid`), the bundle | stamps every log line; sends it back in `X-WardSim-Run` |
| Agent id | the system | `actor` of every log entry it causes, as `<label>:<agent id>`; by advice, `Device/<agent id>` in the record | uses one stable id per agent everywhere |
| Simulated time, sequence | the simulator | headers, events | stamps every log line with both: sequence orders, simulated time places |
| Event id | the simulator | `evt-<run>-<sequence>` | records which event woke an agent, in its own trace |
| Request id | the gateway | `X-WardSim-Request`, `causedby`, the log | records it against the write; knows its own echo by it |
| Trace context | the system | kept verbatim on log entries and events | one trace per piece of agent work; the viewer links to it by `{traceId}` |
| Lease id | the system | clock entries in the log | `<agent id>/<its own id>`; never begins `gateway:` |
| Timer topic | the system | the timer's event and log entry | `<label>.<agent id>.<purpose>` |
| Wall-clock time | both | `walltime`, `wallTime` | logs in UTC; never used to order across the two sides |

WardSim exports no traces of its own and reads none. The join is done by whoever reads both logs.

### 4.5 Live runs from a run set

Today `POST /api/sim/runs` with a manifest takes a seed and a configuration (or single
packages) and nothing else; its `lengthSeconds`, `start` and `clock` apply only to a run made
without a manifest. It cannot take a warm-up length, overrides, disruptions or what is attached,
so a live run cannot be the pair of a baseline. And a warm-up is made inside the call
(`settings_from_manifest` → `warm_up_for`), which the API gives ten seconds (`_TIMEOUT`; only
`start` gets the long one).

- `POST /api/sim/runs` also accepts `{"runSet": <a run set>, "seed": n, "clock": {...},
  "attachments": [...], "attempt": <id>}`. The engine builds the run through **the same
  functions** the no-services runner uses: `manifest_for` (with `choose_configuration`), then
  `settings_from_manifest`. `settings_from_manifest` is already in `wardsim_engine/control.py` and
  shared; `manifest_for` is in `runner.py`, which imports `control.py`, so it moves beside it. The
  live path also takes `run_one`'s clock rule: with nothing attached the clock is `UNATTENDED`
  (`warmup.py`: no tail, no tail after a publish, "jump"), with something attached the trial's
  clock. So there is one way a run set becomes a run.
- The call answers at once with the run id. The warm-up and the opening record are made on a
  thread; `GET /api/sim/state` says `SEEDING` with `made: false` until they are, then `made:
  true`. A warm-up kept by the audit's cache (`WARDSIM_WARM_UP_CACHE`, keyed by build, packages,
  manifest and seed) is read from the same folder the baselines filled, when the stack's engine
  is given that folder.
- `attachments` gives, for each label, its issuer and where its keys are, the digest of its declaration and options,
  and what it follows. The labels go in the identity's `attached` and the effective run
  specification's `attached`; the digests go in the effective run specification's
  `attachOptions` (and so in `runSpecDigest`), as the audit made them (decision L2); the clock
  settings go beside them in a new `clock` field, present only when something is attached
  (assumption n; `effective_run_spec` has no clock today). Nothing else about the system reaches
  the engine.
- The attempt id (§4.12): `POST /api/sim/runs` is idempotent by it, and `GET /api/sim/state`
  gives the attempt id of the run in hand.
- `GET /api/observer/health` gives the engine's build (it has none today), so the runner can refuse before running
  anything if the stack is not the build that made the baselines (a pair across builds is
  refused by the judge, rightly).

### 4.6 The stack

**One run at a time**, as now: the engine host owns one run. The runner runs seeds one after
another.

**A real boundary** (rule 4a). The development default is open: with no token table every
caller is the operator, and the compose file publishes the FHIR server's, the broker's (and its
monitor's) and Postgres's ports. None may be so on a trial stack.

- The runner's stack always has identities: the runner makes an operator token for itself for
  the trial (WardSim's own secret, held in memory, never in the record). The API is started so
  that an empty table refuses instead of opening.
- Only the API's port is published. The FHIR server and the broker are on a network of the
  stack's own, reachable by the engine and the API only. An attached system, launched or
  remote, is given the API's address and no other.
- If a system must use the broker, the stack starts it with a login that may subscribe to
  `wardsim.event.>` and read the stored stream, and nothing else (NATS's own subject
  permissions), on a port of its own (assumption m).
- A stack that is **given** must be declared `dedicated: true` in the specification: it is for
  trials only, and the runner will empty its record. Without that the runner refuses. Before
  anything runs, a call with no credential to an operator's endpoint must be refused, and the
  stack must hold no run that is not this trial's. That shows only that the API asks for
  credentials: whether its FHIR server and broker are private, and whether anyone else uses it,
  the runner cannot see, and the report says "declared, not verified".

**Clean between runs.** Making a run already empties the FHIR server. Added: the stored event
stream is emptied; an attachment's request must name the current run; the gateway is drained
before the next run is made (§4.4); the runner waits for the last run's bundle to be closed
before making the next. H76 measures how long emptying HAPI takes after
a two-week run; if it is long, the runner recreates the HAPI container with a database it
throws away (H76 checks that the built-in one can be).

**A lighter stack.** The runner's own stack is four processes: NATS, HAPI on its built-in H2
database, the engine and the API. No Postgres (the run list falls back to memory), no viewer
unless `--viewer`. The engine and API can run as containers built from the checkout or as plain
processes of the installed packages; either way their build must equal the baselines'. Lighter
still would be a stand-in for HAPI; the API's tests have one, but an agent system needs real FHIR
search, so it is not offered.

**A stack that is given.** The specification may name an API address and an operator token in an
environment variable instead. The runner never stops, resets or wipes a run on it that is not
its own (§4.12). The runner then needs to read the bundles: a path to the runs
folder if it is on the same machine, otherwise `GET /api/observer/runs/{id}/bundle` (operator and
observers; the identity, the opening and the log, packed), added in H75.

**Parallel seeds — described, not built.** They would need: one stack per run in flight, each
under its own project name and block of ports (about 1 GB of memory each, mostly HAPI); the
attached system able to run that many copies of itself, which only it can say
(`parallel: <n>` in the declaration, default 1); no carried state; and enough machine that runs
do not slow each other into the hold limit. The alternative, an engine that hosts several runs,
is a large change to the host, the gateway and the event subjects, and is not proposed.

### 4.7 The clock when attached

The shipped conditions manifest sets the tail to zero, which only works when what is attached is
in the engine's own process. On the stack, an agent learns of an event over the network and needs
the tail to say "I have started".

**Measured** (an audit baseline, seed 11, 7 days measured): 34,705 observable entries at
**11,946 instants: 1,707 a simulated day**, a median of 33 simulated seconds apart. Sam's count
of about 1,800 is right. By what changed, instants a day: a place updated 703, an observation 614,
an encounter updated 523, a patient updated 174, an encounter created 173, a patient created 155,
a task created 67, the rest under 50 each.

| Setting | Real time waited per simulated day | A 14-day run | Five seeds |
|---|---|---|---|
| The default: 1.5 s after every observable instant | 43 min | 10 h | 50 h |
| A tail of 0.25 s | 7 min | 1.7 h | 8 h |
| 1.5 s, only after subjects followed (say, encounters created: 173 a day) | 4 min | 1 h | 5 h |
| 1.5 s, timers only, every 15 minutes | 2.4 min | 34 min | 3 h |
| "Seen up to N": the wait is one round trip (say 20 ms) | about 35 s | 8 min | 40 min |

These are floors: the system's own thinking, held by leases, comes on top and only it knows how
much. A tail also follows every lease that ends, so a chatty system pays again.

**Offered, all inside decision 5:**

1. **A shorter tail, set per trial.** The tail only has to cover the stream's delay and one
   call. H79 measures that delay on the stack and gives a floor; the default for a trial becomes a
   small multiple of it. Costs nothing to build. A tail too short is a race the system loses
   silently, so the runner reports every instant where a lease arrived after the clock moved on.
2. **Wait only after what is followed.** A follower states the subjects it wakes on: in the
   attachment's `follows`, or as `?subject=` on `GET /api/stream`. The clock starts a tail only
   after an instant that published something a follower follows. With nobody following, no tail
   at all, so a baseline on the stack is as fast as one without. The engine learns subject
   patterns and nothing else.
3. **"Seen up to N."** After a publish the clock waits until every follower that said it would
   acknowledge has done so for that sequence, or the tail runs out. The tail becomes the longest
   wait, not the usual one. This is a third neutral call beside start and finish; it says
   nothing about what the caller is and moves nothing (T7). An acknowledgement alone would leave
   a gap: the follower says "seen", hands the event to another agent, and the clock moves before
   that agent has a lease. So the hand-off is part of the call:
   - **Who acknowledges.** A follower is a stream opened with `?seen=true` by an identity of the
     attachment. Opening it gives the stream a **follower id**, sent as its first event. The
     clock waits for each such stream that is open. One that drops stops being
     waited for (the plain tail applies meanwhile, and the drop is noted in the log); when it
     comes back with its last event id it is waited for again from the first event it is sent.
   - **What it says.** `POST /api/sim/work/seen {"follower": <its id>, "sequence": N, "work":
     [{"id": …, "ttlSeconds": …}, …]}`. It names its exact subscription, so two streams of one
     identity, or one that has reconnected, are never confused. **Saying it twice is safe**: an
     acknowledgement for a sequence that follower has already acknowledged is answered as the
     first was and changes nothing, so a retry after a lost answer cannot start or renew work
     that has since finished. An empty `work` means "nothing to do for anything up to N". Leases
     named in `work` are **started in the same step as the acknowledgement**, so there is no
     moment between the two. A lease started this way may be renewed and finished by any
     identity of the same attachment: the dispatcher takes it, the agent that does the work
     keeps and ends it.
   - **Which event a lease answers.** Every lease from an attachment's identity, in
     `work/start` or in `work`, **must** carry `after: <sequence>`: the event or timer that woke
     the work, or the latest sequence the agent had seen when it chose to work. One without it
     is refused. (Callers from the table are not asked for it.) The engine writes into the
     clock's log whether the clock had already left that sequence's instant when the lease
     arrived: a **late lease**. Because every lease says what it answers, "no late leases" means
     no agent missed its moment. This part is built whether or not "seen" is (T7).
   - A "seen" for a sequence not yet published is refused. A follower that does not answer costs
     a full tail each time and is named in the report.

**What is built (T7).** 1 and 2 always, with 2 the default, and the sequence on every lease.
Then H79 measures the sample on the real stack with filtering on. 3 is built, opt-in per
attachment, only if that measurement earns it: tail waiting is still more than a fifth of the
run's wall time, or any lease arrived late at the default tail. If it does not, 3 is recorded as
not built, with the numbers, and stays an open point (§7).

### 4.8 When a run goes wrong

A run's outcome, in the trial record and the run-set index:

| Outcome | When | The bundle | In the pair |
|---|---|---|---|
| `ran` | The run ended, the system was alive throughout, no limit fired | kept | yes |
| `ran-degraded` | It ended, with something to report: leases that ran out unanswered, events the stream could not publish, a `stop` not answered, a return card saying `degraded`, late leases | kept | yes, and the report lists every such run and why |
| `not-ready` | `ready` did not come in time | none; the run is dropped | no |
| `lost` | `alive` failed, or the staying process exited, before the run ended. The runner stops the run | kept apart, for looking at | no |
| `hold-limit` | The clock's longest hold fired: the clock abandoned the system's work and moved on | kept apart | no (the specification may say `count`, and then it is `ran-degraded`) |
| `silent` | The run ended and the log holds no request from the attachment | kept apart | no |
| `wall-limit` | The run passed its wall-clock limit. The runner stops it | kept apart | no |
| `failed` | The simulator or the stack failed | what there is | no |

A run stopped before its end is sealed with `completed: false`, and the judge already refuses
such a bundle (`CHANGES_NEEDED.md` §20.1); the outcome says why first. The judge also refuses a
pair whose indexes hold different seeds, so a seed whose test run is not in the pair is left out on
**both** sides; the runner writes the
pair's two indexes with the seeds that remain and keeps the full ones. The report's first lines
are how many seeds were asked for, how many were judged, and each one left out with its outcome.
Below `minimumSeeds` (3 by default) no judgement is made and the trial ends `incomplete`.
Every attempt is recorded; a retry never replaces the record of what it retried (T9).

**Repeats.** A seed counts for an arm only when every repeat asked for is valid (T9):
averaging the survivors would favour a system that fails on its harder runs. The report gives,
beside every comparison, **the completion of each arm**: runs asked for, valid, and each other
outcome by count. Every comparison is headed "of the seeds valid on both sides", and names them.

**`interrupted`** is one more outcome: the runner itself stopped watching (it was killed, the
machine slept). It is given only where the ledger shows it: an attempt the runner left
unclosed. It says nothing about the system. The attempt is never judged, is run again as a new
attempt, and does not count against `attempts`; it does count against the trial's wall-clock
limit, which a string of interruptions cannot stretch (§4.12).

### 4.9 Identity of a test run; what was attached; carried state

- **A test run is never reused by identity.** The same seed with the same system gives another
  run. The ledger records each execution by trial, arm, seed, repeat and attempt; on resume a
  finished one is not run again, because it is that trial's own execution. Another trial never
  takes it.
- **A baseline is reused by identity**, as part 3 does.
- **What was attached** is recorded three ways, each marked for what it is: what the trial
  **claimed** (label, structured provenance, the digest of the declaration and of the options); what
  the runner **took itself** (digests of `sources`, of a container image it started, of the
  state handed in and received); what the system **reported** (the return card). WardSim can
  check none of the system's own claims, and the report says so.
- **Carried state.** `none` means each run starts with a system that remembers nothing of the
  last, and an empty folder does not make that so: a service that stays up keeps its memory, its
  queued work and its database rows. So an arm treated as independent must say how it starts
  fresh (T11): the system **is** the staying `prepare` process, started anew for each run; or it
  declares a `reset` hook, which the runner calls before every `prepare`. A system that stays up
  and declares neither is refused by `check` (assumption t). The runner cannot see inside the
  system: the report says which was declared, as declared. `within-trial`: each run is handed
  what the run before wrote; the order is fixed and recorded; resume continues in that order;
  added seeds go after; repeats and parallel runs are refused. The runner records the digest in
  and out of every run. Bringing state in from another trial is deferred (§7). Runs are then not independent, and a paired interval over them would claim more than is
  known: the report gives the difference by seed in run order and the mean, and **no interval**
  (T11). An interval would need the whole ordered sequence repeated independently
  several times, which is not built (§7).

### 4.10 Pairs beyond a baseline; repeats

A trial has **arms** and **comparisons**. An arm is a run set with something attached or nothing.
A comparison is two arms.

- *Baseline against a system*: one arm with nothing, one with the system. Declared difference
  `attached`.
- *System A against system B*, and *one system with other options*: two arms, each attached. The
  judge already accepts a pair whose bundles differ only in `attached` and `attachOptions`.
- *Repeats of one seed*: `repeats: k` on an arm. The run-set index (`/2`) keys a run by seed and
  repeat. The judge averages an arm's repeats within a seed before pairing, and reports beside
  each measure the spread **within** a seed, which is how much the system differs from itself.
  An arm compared with itself across repeats is the noise floor a difference must clear.
  Which seeds count when a repeat is invalid: §4.8.

### 4.11 The trial specification and the trial record

**The specification** (`wardsim.trial/1`), by field: `name`; `simulator` (the command and the
content folder, as the calibrator names them); `judge` (the command); `standard` (optional, to
judge each arm against it too); `stack` (managed or given, and how the system reaches it);
`run` (manifest, configuration, overrides, start, warm-up, length, disruptions: the part every
arm shares); `seeds`; `arms` (each: `attached` or nothing, `repeats`); `comparisons`; `clock`
(tail, longest hold, default lease); `limits` (wall-clock per run, per trial; `minimumSeeds`;
`attempts`; what a hold limit does); `markers` (thresholds).

**The record** (`<spec folder>/trials/<name>/`):

```
trial.yaml            the specification as run
provenance.json       the runner's version, the simulator build, the configuration and whether
                      its calibration is stale, the judge's identity, what was attached (§4.9)
plan.json             what was to be run and the estimate (§4.12)
ledger.json           every execution: arm, seed, repeat, attempt, outcome, bundle, times
arms/<arm>/index.json           the full run-set index;  pairs/<a>-vs-<b>/{a,b}.index.json as judged
runs/<arm>/seed-<n>-r<k>-a<j>/  run-card.json, outcome.json, the kept fields of the return
                                card, where the bundle is
judgements/<a>-vs-<b>.json, markers/, report.md
kept/                 only if asked (`keep:`): the system's output, return cards as written
```

**What may be kept, and what may not.** Each contract marks its fields: *kept* or *run-time
only*. The specification holds no secret: a credential is always the **name** of an environment
variable; an address with a user name, password or query in it is refused by `check`; headers
for an `http` hook are given by variable name. The run card on disk leaves out every run-time
field. The system's standard output and error are **not kept** by default: a token printed to
them would enter the record. `keep: [output, return-card]` keeps them under `kept/`, which the
report never quotes and `.gitignore` in the record excludes.

**The viewer.** A test run can be watched while it runs: the viewer already follows a run in
progress over the observer's stream. With `--viewer` the runner starts it and prints the address.
Afterwards a run plays back from its bundle with the markers the judge wrote, and the
specification's trace link form fills the viewer's link to the system's trace.

### 4.12 Long trials

- **Cost before running.** `wardsim-trial plan` lists every run, which baselines exist already,
  and an estimate. The baselines are run first, so the estimate for each test run is **counted
  from its own baseline bundle**: the instants that publish something followed, times the tail,
  plus the stack's measured time per simulated day. That is a floor; the system's thinking is
  added from the first test run once it has finished. `--yes` skips the question.
- **Stop and resume.** A `STOP` file in the record, or an interrupt, ends the trial after the
  run in hand is stopped cleanly (`stop` is sent with `abandoned`; that execution is recorded and
  not judged). `resume` continues from the ledger; nothing finished is run again.
- **After a crash.** The ledger is written ahead: an attempt gets an **attempt id**, saved
  before anything is asked of the stack, and each step is saved as it is passed (intended,
  made, prepared, started, ended, closed). `POST /api/sim/runs` takes the attempt id and is
  **idempotent by it**: asked twice, it answers with the same run. `GET /api/sim/state` gives
  the attempt id of the run in hand. On `resume` the runner reconciles each attempt not
  `closed`: if the stack holds it, the runner stops it and drains; its outcome is
  `interrupted`, whatever point it had reached, because nobody watched it to the end; it is
  run again as a new attempt. The one exception is an attempt whose `ended` step and outcome
  were saved and only the closing was not: that is completed from what was saved. A run on the
  stack whose attempt id is not this trial's is **never** stopped, reset or wiped: the runner
  says whose it is and stops.
- **What a trial is pinned to.** When its first run is made the runner saves a **pin**: the
  simulator build; for each arm the digest of the effective run specification without the seed
  (which covers the content packages by hash, the resolved parameters, start, warm-up, length,
  disruptions, the clock settings, and the digest of the attachment's declaration and options),
  **and the digest of the manifest as the run set resolves it**, because the effective
  specification leaves some manifest fields out (`memory.answered_messages_kept`, for one:
  `REVIEW_PART3.md` §6);
  and every digest the runner took itself (sources, images, state handed in). `resume` and
  `add-seeds` work the pin out again first and **refuse to add runs to a trial whose pin has
  changed**, naming what differs; such runs belong to a new trial. The judge is not pinned: a
  changed judge judges every kept bundle again, together.
- **Add seeds later.** `add-seeds` runs only the new ones, on every arm, and judges again. A
  trial's identity leaves out its seeds, limits and repeats. The report says which seeds came
  later. What must not have changed is the pin, above.
- **A wall-clock limit** per run and per trial (§4.8).

### 4.13 The report

In this order, and the order is the point (rule 8):

1. **What was run**: seeds asked for, judged, left out and why; **completion by arm**; degraded
   runs; that every comparison is of the seeds valid on both sides; what was attached,
   with claims marked unverified; the configuration and whether its calibration is stale; carried
   state.
2. **Did the hospital do the same work?** The throughput measures (§19.1): operations done,
   emergency patients seen, admissions and discharges a day, with their differences. And **every
   measure available on one side only** (§19.2). If any of these moved, a line says that the
   outcomes below must be read against it, above everything else.
3. **Guards that moved the wrong way**, then the other guards.
4. **Outcomes.**
5. **What nothing moved**, and what could not be compared and why.
6. **How much the system differs from itself**, if there were repeats.
7. **What it cost**: wall time by run, time held, leases, requests by kind.

Section 7 counts requests by kind, from the log. It is about load on the run, not about how the
system works; the judge still measures outcomes only.

### 4.14 The sample system

**`samples/early-beds/`**: the audit's `bed-early` lever (`scripts/levers/flood_service.py`,
`once_each: true`, run set `docs/full-hospital/findings/levers/runsets/bed-early.yaml`), rewritten
as a separate program. The audit measured (`findings/levers/results.md`), over seeds 11–15 with
14 days warmed and 7 measured, on the build before the merge: 3,867 tasks, all with effect; boarding +4,280 minutes, left unseen +57 points, ward
occupancy +23 points, and imaging turnaround "better" because the emergency department did less.
It needs nothing but the record, it is cheap (about 110 writes a simulated day), and its effect
is too large to miss.

What it is, so that it uses the whole contract:

- A staying process started by a `prepare` command, standard library plus an HTTP client and a
  token library. It imports nothing of WardSim's. It makes its own key pair at `up` and writes
  the public half where its declaration says the keys are.
- At `prepare` it reads the record to find the unit and the patients already there (the names of
  the unit prefix and the service come from `options`, as the audit's did), then says ready.
- A **dispatcher** identity follows the stream for encounters created and sets a timer every
  fifteen simulated minutes (the lever's own round, so its writes fall at the lever's moments).
- For each new patient it makes a **case agent with an identity of its own**, minted mid-run.
  On the next round the case agent starts work, writes one task asking for a ward bed, finishes
  work, and is done. Every request carries the run id and a trace context.
- It keeps a small state file (how many runs it has seen) that changes nothing it does, to
  exercise carried state.
- At `stop` it writes a return card with its counts.
- It is deterministic given the same events. Its bundles, its report, its README's first line
  and its trial's name carry the words "test instrument: harms on purpose" (T8).
- Beside its full trial it has a **short one** (two seeds, a short warm-up, two days measured)
  that finishes in minutes: the guide's first tutorial.

**Checked against the in-process result.** The audit's bundles and its baseline index were not
kept (the run sets name `working/levers/baseline.index.json`, which is gone), so the audit's
`baseline` and `bed-early` run sets are run again in process on this build (`attached: [script]`,
with the baseline path pointed at the new index), and the sample's trial is run on the stack, both against the same baselines. The
sample passes when it writes about as many tasks (within 5%), every measure the lever moved moves
the same way with intervals that overlap, and the new report's section 2 shows the hospital did
less. The digests will not match and are not expected to: the request ids differ.

### 4.15 The guide

`docs/full-hospital/ATTACHING.md`, for someone building an agent system: what a trial is and what
it will and will not tell you; the declaration, by field, with a launched example and a service
example; the run card; the lifecycle, with what each moment is for; identities, with a token
minted in a few lines in two languages; the clock (leases, the tail, following, "seen", timers,
the hold limit) and what each costs; the correlation convention; carried state; what makes a run
invalid; how to read the report; the sample, walked through; and what you cannot do. Every
request in it is exercised by a test, as the agent guide's are.

## 5. Sequence

H74 start → H75 live runs → H76 sameness and the stack → H77 identity → H78 correlation → H79
the clock → H80 the lifecycle → H81 the trial → H82 the judge's part → H83 the sample → H84 the
guide and the viewer → H85 release. H82 needs nothing of H75–H81 and **is built before H81**:
H81's repeats, its carried-state report and its report's order need it. Both stay in the
H80–H82 commit.

---

## Phase H74 — Start

**Do**
- *(Done at set-up, 15 December 2026, commit `9606b1a`: the branch `part-4-trial-runner` from
  `main`; `CLAUDE.md` says so; decisions T1–T15 and the assumptions in `DECISIONS.md` §32 and
  `ASSUMPTIONS.md`; §10's other entries moved.)*
- `trial/` as a workspace member with `wardsim-trial check <spec>`: loads and checks a
  specification, runs nothing. Two example specifications, a launched command and a service,
  under `trial/examples/`.
- Contracts: the attachment declaration, run card, return card, trial specification, run
  outcome, trial record; run-set index `/2` (repeat, outcome, health; `/1` still read). JSON
  Schema from `make schema`.
- Walls: `trial/` imports `wardsim_contracts` only; nothing else imports `trial/`; the scan of
  rule 2.

**Acceptance**
- The wall tests fail when a forbidden import or word is added, and pass without.
- `wardsim-trial check` accepts the two example specifications (a launched command, a service)
  and refuses, with the reason, one with a service and no `alive`, one whose `env`
  gives a value where a name belongs, and one whose comparison names no arm.
- Shipped runs unchanged.

## Phase H75 — Live runs from a run set

**Do**
- One path from run set and seed to run settings, used by `wardsim run set` and by the control
  face (§4.5): `manifest_for` moved beside `settings_from_manifest`, and `run_one`'s clock rule
  shared. `POST /api/sim/runs` accepts a run set, clock settings, attachments and an attempt id;
  it is idempotent by the attempt id, and the state gives it (§4.12).
- Making a run answers at once; the warm-up and opening record are made behind it; the state
  says when the run is made. The kept warm-up is used when its folder is set.
- The identity records labels, digests and, when attached, the clock settings.
- `ScriptedClient.start`'s docstring corrected with this engine change (`CHANGES_NEEDED.md`
  §19.12).
- A write before the clock starts is refused with its reason (assumption k).
- The engine's build on the observer's health; the bundle download.
- `openapi.json`, the control page of the guide, `CHANGELOG.md`.

**Acceptance**
- A run made live from a run set with a warm-up, overrides and a disruption has the same run
  specification digest as `wardsim run set` predicts for it.
- Making a run with a 28-day warm-up answers in under a second and the run is made later.
- A write between made and started is refused, and the record does not hold it.
- A run made the old way (manifest, seed, configuration) is byte for byte what it was.
- Created twice with one attempt id, the second answer is the first run; the state names the
  attempt id.

## Phase H76 — The same run on the real stack; the stack itself

**Do**
- The runner's stack (§4.6): its compose file under `trial/`, project name and volumes of its
  own, up and down by the runner; and the same four as plain processes.
- **Prove sameness on the real stack**: with the broker and the FHIR server running, a run with
  nothing attached, made through the API from a run set, has the same simulation digest as the
  no-services run. For the fixture hospital, and for the conditions hospital with a warm-up, on
  three seeds, with the default tail and with none.
- Known risks, each checked: reads of `/fhir` are simulation entries, so nothing the runner or
  the viewer does may read it during a baseline; the FHIR server as the record's store against
  memory (versions, ids, batches); the engine in a container against the host (the build must
  match, and the digest must); events the broker refuses.
- If they differ, find and remove the cause. If a cause cannot be removed, say so at the top of
  `PROGRESS.md` and switch baselines to the stack, with the tail off (T15).
- **The gate, in the runner.** Equivalence is established for a build and a configuration, not
  once for all. Before a trial's first test run the runner makes one run on the stack with
  nothing attached, for the trial's first seed, and requires its simulation digest to equal the
  headless baseline's. It records the result in the trial record. If they differ, every
  baseline of that trial is run on the stack, and no headless baseline, cached or new, enters
  its comparisons. Built here as the runner's check of one seed; wired into the trial, and its
  fallback tested, in H81, which has trials.
- Clean between runs: the stored stream emptied; the time to empty HAPI after a two-week run
  measured; the container recreated instead if that is faster.
- Time one two-week conditions run on the stack with nothing attached and no follower.

**Acceptance**
- The sameness test passes on the real stack for both hospitals, or the fallback is in use and
  recorded.
- The runner's check of one seed reports "same" for an unchanged engine and "differs" for an
  engine patched in a test to differ.
- Two runs one after the other: the second's record and stream hold nothing of the first.
- The boundary, tested **from the attached system's side** (a container on the network a
  launched system gets, and a plain process on the host): the API answers; the FHIR server and
  the broker cannot be reached at all; a call with no credential is refused; a table identity
  with the role `agent` is refused on every operator's and observer's endpoint (signed agent
  tokens come in H77, which checks the same). With the event-only login on, that
  login can read `wardsim.event.>` and is refused `wardsim.ctrl.>`, `wardsim.query.>` and
  every other subject.
- The development stack's containers and volumes are untouched (checked by listing them before
  and after).
- The timings are in `PROGRESS.md`.

## Phase H77 — One identity per agent

**Do**
- Signed tokens checked against an attachment's declared issuer and keys (§4.3), in the API's
  identity and carried to the engine as today's caller is. What an issuer is trusted for comes
  with the run and is gone when the run is.
- The actor in the log is `<label>:<agent id>`. Timers and leases carry it.
- Nothing that makes a key or a token for a system: the fakes in the tests make their own.
- The Keycloak profile brought up under the runner's project name, with one client, for the
  acceptance below.
- `X-Request-ID` to HAPI, if 7.4.0 honours it; else noted and dropped.
- The agent guide's identity section; `DEPENDENCIES.md`.

**Acceptance**
- A thousand subjects, two hundred of them first seen mid-run, each write in the log under its
  own actor; no call was made to register any.
- Refused, each with its reason: an unsigned token, one signed by another key, an expired one,
  one whose issuer is not an attachment of this run, one claiming a role.
- Three issuers accepted by the same check with no code between them: a key pair a fake system
  made itself, a key address served by a fake provider, and the Keycloak of the compose file.
- A key made after the run was made, and a key rotated mid-run, are both accepted.
- A search of `trial/`, `services/` and `shared/` finds nothing that creates a private key or
  signs a token outside tests.
- A token of the attachment cannot call an operator's or an observer's endpoint.
- The table still works alone, and the development default is still open; a service started
  for a trial stack refuses a caller with no credential (H76).

## Phase H78 — Correlation

**Do**
- The run stamp, required of an attachment's identities, and its refusal; a stream bound to
  its run; the gateway's drain at a run's end; trace context on control calls; the operator's
  notes; `Last-Event-ID` on the stream; an identity on the stream (§4.4).
- The convention, written in the agent guide and tested: every identifier in the table is
  produced by a test and found where the table says.

**Acceptance**
- From a bundle and a fake system's log alone, a script joins every write to the agent that made
  it, the event that woke it and the trace it belongs to, with none left over on either side.
- From a process left over from the last run, with a token still valid: a request stamped for
  the last run, and one with **no stamp**, are both refused in the next; its stream was closed.
- A write held up between the FHIR server and the engine while the run ends and the next is
  made is undone before the record is emptied, and the next run's record and log hold nothing of
  it.
- A follower that drops and reconnects with its last event id misses nothing and sees nothing
  twice.
- Notes are in the log and the simulation digest is unchanged by them.

## Phase H79 — The clock when attached

**Do**
- Measure the delay from publish to a follower's `work/start` arriving, on the stack, over the
  stream and over NATS. Record the floor for the tail.
- Following (§4.7, 2): the declaration and `?subject=`; the clock waits only after what is
  followed; nobody following, no wait.
- The sequence a lease answers, required of an attachment's identities; the late-lease entry;
  the count of late leases in the bundle's clock entries.
- The table of §4.7 measured, not computed, for one simulated day. **Then the gate (T7)**: a
  fake system that behaves as the sample will (follows encounters created, a round every
  fifteen minutes, one write for each new patient) runs seven simulated days on the real stack
  with filtering on, attached and started by the test itself (the runner's lifecycle is H80). Recorded in `PROGRESS.md`: the wall time, the share of it spent in tails,
  and the late leases at the default tail.
- **Only if the gate is passed** — "Seen" (§4.7, 3): followers by stream, each with its id; the
  acknowledgement that names its follower, is safe to repeat and starts leases in the same step;
  a lease kept and ended by another identity of the attachment; a follower that drops and
  returns; one that stops answering. If the gate is not passed, this is not built, the numbers
  say why, and the "seen" acceptance lines below do not apply.

**Acceptance**
- With nobody following, a run on the stack waits on no tail and has the baseline's digest.
- With a follower of one subject, the clock waits only after instants that published it
  (counted from the log).
- A lease from an attachment's identity with no sequence is refused; one from the table is
  not.
- The gate's numbers are recorded and the decision follows the rule of T7.
- *If "seen" is built:* a follower that answers in 20 ms costs about that per instant; one that
  stops answering costs a full tail each time and is named.
- *If built:* an acknowledgement sent twice, the second after the lease it started has been
  finished, starts and renews nothing (from the clock's log). An acknowledgement naming another
  follower's id, or none, is refused.
- *If built:* a dispatcher acknowledges an event with a lease for another agent, which does the work a
  second later and ends the lease: the clock did not move in between (from the clock's log).
  The same with an empty acknowledgement and a separate `work/start` shows the gap: the lease
  is written as late.
- *If built:* a follower that drops, misses three events and returns with its last event id is
  waited for again, under a new follower id; nothing is lost or seen twice; the drop is in the log.
- A lease that arrives after its time to live has run out, and one whose `after` instant the
  clock has left, are each counted.
- A deliberately short tail produces late leases, and they are counted.
- Agents can still not move the clock: a "seen" for a sequence not yet published is refused, and
  one from an identity that follows nothing is ignored.

## Phase H80 — The lifecycle

**Do**
- The runner drives one test run (§4.2): make, prepare, ready, start, watch, stop with grace,
  close. Both forms of each hook. `up` and `down` once a trial.
- Every outcome of §4.8, each from a fake system that behaves that way: never ready, exits
  mid-run, stops answering `alive`, holds a lease past the limit, never calls, ignores `stop`.
- Secrets: `env` passed by name; the run card on disk has none. A fake system is given a
  marked secret and puts it everywhere it can: its standard output, its standard error, its
  return card's notes, **its return card's version, claims, commit and image fields**, a trace
  link's query, an address with a password; and the specification's own free-form version and
  claims hold one too. A search of the whole
  record for the mark finds nothing by default, and finds it only under `kept/` when the
  specification asks for output, return cards and claims. A commit or image field that does not
  have its form is dropped and said to have been. (The whole record is H81's; here, the run's
  own folder of it and everything the runner logs.)
- Stopping a launched system ends its whole process group, on any exception too (part 3's
  calibrator did not: `REVIEW_PART3.md` §6).

**Acceptance**
- Each fake gives exactly its outcome, the run is stopped and closed, nothing is left running
  (processes and containers listed), and the next run starts clean.
- A system on another address, reached only by HTTP, runs a whole run.
- A system that takes five minutes to prepare delays only the clock's start.

## Phase H81 — The trial

**Do**
- `plan`, `run`, `resume`, `add-seeds`, `judge`, `report` (§4.11, §4.12). The ledger. The
  estimate from the baseline bundles. Arms, comparisons, repeats (§4.10). Carried state (§4.9).
  The pair's indexes with only the seeds judged. The record.
- Judging each arm against a standard, if one is named.
- `interrupted` (§4.8): the runner is killed mid-run; `resume` reconciles from the ledger.
- The gate of T15 (H76) before the first test run, and its fallback.
- From outside the checkout: the specification's own folder is the root of every path.

**Acceptance**
- With a fake system: a trial of five seeds runs unattended to a report. Stopped after two and
  resumed, it runs three more and nothing twice. Two seeds added later run only those, on both
  arms.
- A seed whose test run was `lost` is left out on both sides and is the report's first line.
  Two valid seeds give `incomplete` and no judgement.
- A against B, and one system with two option blocks, each give a judged pair. Three repeats of
  one seed give the spread within the seed.
- Carried state: the digest out of run k is the digest into run k+1; a repeat or a parallel
  run with carried state is refused; its report has differences and no interval.
- Crash recovery, with the runner killed at each of these points: after the stack accepted the
  create and before the ledger saved the run id (resume finds the run by its attempt id, makes
  no second one, closes it as interrupted and runs it again); after the run ended and before
  the ledger was closed (completed from what was saved, not run again).
- On a given stack holding someone else's run, the runner stops with that run untouched.
- Killed mid-run and resumed: the attempt is `interrupted`, run again, not counted against
  `attempts`, and nothing of the system is left running.
- The gate: with an engine patched in a test to differ, the trial runs its baselines on the stack
  and its comparison holds no headless bundle.
- The pin: after the first two seeds, each of these makes `resume` and `add-seeds` refuse,
  naming it: a changed content package, a changed clock setting, a changed option block, a
  changed source file of the attachment, a changed image. A changed judge judges all seeds
  again.
- Three repeats asked for and one timed out: the seed is left out of that arm, the completion
  table shows 2 of 3, and the comparison is headed with the seeds it is of.
- The whole of it runs from a folder outside the repository, copied there by the test.

## Phase H82 — The judge's part

**Do**
- §19.1: throughput measures (operations done, emergency patients seen, admissions, discharges,
  a day) in the judge's definitions, as counts the existing forms give.
- §19.2: a pair's judgement marks a measure available on one side only, with which side.
- §19.5, §19.6: `dues-dropped-per-day` counts what dues write; the interruption guards are
  inactive when nothing bound can interrupt.
- Repeats: averaged within a seed, for seeds whose repeats are all there; the within-seed
  spread reported. A pair marked as of dependent runs is given differences and no interval.
- The pair report in the order of §4.13, sections 2–6. The runner adds 1 and 7.
- `JUDGE.md`; the judge's version and measures digest change, so old judgements are not reused.

**Acceptance**
- The audit's bundles were not kept, so its `baseline`, `mark-or` and `bed-early` run sets are
  run again in process on this build (`attached: [script]`; their `declaredDifference.baseline`
  pointed at the new index). Those bundles serve H83 too.
- On the `mark-or` pair the report's first finding is that no operation was done, and
  the theatre measures are named as available on the baseline only.
- On `bed-early`, "emergency patients seen" falls and the imaging turnaround's improvement sits
  under the line saying so.
- Judgements of standards are unchanged except for the measures added.

## Phase H83 — The sample system and its trial

**Do**
- `samples/early-beds/` (§4.14), with its `trial.yaml`, its README and the wall test that it
  imports nothing of WardSim's.
- The audit's lever in process on this build (H82's `baseline` and `bed-early` bundles). The
  sample's trial on the stack. The comparison, written to
  `docs/full-hospital/findings/H83-sample.md`.

**Acceptance**
- The checks of §4.14 pass, or what differs is explained and recorded.
- The sample used every part of the contract: the bundle's log shows more than one actor, some
  first seen mid-run; leases, timers, a follower; the record holds a run card, a return card and
  a state digest in and out.
- The trial was run from the sample's own folder with one command and no other setup beyond a
  stack.

## Phase H84 — The guide; watching a test run

**Do**
- `ATTACHING.md` and the guide's page (§4.15), every example tested. `TRIALS.md` rewritten
  around the runner; the hand-made way kept as an appendix.
- `--viewer`; the trace link from the return card; the markers.

**Acceptance**
- A second fake system, written from the guide alone by copying its examples, attaches and runs.
- A test run is watched live in the viewer, and plays back afterwards with its markers.

## Phase H85 — Documents, release, hand-over

**Do**
- `ARCHITECTURE.md` (the fourth outsider), `PROGRESS.md`, `CHANGELOG.md`, version 0.9.0,
  `REVIEW_PART4.md` with what was assumed and what was found, `CHANGES_NEEDED.md`.
- `make ci`.

**Acceptance**
- `make ci` green. Nothing pushed, merged or tagged.

---

## 6. What this part does not do

- It builds no agent, and nothing with a model. The sample is a blunt program.
- It does not monitor, measure or price what is attached: no tokens, no cost, no latency of the
  system's own parts. The system does that itself and joins by the convention.
- It does not check that an attached system is honest: that it read only the record, used only
  the stream, or did not know the seed. It records claims as claims.
- It does not run seeds in parallel, or several runs in one engine.
- It does not add levers. What an agent can change is what the audit found (§19.3–§19.10 stay
  open).
- It does not make the simulator judge, and puts no judgement in the viewer beyond markers.
- It does not publish the runner anywhere.

## 7. Open points for the review

- Whether "seen up to N" should become the only way, and the plain tail go; or, if H79's gate
  was not passed, whether it is built at all.
- Bringing carried state in from another trial (deferred, T11), and intervals for carried-state
  trials by repeating whole independent sequences of runs.
- Whether the record should say who wrote (assumption l).
- Parallel seeds, once a real system shows what a trial costs.
- Whether a trial should be able to stop early when a guard is plainly breached (it would save
  hours, and it is a judgement made mid-trial).
- Whether trial records should be kept in a known place and compared across time (the same
  system, month by month).
- A sample that helps, once there is a lever a record-only system can pull (§19.10).

## 7a. What the review of 15 December changed

An independent review of the plan and the source, checked against the code before each change.

| Found | Checked | Change |
|---|---|---|
| A trial stack had no real boundary: the open default makes an anonymous caller the operator, and the compose file publishes the FHIR server and the broker | `identity.py` (`ANONYMOUS_OPERATOR`), `compose.yaml` ports: so | Rule 4a; §4.6 "A real boundary"; assumption m rewritten; H76 tests it from the attachment's side |
| An optional run stamp leaves the next seed open to a left-over process; a write in flight can land after the record is emptied | The stamp was optional in the draft. The engine already refuses a write from an ended run and the gateway undoes it (R2-3), but the FHIR server is written first, so the window is real | The stamp is required of an attachment's identities (assumption p); streams are bound to a run; the gateway drains before the next run; H78 tests both |
| Crash recovery was undefined | The draft covered only a clean stop | Attempt ids saved ahead, an idempotent create, reconciliation on resume, `interrupted`, never touching another's run (§4.12); H81 tests two crash points |
| "Seen up to N" left a gap before the lease; late leases could not be counted | `work/start` takes an id and a time to live only: so | The acknowledgement starts leases in the same step; followers defined by stream; `after` on a lease (§4.7); H79 tests the hand-off, a reconnect and a late lease |
| The record could keep secrets through output, return cards and links | The draft stored the return card unread and the system's output | Fields marked kept or run-time only; output and free text opt-in and apart (rule 4, §4.2, §4.11, assumption s); H80's test widened |
| No rule for an invalid repeat, or for dependent runs | So | A seed needs all its repeats; completion by arm; comparisons headed as conditional; no interval with carried state (assumptions q, r) |
| Resume and add-seeds pinned only the build | So | The pin (§4.12); H81 tests each thing that must refuse |

## 7b. What Sam's answers and the second review of 15 December changed

| From | Change |
|---|---|
| Sam: all ten questions answered | Q1–Q10 are decisions T6–T15; assumptions b–i, q, r are gone |
| The clock (T7) | "Seen" is gated on a real-stack measurement in H79; an acknowledgement names its follower and is safe to repeat; every lease from an attachment says which sequence it answers (§4.7, H79) |
| Carried state (T11) | `none` requires a fresh process or a reset hook; `from: <trial>` removed (§4.2, §4.9, assumption t) |
| The stack (T12) | A supplied stack must be declared dedicated; what cannot be verified is reported as declared (§4.6) |
| Baselines (T15) | The runner establishes equivalence per trial before using a headless baseline (H76) |
| Failed runs (T9) | A runner's interruption is verified from the ledger and stays inside the trial's wall-clock limit (§4.8) |
| The sample (T8) | Labelled in more places; a short trial as the first tutorial (§4.14, H84) |
| A gap the review found: free-form version and claims were kept by default | Only structured provenance is kept; the rest is opt-in; the secret test plants a credential there too (§4.2, assumption s, H80) |

## 8. What depended on how the merge came out — settled

Checked on `main` at `a9e7264` (15 December 2026). Part 3 and the lever audit are both merged
(PR #2): the audit's branch merged part 3 into itself (`18ea20f`), `part-3-judges-calibrator` was
fast-forwarded to it, and the PR then took two fixes (`b60300d`, §20.1, and `154069e`). Both
branches are ancestors of `main`.

| What | The draft assumed | Found | What changed in the plan |
|---|---|---|---|
| `attachOptions` in a run's specification and in the judge's allowed differences | Merged | **Merged.** `effective_run_spec` (`host.py`) adds `attachOptions` only when something is attached; `pairs.py` `ALLOWED["attached"]` is `("attached", "attachOptions")` | §4.5 says where each goes: `attachOptions` is in the effective run specification, not a field of the identity of its own |
| `attached: [script]` | Merged, kept as an in-process test instrument | **Merged** (`runner.py` `SCRIPT`, `ATTACHABLE`) | None |
| The kept warm-up, `WARDSIM_WARM_UP_CACHE` | Merged | **Merged** (`warmup.py`, opt-in, keyed by build, packages, manifest and seed) | H75's "kept warm-up" stays; §4.5 says the stack's engine must be given the folder |
| `findings/levers/` run sets and results | Merged at those paths | **Merged** under `docs/full-hospital/findings/levers/` (`runsets/`, `results.md`). The audit's bundles and baseline index were under `working/levers/` and are **not** kept | §1, §4.14, H82 and H83: the `baseline`, `mark-or` and `bed-early` run sets are run again on this build |
| `CHANGES_NEEDED.md` §19 and its numbers | §19, as on the audit's branch | **§19, unchanged** (19.1–19.12). §20 was added by the review of PR #2; planning's own finds are §21 | None |
| The audit's build predates the livelock fix | The lever is run again on the merged build | So: the audit's runs were made on the build before (§19.12) | None |
| `DECISIONS.md` ends at 347 in §29; the version is 0.8.0 | This part is §30 | **348 in §31** (§30 is the audit, L1–L7; §31 the freeze); the version is **0.8.0** | The entries are §32, 349–373; release 0.9.0 stands |
| H71–H73 finish before this starts; a national calibrated configuration exists | The guide's main example names it | **No.** Part 3 is frozen part-done (decision 348): no national configuration is committed (`content/configurations/` holds only `community-200-conditions-us-california`), and H73 was not started | The examples use the uncalibrated conditions manifest, as the audit did, and say so. `TRIALS.md` is as H71's hand-run trial left it |
| `TRIALS.md` as part 3 leaves it | Rewritten in H84 | Part 3 left it unfinished and says it should describe the trial runner (`REVIEW_PART3.md` §6) | None: H84 rewrites it |
| The scripted client's docstring (§19.12) | Corrected with H75's engine change | Still uncorrected (`scripted_client.py`) | Put in H75's **Do** |
| *(new)* Only completed runs are reused or judged (§20.1) | — | `identity.json` carries `completed`; the run cache and the judge refuse `completed: false` | §4.8 says so |
| *(new)* What part 3 left (`REVIEW_PART3.md` §6) | — | A stopped calibrator leaves its runs going; some manifest fields are outside a run's identity; §20.2–20.3 are open calibrator issues | H80 ends a system's process group; §4.12's pin adds the manifest's digest. §20.2–20.3 touch only the calibrator and are left to part 3's resumption |

## 9. What was measured or checked for this plan

- Observable instants: 1,707 a simulated day (audit baseline, seed 11, build `…07cbe960`),
  counted from the bundle's log by distinct simulated time; the breakdown of §4.7 the same way.
  Made on the audit's build, before the merge; a rate of events, so taken as still true.
- **Read again in the code on `main` at `a9e7264`**, not run:
  - Run creation: `RunCreateRequest` (`models.py`) and `run_create` (`control.py`): with a
    manifest, only a seed and a configuration or packages; the warm-up is made inside the call;
    the API gives it `_TIMEOUT` = 10 s.
  - `settings_from_manifest` is in `control.py` and already used by `runner.run_one`;
    `manifest_for` and `choose_configuration` are in `runner.py`; `run_one` sets the clock to
    `UNATTENDED` when nothing is attached.
  - Identity: `effective_run_spec` (`host.py`) has `attached` and, when attached,
    `attachOptions`, and no clock; `BundleIdentity` (`bundle.py`) has `attached` and `completed`.
  - Contracts: `wardsim.run-set/1` (with `attached`, `attachOptions`, `parallel`,
    `declaredDifference`) and `wardsim.run-set-index/1`, whose `RunOutcome.status` is `ran`,
    `reused` or `failed` and which keys a run by seed only.
  - `judge/wardsim_judge/pairs.py`: `ALLOWED`, `COMMON` (the run sets' `manifest`, `seeds`,
    `length`, `start`, `warm_up` must match), the same seeds required on both sides; no repeats.
  - Identities are a table read from `WARDSIM_IDENTITIES`; an empty one makes every caller
    `ANONYMOUS_OPERATOR`; the roles are `operator`, `agent` and `observer`.
  - `GET /api/stream` takes no identity and follows core NATS; the JetStream stream
    `WARDSIM_EVENTS` is made once at the engine's start and never purged.
  - `traceparent` is kept on gateway reads and writes, not on control calls.
  - A write while a run is made and not started is stored and not applied (`gateway.started`,
    `host.is_live`); a write from an ended run is refused after HAPI has stored it (`_stale`).
  - `ClockSettings` (`clock.py`): tail 1.5 s, longest hold 600 s, default lease 120 s, tail
    after publish on. The conditions manifest sets the tail to 0 and the tail after publish off.
  - The observer's health has no build; the build is `build_identity()`, a digest of the
    simulator's source, so a stale image is another build.
  - `deploy/compose/compose.yaml`: HAPI 7.4.0 on Postgres; the ports of Postgres, HAPI, NATS
    and its monitor, the API, the UI and Keycloak published; Keycloak 26.0 under the `identity`
    profile.
  - The both-ways test of H62 (`test_run_sets.py`) uses the fixture hospital, memory and no
    broker.
- **Not checked**: that HAPI 7.4.0 honours `X-Request-ID`; how long HAPI takes to empty; that
  HAPI runs on its built-in H2 database with the compose file's settings; the stream's delay;
  that sameness holds on the real stack. Each is a phase's first task.

## 10. Entries — moved

At set-up (commit `9606b1a`) the entries this section held went to:

- **`DECISIONS.md` §32**: T1–T15 as **[D]** (349–363); the assumptions of §3 (a, j, k, l, m,
  p, s, t, n, o) as **[A]** (364–373).
- **`ASSUMPTIONS.md`**: the same ten assumptions, 229–238.
- **`PROGRESS.md`**: part 4 planned, not started.
- **`CHANGES_NEEDED.md` §21** "Found while planning the trial runner": the seventeen items, as
  21.1–21.17, each with the phase it is planned in.

## 11. What the check against `main` changed (15 December 2026)

| Found | Change |
|---|---|
| H76's acceptance tested the runner's T15 gate on a trial, which H81 builds | H76 builds the one-seed check; H81 wires it into the trial and tests the fallback |
| H76's boundary test used an agent's signed token, which H77 builds | H76 uses a table identity with the role `agent`; H77 checks signed tokens |
| H80 tested `interrupted` and `resume`, which need H81's ledger | Moved to H81 |
| The attempt id and the idempotent create were in §4.12 and in no phase's **Do** | H75 |
| H81's repeats and carried-state report need H82's judge | H82 is built before H81 (§5) |
| H74's acceptance named two example specifications nothing made | H74's **Do** makes them |
| The audit's bundles were not kept | H82 runs the audit's run sets again; H83 uses them |
| The draft's facts on run creation, the shared function, the clock rule, the ports, the stored stream and where `attachOptions` lives | Corrected in §4.4–§4.6 |
| A stopped calibrator leaves its runs going; the effective specification leaves some manifest fields out (`REVIEW_PART3.md` §6) | H80 ends the process group; the pin adds the manifest's digest (§4.12) |
| Decision numbers, sections and paths | §1, §8, §10 |
