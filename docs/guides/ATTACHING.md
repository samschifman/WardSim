# Attaching an agent system to WardSim

For whoever builds an agent system and wants to know what it does to a hospital. WardSim is the
hospital; your system is attached to its runs by the **trial runner** (`wardsim-trial`), which
runs a baseline and your system on the same seeds, judges each pair and writes a report.

WardSim knows almost nothing about what you attach (decision T2): not what it is made of, how many
agents it has, how they are organised, or whether it has a model. It sees requests, each made by
an agent with an identity of its own, and it records them. Every example on this page is run by a
test (`services/api/tests/test_attaching_guide.py`), so none can drift from the runner.

## What a trial tells you, and what it does not

It tells you, for the measures a judge has, how the hospital differed with your system attached:
**first whether the hospital did the same work** (operations done, emergency patients seen,
admissions, departures), then the guards that moved the wrong way, then the outcomes. A system
that makes the hospital do less shows as shorter waits, so the report says so before anything got
better. It tells you how often your system's runs went wrong, and why.

It does not tell you whether your system is honest (that it read only the record, used only the
stream, or did not know the seed): what you declare is recorded as claimed and marked unverified.
It does not measure tokens, cost or the latency of your parts: you do your own monitoring, and
join your logs to WardSim's by the convention below.

## The declaration

A trial specification names arms; an arm with something attached carries a declaration
(`wardsim.attachment/1`). The runner starts, checks, stops and identifies your system by it, in
one of two forms: a **launched command** the runner holds for the run, or a **service** already
running, reached only by HTTP.

<!-- example: declaration-launched -->
```yaml
label: my-system
provenance:
  commit: 4f2a9c1
  sources: [my_system.py]
up:
  command: {argv: [python3, my_system.py, up]}
prepare:
  command: {argv: [python3, my_system.py, run], stays: true}
ready: {kind: line, match: '^READY$', timeoutSeconds: 120}
alive: {kind: process}
stop: {graceSeconds: 20}
options: {unit_prefix: ed-}
env: [MY_SYSTEM_SETTING]
identity:
  issuer: https://my-system.example
  keys: keys/jwks.json
follows:
  subjects: [wardsim.event.timer.my-system.>]
state: {mode: none, fresh: process}
```

<!-- example: declaration-service -->
```yaml
label: my-service
provenance:
  images: ["sha256:0000000000000000000000000000000000000000000000000000000000000000"]
prepare:
  http: {url: https://agents.example/wardsim/prepare, headers: {Authorization: MY_TOKEN}}
ready: {kind: url, url: https://agents.example/wardsim/ready}
alive: {kind: url, url: https://agents.example/wardsim/alive, intervalSeconds: 15}
stop:
  hook: {http: {url: https://agents.example/wardsim/stop}}
  graceSeconds: 30
identity:
  issuer: https://login.agents.example
  keys: https://login.agents.example/.well-known/jwks.json
state:
  mode: none
  fresh: reset
  reset: {http: {url: https://agents.example/wardsim/reset}}
```

