# Control and observer reference

The HTTP endpoints outside FHIR. The full reference is the service's own OpenAPI document,
generated from the code and kept beside this guide:

- [`reference/openapi.json`](../../reference/openapi.json) — regenerate with `make openapi`; a
  test fails if it is out of date.
- Served live at `/docs` and `/openapi.json`.

## Who may call what

| Prefix | Who | What |
|---|---|---|
| `/fhir/…` | any identity | The record, through the gateway |
| `/api/stream` | any identity | The event stream |
| `/api/sim/work/start`, `/api/sim/work/finish`, `/api/sim/timers`, `/api/sim/clock/reading` | any identity | Hold the clock while working; be woken at a simulated time; read the clock |
| `/api/sim/state`, `/api/sim/clock`, `/api/manifests`, `/api/events` | anyone | The run's state, the clock, the run manifests on offer, and recent **observable** events |
| `/api/sim/runs`, `/api/sim/start`, `/pause`, `/resume`, `/stop`, `/reset`, `/clear`, `/clock` | the operator | Create and control a run |
| `/api/observer/…` | the operator and observers; **never agents** | Runs, the whole log, the truth, the record as the engine holds it, measures, where the record differs from the truth, and the simulator's own health |

## The operator's sequence

1. `GET /api/manifests` — the run manifests on offer.
2. `POST /api/sim/runs` with `{"manifest": "<name>"}`, and a `seed` to fix the luck. A manifest
   that names a snapshot starts from it; make it first with `wardsim run warmup <manifest>`.
3. `POST /api/sim/start`.
4. `POST /api/sim/pause`, `/resume`, `/stop`; `POST /api/sim/reset` to drop the run.

**From a run set** (part 4, the trial runner): `POST /api/sim/runs` with `{"runSet": <a
wardsim.run-set/1>, "seed": n}` makes the run exactly as `wardsim run set` would make that seed —
its warm-up, length, start, overrides, disruptions and configuration — with the same run
specification digest. It may also carry `"clock"` (the clock a test run is made with, part of
its identity only when something is attached), `"attachments"` (for each label the run set
attaches: its issuer and keys, the digests of its declaration and options, what it follows) and
`"attempt"`, an id of the caller's. The answer comes **at once**, `{"runId", "attempt", "made":
false}`; the warm-up and the opening record are made behind it, and `GET /api/sim/state` says
`SEEDING` with `made: false` until they are, then `made: true` (or `error`). Asked again with the
same `attempt`, the answer is the same run, marked `again`, and no other is made. Between made and
started, a write through the gateway is refused (409): it would be stored and never seen.

The trial runner's other operator calls: `POST /api/sim/notes` (`{"note": …}` and any details)
writes a run-lifecycle entry into the run log, outside the simulation digest;
`POST /api/sim/drain` waits until no write through the gateway is in hand, so none lands in the
next run's record; `POST /api/sim/attachments/{label}/keys` hands in an attachment's public key
set when it is given as a file.

A run that ends leaves a **run bundle** on disk: its manifest and seed, the resolved parameters,
the whole log, the measures, and any snapshots. `wardsim run inspect`, `diff` and `replay` work on
bundles.

## The observer face

| Endpoint | What it gives |
|---|---|
| `GET /api/observer/runs`, `/api/observer/runs/{id}` | The runs there have been, and one run's summary and measures |
| `GET /api/observer/log` | The whole run log: truth, record, agent writes, clock, timers |
| `GET /api/observer/truth` | What is true in the world now |
| `GET /api/observer/record` | What the record says, as the engine holds it |
| `GET /api/observer/divergence` | Where the record says something other than what is true, now |

Each difference says which way the record went wrong (H38): `late` (written later than it happened), `wrong` (written with a plausible other value), `gap` (never written) or `local-practice` (written as the unit's habit has it — at its rounds). Only what the truth can check is ever compared: places, devices, staff availability, whether a patient is in; never who anyone is.
| `GET /api/observer/measures` | Neutral measures: counts, times, durations. No judgement |
| `GET /api/observer/health` | The simulator's own state, and its `build` (its version and a digest of its source): bundles pair only within one build |
| `GET /api/observer/runs/{run}/bundle` | A sealed run's bundle as a judge reads it (`identity.json`, `opening.ndjson`, `log.ndjson`, `manifest.json`), packed as `tar.gz`: for a trial runner whose stack is on another machine. `409` until the run is sealed |
| `GET /api/observer/stream` | Every log entry of the run in progress, as Server-Sent Events — truth, record, clock, agent writes — in the form a view-index chunk holds it. The observer's own stream: **closed to agents**, unlike `/api/stream` |
| `GET /api/observer/live` | The run in progress as of now: a keyframe and the record bodies of the hour still open. To join mid-run, subscribe to the stream first, then ask for this, and apply every streamed entry whose `seq` is greater than the key's |
| `GET /api/observer/playback` | The runs whose bundles have a view index, read from the bundles themselves — no engine needed. Each gives `runId`, `run`, `seed`, `finished`, `preparing`, `view`, and (0.10.1) `made` (when its manifest was written, UTC), `lengthSeconds` (the simulated span its view index covers, after any warm-up) and `ended` (`completed`, `stopped`, or `null` while not sealed); newest first |
| `GET /api/observer/runs/{run}/view/{path}` | One file of a run's view index (`index.json`, `catalogue.json`, `series.json`, `keys/<h>.json`, `chunks/<h>.json`, `record/<h>.json`, or a lookup shard): what a viewer needs to play a run back. Every file is sent `private, no-cache` with an `ETag`: it is asked for again cheaply and answered `304` while unchanged. The format is in the architecture document, §11 |

Measures are facts about a run. Nothing in WardSim compares them with a target.