| Field | What |
|---|---|
| `label` | Your system's name in this trial: the first part of every agent's name in the log |
| `provenance` | What the trial says was attached: a `commit`, image digests, and `sources` the runner takes digests of itself. A free-form `version` or `claims` are kept only under `keep: [claims]` |
| `up`, `down` | Once a trial: bring your own infrastructure up, and take it down |
| `prepare` | Once a run: the run exists, its record can be read, the clock has not started. A command may return (your system runs elsewhere) or stay (`stays: true`: it is your system) |
| `ready` | How the runner learns you are ready: the command returned, a URL answers (2xx), a file appears (the runner removes it before `prepare`, so the last run's file never counts), or a line on the staying process's output. And the longest it waits |
| `alive` | The staying process, or a URL polled. **Required for a service**: without it, one that died cannot be told from one that is thinking |
| `stop` | Once a run, with the reason (`ended` or `abandoned`) and `graceSeconds` to finish |
| `options` | Passed to you unread, in the run card. Its digest is recorded |
| `env` | Names of environment variables passed to your command. Values are never written down |
| `identity` | Whose tokens are yours: the `issuer` in their `iss`, and where your **public** keys are |
| `follows` | The stream subjects your system wakes on: the clock waits a moment after them |
| `state` | `none` (each run fresh: by a new process, or a `reset` hook) or `within-trial` |
| `keep` | `output`, `return-card`, `claims`: what more to keep, apart, in `kept/` |
| `parallel` | How many copies of your system can run at once, if you say. A trial with more lanes than that is refused |

**Run beside yourself (0.11.0).** A trial may make several test runs at once, each on a stack of its
own (`TRIALS.md`, *Seeds side by side*). The launched form above is the one that can: started for each
run, ready by a line, its keys made once by `up`. Take the API's address and the run's id from the run
card and nowhere else, and keep anything you write apart by run.

A secret is never a field: a header or a variable is always given by the **name** of an
environment variable, and an address with a user name, password or query is refused by
`wardsim-trial check`.

## The run card

At `prepare` your system is given a run card (`wardsim.run-card/1`): as a file whose path is in
`WARDSIM_RUN_CARD` for a command, or as the body of the POST for a service.

<!-- example: run-card -->
```json
{
  "contract": "wardsim.run-card/1",
  "trial": "my-trial",
  "arm": "system",
  "ordinal": 0,
  "attempt": 1,
  "run": "run-20270301-080000-a1b2c3",
  "api": "http://127.0.0.1:18000",
  "fhir": "http://127.0.0.1:18000/fhir",
  "stream": "http://127.0.0.1:18000/api/stream",
  "label": "my-system",
  "options": {"unit_prefix": "ed-"},
  "graceSeconds": 20
}
```

It does **not** hold the seed, the manifest, the configuration, the length or the calendar start
(decision T10). You find the hospital by reading the record, as the agent guide says. At `stop`, a
launched system writes its return card beside its run card (`return-card.json`); a service may
answer the stop with it. Only its `status`, a commit and image digests, and addresses stripped of
credentials are kept unless more is asked for.

**`ordinal` counts the runs with something attached that the trial has begun**, from 0, in the order
begun, over every arm, repeat, attempt and session. It is not the seed's place in the trial's list and
says nothing of the seed: with two lanes, whichever began first has the lower one.

### A test instrument told its baseline (0.12.1)

A trial may tell an arm which baseline run each of its runs is paired with (`tell: [baseline]` on the
arm; `TRIALS.md`, *An arm told its baseline*). **It is for a declared test instrument and nothing
else**: something with no judgement of its own, run to learn what acting on known cases would get. That
arm's card has one field more:

<!-- example: run-card-told -->
```json
{
  "contract": "wardsim.run-card/1",
  "trial": "my-trial",
  "arm": "hindsight",
  "ordinal": 1,
  "attempt": 1,
  "run": "run-20270301-080000-d4e5f6",
  "api": "http://127.0.0.1:18000",
  "fhir": "http://127.0.0.1:18000/fhir",
  "stream": "http://127.0.0.1:18000/api/stream",
  "label": "my-instrument",
  "options": {},
  "graceSeconds": 20,
  "baseline": {"digest": "c068a6271cdfa178e07a5b84cd13d3be32976940f35eee1ed5c82dd3b61b95c4"}
}
```

`baseline.digest` is the baseline run's simulation digest, exactly as a judgement of the pair gives it
under `judged[].digest` for the baseline of the same seed. The card still holds neither the seed nor a
path. **A card without the field means the arm was not told**; nothing else on a card says that the
option exists. The digest is of what happened in the run, so it changes when the run does: with
another seed, run specification or content, or a simulator that runs it differently. An instrument must
be ready for a digest it does not know.

The arm's figures are a reference and never a system's result. The trial's report and every judgement
of the arm say so.

## The lifecycle of one run

1. The runner makes the run from its run set and seed. The warm-up and the opening record are made;
   the clock is not running.
2. `prepare`, with the run card. Read the record for as long as `ready` allows. A write now is
   refused: it would be stored and never seen.
3. `ready`. If it does not come in time, the run is dropped (`not-ready`).
4. The clock starts. From here the runner watches the run, `alive` and the wall-clock limit.
5. The run reaches its end, or the runner stops it.
6. `stop`: you have `graceSeconds` to finish and write your return card.
7. The runner closes the run and writes its outcome.

## Identities: one per agent, minted as you need them

Sign a JWT per agent with your own key; WardSim checks it against the public keys your declaration
names. A new agent needs no call to WardSim. In Python:

<!-- example: mint-python -->
```python
import json, time
import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

key = ec.generate_private_key(ec.SECP256R1())  # yours; keep it to yourself
public = json.loads(ECAlgorithm.to_jwk(key.public_key()))
jwks = {"keys": [{**public, "kid": "k1", "alg": "ES256", "use": "sig"}]}  # keys/jwks.json

def token_for(agent: str) -> str:
    claims = {"iss": "https://my-system.example", "sub": agent, "exp": int(time.time()) + 3600}
    return jwt.encode(claims, key, algorithm="ES256", headers={"kid": "k1"})
```

And in JavaScript, with the `jose` library:

```javascript
import { SignJWT } from "jose";
const token = await new SignJWT({})
  .setProtectedHeader({ alg: "ES256", kid: "k1" })
  .setIssuer("https://my-system.example").setSubject(agent)
  .setExpirationTime("1h").sign(privateKey);
```

Send it as `Authorization: Bearer <token>`. The agent is named `<label>:<sub>` in the run log. A
token can never be the operator's or an observer's; one that claims a role is refused.

## The clock

Simulated time jumps forward when nothing is in hand. To hold it while an agent thinks, take a
**lease**, and say which event the work answers (`after`: the event's `sequence`). Every request
names the run:

<!-- example: work-start POST /api/sim/work/start -->
```json
{"id": "case-41/bed", "ttlSeconds": 60, "after": 1234}
```

<!-- example: work-finish POST /api/sim/work/finish -->
```json
{"id": "case-41/bed"}
```

<!-- example: timer POST /api/sim/timers -->
```json
{"at": 900, "topic": "my-system.dispatcher.round"}
```

What each costs on a trial stack:

- **A tail.** After an instant that published a subject you **follow**, the clock waits a short
  tail (the trial's `clock.tailSeconds`) so an agent can say it has started. With nobody
  following, no tail: so follow what you wake on, and nothing else.
- **A lease** holds the clock until it is finished or its time to live runs out, and a tail
  follows it. The same id renews it.
- **The hold limit** (`clock.maxHoldSeconds`): the longest one unbroken hold may last, in
  wall-clock seconds, counted from the first lease taken while the clock was free until no lease
  is in hand. It is one limit for everyone: overlapping leases from many agents, and a write in
  flight through the gateway, make one hold. **Renewals count towards it**: renewing a lease moves
  that lease's expiry, never the hold's start. Past it the clock abandons every lease in hand,
  writes `max_hold_reached`, moves on by at least one instant before it will hold again, and the
  run is `hold-limit`, which is not judged; or `ran-degraded`, which is, if the trial says
  `limits.holdLimit: count`. A system that waits on something slow, such as a model, should set
  the limit above the longest wait it will accept, **and set the run's wall-clock limit
  (`limits.runWallSeconds`) well above that**: one allowed hold must not use up the whole run
  (`wardsim-trial check` refuses a wall limit that is not above the hold limit).
- **A late lease**: one whose `after` event's instant the clock had already left. It is counted,
  and a run with late leases is `ran-degraded`: your agent missed its moment. A longer tail, or
  following the right subjects, is the remedy.
- **Timers** are free: waiting on one does not hold the clock.

### Setting the clock in a trial

Every test run is made with the trial's `clock:`; what it does not give is the simulator's own
default. No baseline has a clock setting: nothing is attached to it, so its clock waits for
nobody. The judge accepts a pair whose only other difference is the test run's clock, since the
clock waits only for what is attached (decision 406). The clock settings are part of each test
run's identity, so the bundle says what the run was made with.

<!-- example: trial-clock trial specification, the clock: and limits: sections -->
```yaml
clock:
  tailSeconds: 0.5          # default 1.5
  maxHoldSeconds: 1800      # the hold limit; default 600
  defaultLeaseTtlSeconds: 120   # a lease that gives no ttlSeconds; default 120
limits:
  holdLimit: count          # drop (the default): the run is hold-limit, not judged
  runWallSeconds: 86400     # one test run's wall-clock limit; default below
```

| Field | Default | What |
|---|---|---|
| `clock.tailSeconds` | 1.5 | The tail after a followed publish and after the last lease ends |
| `clock.maxHoldSeconds` | 600 | The hold limit |
| `clock.defaultLeaseTtlSeconds` | 120 | The time to live of a lease that gives no `ttlSeconds` |
| `limits.holdLimit` | `drop` | What a fired hold limit does to the run: `drop` (outcome `hold-limit`) or `count` (`ran-degraded`, judged and listed) |
| `limits.runWallSeconds` | the longer of 6 h and 3 h per simulated day measured | One test run's wall-clock limit: past it the run is `wall-limit`, not judged |

**The run's wall-clock limit** (`limits.runWallSeconds`, 0.10.2; decisions 455–457). Not given, it
is the longer of 6 hours and 3 hours a simulated day of the measured part (`run.length`, or the
run manifest's length; the warm-up is not counted): 6 hours for one or two days, 7.5 hours for
2.5 days, 21 hours for a week, 42 hours for two weeks. It counts from the moment the runner asks
the stack to make the run until the runner looks and finds it past, so **making the run (loading
or making its warm-up), `prepare` and the wait for `ready` are inside it**. It is not part of a
run's identity, the trial's pin or the pair: setting it, or changing it between sessions, leaves
the baselines and every run made so far as they were, and a trial resumed with it is judged
against the same baselines. `wardsim-trial check` and `plan` print the limit in effect, and
`plan.json` records it. A limit set **not above the hold limit** (`clock.maxHoldSeconds`, or the
simulator's 600 s) is refused, naming both; a default that is not above it is a note from `check`
and at the start of `run`. A system that thinks slowly should size the limit from a short trial's
wall time per simulated day, not from the default.

A trial with no `clock:` section gets these defaults too, never the clock of its run manifest:
the shipped manifests set no tail at all, being written for runs with nobody to wait for
(decision 407). Before 0.9.1, a trial with no `clock:` had no tail, and every lease of a system
that answered after the instant it was woken by was late.

## Joining your logs to WardSim's

| Identifier | Made by | Where it appears in WardSim | What you do with it |
|---|---|---|---|
| Trial, arm, ordinal, attempt | the runner | the run card; notes in the run log | put them on every log line and trace |
| Run id | WardSim | every header, every event, the bundle | send it back in `X-WardSim-Run` |
| Agent id | you | `actor` of every log entry you cause, as `<label>:<id>` | one stable id per agent |
| Simulated time, sequence | WardSim | headers, events | stamp every log line with both |
| Event id | WardSim | `evt-<run>-<sequence>` | record which event woke an agent |
| Request id | the gateway | `X-WardSim-Request`, `causedby` | record it against the write |
| Trace context | you | kept on writes, reads, leases and timers | one trace per piece of work |
| Lease id | you | the clock's log | `<agent id>/<your own id>` |
| Timer topic | you | the timer's event | `<label>.<agent id>.<purpose>` |

## Carried state

`state: none` means each run starts with a system that remembers nothing of the last, and an empty
folder does not make that so: a service that stays up keeps its memory. Say how each run starts
fresh: the staying process started anew (`fresh: process`), or a `reset` hook called before each
`prepare`. `within-trial` hands each run what the one before wrote (`state.read`, `state.write` in
the run card), in a fixed order; such runs are not independent, so the report gives differences by
seed and no interval, and repeats are refused. Only the last run that may be judged is handed on.
The state folder is yours and kept in the trial record (out of version control); write your return
card beside your run card, not there: one found there is read and removed.

## What makes a run invalid

| Outcome | When | Judged? |
|---|---|---|
| `ran` | it ended, you were alive throughout, no limit fired | yes |
| `ran-degraded` | it ended, with something to report: late or unanswered leases, events not published, a stop not answered, a return card saying `degraded` | yes, listed |
| `not-ready` | `ready` did not come in time | no |
| `lost` | `alive` failed or your process exited before the end | no |
| `hold-limit` | the clock's longest hold fired | no (or `ran-degraded` if the trial says `count`) |
| `silent` | the run ended and you made no request | no |
| `wall-limit` | the run passed its wall-clock limit (`limits.runWallSeconds`; "Setting the clock in a trial") | no |
| `failed` | the simulator or the stack failed | no |
| `interrupted` | the runner itself stopped watching | run again, not charged to you |

A seed whose run is not judged is left out on **both** sides; a seed counts for an arm only when
every repeat asked for is valid. The report says how many seeds were judged and which were left
out, and why, before anything else.

**A request sent after the run has ended** (its state is `COMPLETED`, `STOPPED` or `FAILED`) is answered `409`,
`the run … has ended`, and so is one that names another run than the one in hand. Nothing in it is carried out or
stored, and a Task asked for before the end and not answered by then stays as it stands in the record.

**How far a run got** (0.10.2). Every outcome made on the stack carries `measuredFrom`,
`measuredTo` and `reached`: the simulated seconds at which the measured part began, the time it
was to reach, and the time the run had reached when it ended or was stopped, counted as the
bundle's identity counts them (zero is the start of the warm-up). A `wall-limit` reason says it
in words ("past the run's wall-clock limit (75600 s) at 5 d 7 h of 7 d"), and so do the report's
section 7 ("Reached") and section 1, for a seed left out. While a run is in hand the runner logs a
line each simulated day of the measured part, with the wall time so far and, after the first day
(or the first tenth of the run, if sooner), the wall time projected for the whole run; and, once a
run, a warning when that projection passes the limit. A `STOP` file in the trial's record ends the
run in hand at once (`interrupted`, run again on `resume`, not charged) and then the trial.

## Reading the report

1. **What was run**: seeds asked for, judged and left out; completion by arm; degraded runs.
2. **Did the hospital do the same work?** If not, every outcome below must be read against it.
3. **Guards that moved the wrong way**, then the other guards.
4. **Outcomes.**
5. **What nothing moved**, and what could not be compared.
6. **How much your system differs from itself**, with repeats.
7. **What it cost**: wall time, how far each run got, and requests, by run.

A trial stopped before it was judged (a `STOP` file, an interrupt, the trial's own wall-clock
limit) still writes `report.md`, with sections 1 and 7 only, saying so on its first line; each
comparison is named as not yet judged, and nothing an earlier judging wrote is removed: if a
comparison was judged in an earlier session, its report is left as it was.
`wardsim-trial judge` judges what there is.

## The sample, walked through

`samples/early-beds/` is a system you can read in one sitting, and a **test instrument that harms
on purpose**: it asks a ward bed for every emergency patient at once, which the lever audit showed
makes the hospital worse. It makes its own key pair at `up`; a dispatcher follows the stream and
sets a timer every fifteen minutes; for each new patient it mints a case agent with an identity of
its own, which takes a lease after the timer's event, writes one Task and finishes; at `stop` it
writes its return card. Its short trial is the first thing to run:

```bash
uv run wardsim-trial run samples/early-beds/trial-short.yaml
```

A minimal launched system, the shape of any:

<!-- example: minimal-system -->
```python
import json, os, signal, sys, time, urllib.request

card_path = os.environ["WARDSIM_RUN_CARD"]
card = json.load(open(card_path))
stopping = False
signal.signal(signal.SIGTERM, lambda *_: globals().update(stopping=True))

def call(path, body=None):
    request = urllib.request.Request(
        card["api"] + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.environ.get('MY_AGENT_TOKEN', '')}",
                 "X-WardSim-Run": card["run"], "Content-Type": "application/json"},
        method="GET" if body is None else "POST",
    )
    try:
        urllib.request.urlopen(request, timeout=10).read()
    except Exception as exc:
        print(f"{path}: {exc}", file=sys.stderr)

print("READY", flush=True)
while not stopping:
    call("/api/sim/clock/reading")
    time.sleep(0.2)
with open(os.path.join(os.path.dirname(card_path), "return-card.json"), "w") as out:
    json.dump({"status": "ok"}, out)
```

## What you cannot do

Start, pause, speed up or reset a run; choose what is run; read the truth, the run log or the
measures; move the clock other than by leases. Your system acts on the hospital only through the
record and the work it asks for, as any agent does (`docs/fhir-ig/input/pagecontent/agent-guide.md`).
