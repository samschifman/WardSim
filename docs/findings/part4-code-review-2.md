# Part 4 code review, second round: findings

**What this is.** A second review of part 4, of PR #3 at commit `0e2ec2b` (16 December 2026), made
by another model and passed on by Sam. It holds the PR for three reasons: credentials written
down at run time, runs not fully kept apart, and trial reports that can show an old judgement as
the current one. This document restates each finding with where it is in the code, a case, a fix
and a test, in the form of `part4-code-review.md` (the first round).

**How each was checked.** The reviewer says it reproduced the drain and judgement failures with
the PR's own test harness, and ran the focused trial, judge, API and engine tests; it did not run
the podman stack. Each finding was then checked again here **by reading the code at `0e2ec2b`;
nothing was run in this check.** The table says which were confirmed that way. Line numbers are as
of `0e2ec2b`.

**Order to fix in.** Result integrity first (8–10): each makes a report say something untrue, the
one thing this tool must not do. Then run isolation (5–6). Then credentials (1–4), which break
rule 4 of the plan (nothing secret is written down). Then 7. Each fix wants a test that fails
first. None should change a run with nothing attached (`content/tests/test_runs_unchanged.py`).

| # | Group | In short | Checked here |
|---|---|---|---|
| 1 | Credentials | A refused private key is written to the run log | Confirmed by reading |
| 2 | Credentials | A managed stack's services log their broker passwords | Confirmed by reading |
| 3 | Credentials | With carried state, the raw return card is kept by default | Confirmed by reading |
| 4 | Credentials | A given stack's token is not verified; the viewer's proxy token can write FHIR | Confirmed by reading (4b); 4a in part |
| 5 | Isolation | A failed drain still starts the next seed | Confirmed by reading; reproduced by the reviewer |
| 6 | Isolation | The run a request named is not the run it is applied in | Consistent with the code; not reproduced |
| 7 | Isolation | Recovery can stop another trial's run | Confirmed by reading; reproduced by the reviewer |
| 8 | Results | A refused re-judgement returns `judged` and shows the old verdict | Confirmed by reading; reproduced by the reviewer |
| 9 | Results | A failed simulator command reuses an old baseline index | Confirmed by reading; reproduced by the reviewer |
| 10 | Results | A configured `standard` is silently ignored | Confirmed by reading; reproduced by the reviewer |

---

## Credentials and access

### 1. A refused private key is written to the run log

**Where.** `ControlFace.handle` (`services/sim-engine/wardsim_engine/control.py:128–142`).

**What happens.** Every control call is recorded with its whole request body
(`"body": {k: v for k, v in body.items() if k != "caller"}`), after the call is dispatched and
whatever the answer. `attachment_keys` carries the key set in `body["keys"]`.
`EngineHost.hand_in_keys` rightly refuses a set with a private member, but the entry written
afterwards holds the set as it was sent. `host.record_control` puts it in the run's log, and so in
the bundle.

**Case.** A system writes its private JWK to the file its declaration names as its keys (a
mistake `hand_in_keys` exists to catch). The runner reads the file and hands it in; the engine
answers "public keys only"; the private `d` is now in `log.ndjson`, in the bundle, and in anything
fetched or kept from it. The reviewer did this with a harmless marker in `d` and found the marker
in the log.

**Fix.** Redact before recording, for success and refusal alike: for `attachment_keys`, record
the label, the number of members and their `kid`s, never the members. Consider a general rule in
`handle`: an action may name the body fields that are recorded, and the default for a new action
is none.

**Test.** `services/sim-engine/tests`: hand in a set with a `d` holding a marker; assert the call
is refused and the marker appears nowhere in the recorder's entries or the control calls.

### 2. A managed stack's services log their broker passwords

**Where.** `ManagedStack.up` (`trial/wardsim_trial/stack/__init__.py:326–327`) builds
`nats://engine:<password>@nats:4222` and `nats://api:<password>@nats:4222`. The API logs
`Connected to NATS at %s` with the URL (`services/api/wardsim_api/main.py:113`, `:129`); the
engine logs it at `services/sim-engine/wardsim_engine/main.py:73` ("engine ready; answering the
control face on …") and on a failed connection at `:44`.

**What happens.** The stack's own header says the broker's passwords are held in memory and never
written down. They are written to both containers' logs at every start. These are the services'
unrestricted broker logins: the engine's can publish control calls.

**Case.** `podman logs wardsim-trial-api-1`, or any log collection on the machine, shows both
passwords for as long as the stack is up.

**Fix.** Log the address without its user and password in both services (a small helper beside
`strip_address` would do; do not import the contracts' one into a place it does not belong
without checking the walls). Or pass the login apart from the URL (`NATS_USER`, `NATS_PASSWORD`).
Check every other place the URL may be printed: connection errors, `repr` of settings.

**Test.** A unit test of the helper, and a test that starts each service's connect path with a
URL holding a marker password and asserts the marker is in no log record.

### 3. With carried state, the raw return card is kept by default

**Where.** `Driver._stop` (`trial/wardsim_trial/lifecycle.py:615`) reads the return card from
`<state.write>/return-card.json`; `_close` (`:709`) writes the filtered copy to
`runs/<arm>/…/return-card.json`. The sample writes the card into the state folder
(`samples/early-beds/early_beds.py:302`).

**What happens.** The state folder is `trials/<name>/state/<arm>/out-<n>/`, inside the trial
record. The original card stays there, unfiltered, whatever `keep:` says: its `notes`, `claims`,
`version` and any field outside the contract. The filter exists precisely so that those are kept
only when asked for. The reviewer found both copies in the short sample's existing trial record.

**Case.** A system puts a trace address with a token in `notes`. With `keep` unset the report's
side is clean (`runs/…/return-card.json` has no notes), and `state/<arm>/out-0/return-card.json`
holds the token; the next run is also handed that folder as its `state.read`.

**Fix.** After reading the card from the state folder, remove it from there (the kept copy goes
under `kept/` only with `keep: [return-card]`). Better: stop using the state folder as the place a
card is returned, since carried state and what a system reports are different things; give the
run card a path of its own for the return card, outside the record, and say so in `ATTACHING.md`.
Also decide (and record with an **[A]**) whether the carried state itself may hold anything: it is
the system's own, and the record's `.gitignore` should at least name `state/`.

**Test.** Extend the "a secret put everywhere is found nowhere by default" test in
`trial/tests/test_lifecycle.py` to a carried-state arm, and search the whole record.

### 4. Two ways round the stack's credential boundary

**4a. A given stack is not checked to ask for credentials.** `open_stack`
(`trial/wardsim_trial/trial.py:130–132`) asks only that the named environment variable is not
empty. A development API with no token table answers every caller as the anonymous operator, so
any value "works", and the trial runs on a stack where every agent is also an operator. The
provenance then says "declared dedicated, not verified", which is true but hides that a check was
possible. *Checked here in part:* the runner's side is as described; the development API's
behaviour is `identity.resolve` with an empty table, read in the first round.

*Fix.* Before the first run on a given stack, make one call with no credential and one with a
wrong one, and refuse the stack unless both are refused (401). Record the result in
`provenance.json` as verified.

**4b. The viewer's proxy token can write the record.** With `--viewer`, `ui/nginx.conf.template`
(`:36`, `:49`) adds the observer's token to any request that has no `Authorization` header, on
`/api/` **and** `/fhir/`. The default access plug-in allows any caller with an id
(`engine/wardsim_plugins/wardsim_plugins/defaults.py:609–610`), so a FHIR write by `trial-viewer`
is taken. The viewer's port is on the loopback address, so any local process can write into a
trial's record with no credential of its own, and the write is in the run.

*Fix.* The proxy adds the token for `GET` and `HEAD` only (`limit_except` in the two locations,
or a map on `$request_method`), and not on `/fhir/` unless the viewer reads it there. And in the
gateway: a caller whose role is `observer` does not write, whatever the access plug-in says.

*Tests.* For 4a, a fake stack that answers everyone: the runner refuses it. For 4b, an API test
that an observer's token is refused a FHIR write; a check of the rendered nginx configuration
that a `POST` gets no token added.

---

## Run isolation and recovery

### 5. A failed drain still starts the next seed

**Where.** `Driver._close` (`trial/wardsim_trial/lifecycle.py:~672–678`):

```python
try:
    if not self.stack.drain(timeout=60):
        reasons.append("the gateway did not drain within 60 s")
except Exception:
    pass
```

and the same shape in `Trial.reconcile` (`trial/wardsim_trial/trial.py:591–597`), which logs a
drain failure and goes on.

**What happens.** H78's drain exists so that a write in flight when a run ends never lands in the
next run's record. A drain that says "not drained", or fails, adds a reason at most; the outcome
can still be `ran`, and `drive_all` makes the next run, which empties and reuses the FHIR server
while the write is still outstanding. The reviewer made the fake gateway answer `drained: false`
after every run: both seeds ran, both `ran`, the trial `judged`.

**Fix.** Treat "not drained" as a state of the stack, not of the run: wait longer (the limit is
the operator's, so a setting), and if it still has not drained, stop the trial with the reason
(or, on a managed stack, recreate the record server and the API). The run that just ended keeps
its outcome; it is the *next* run that must not be made. The same in `reconcile`. An exception
from the drain is the same as `false`.

**Test.** The reviewer's: a fake stack whose drain answers false; assert the second seed is not
made and the trial does not return `judged`.

### 6. The run a request named is not the run it is applied in

**Where.** `_attachment_caller` (`services/api/wardsim_api/identity.py:120–132`) compares
`X-WardSim-Run` with the run from `_attachments`, which is kept for two seconds, and returns a
`Caller` that does not carry the run it checked. `Gateway._write`
(`services/api/wardsim_api/gateway.py:402`) then takes the run from the engine's answer to
`started` (`about["runId"] = started["runId"]`): whichever run the engine has in hand at that
moment.

**What happens.** The check and the effect are separate, and nothing ties them. A request
authenticated for run A within the cache's two seconds, or simply held up between the dependency
and the write, is applied in run B. The first round saw the cache and judged the window too
small to matter; the reviewer's point is better: the run that was checked should travel with the
request and be checked where the write takes effect.

**Not reproduced** by either review; it follows from the code.

**Fix.** Put the named run on the `Caller` (`run`), pass it in `about` to the engine's `started`,
and have `GatewayFace.started` refuse (`stale`) when it is not the run in hand. Do the same for
the control calls an attachment may make (`work_start`, `work_finish`, `timer_set`): the body
already carries the caller. This also makes §22.3 (the two-second cache) harmless.

**Test.** An engine test: `started` with `expectedRun` naming another run answers `stale`. An API
test: a request whose stamp is checked, then the run in hand changed before the write, is
refused.

### 7. Recovery can stop another trial's run

**Where.** `Trial.reconcile` (`trial/wardsim_trial/trial.py:586–597`).

**What happens.** `own = held.startswith(f"{self.spec.name}/")`; when the stack holds such a run
and its attempt is not in the ledger, the runner takes it for one of its own gate or baseline
runs and calls `stop()` and `reset()`. A trial's name is not unique: two records in different
folders may share one, and on a given stack shared by two people they will collide. The reviewer
supplied a same-name foreign attempt and saw both calls.

**Where it came from.** This is a regression from the fix for a note in the first round ("a crash
in the sameness gate on a given stack blocks resume"). That note asked for the gate's attempt id
to be written down before the run is made; the fix matched on the name instead.

**Fix.** Give each trial record an id of its own, made once and kept in the record (in the ledger
or a file beside it), and put it in every attempt id. Write the exact attempt ids of gate and
baseline runs into the ledger before making them (`own_attempt` at `trial.py:360`, `:406`).
`reconcile` then owns exactly the ids it wrote down, and nothing by prefix.

**Test.** The reviewer's: a stack holding `<name>/sameness/…` that is not in this record's ledger
is left untouched and the trial stops with the "not this trial's" reason.

---

## Result integrity

### 8. A refused re-judgement returns `judged` and shows the old verdict

**Where.** `Trial.judge_and_report` (`trial/wardsim_trial/trial.py:852–893`) and `Trial.report`
(`:~1012–1022`).

**What happens.** When the judge refuses a pair, the entry is marked `refused`, but the method
returns `"incomplete" if incomplete else "judged"`: a refusal is not `incomplete`, so the answer
is `judged` and the CLI exits 0. `report` then includes `judgements/<name>.md` for every
comparison whose file exists, and a file from an earlier, successful judging is still there. The
new report shows the refusal in section 1 and the old comparison below it as if it were current.

**Case.** A trial is judged; seeds are added, or the judge is changed, and the pair is now
refused (the bundles differ beyond the declared difference, say). `wardsim-trial judge` prints
`judged`, and the report carries the old numbers.

**Fix.** Before judging a pair, remove its old `.json`, `.md` and markers (or judge into a new
folder and swap on success). Include in the report only what this invocation produced. Return a
status that says a comparison was refused, and have the CLI exit non-zero for it, as it does for
`incomplete`.

**Test.** The reviewer's: judge once, make the fake judge refuse, judge again; assert the result
is not `judged` and the report holds no comparison section for that pair.

### 9. A failed simulator command reuses an old baseline index

**Where.** `Simulator.run_set` (`trial/wardsim_trial/outside.py:~100–126`).

**What happens.** The index is always written to `<where>/<name>.index.json`. If the command
fails, the error is swallowed whenever that file exists (the intent: a run set where some seeds
failed still wrote an index). But the file may be from an earlier call. The old index is
returned as the result of this one.

**Case.** A baseline of one seed exists. The trial is run with two seeds and the simulator
command fails at once (a bad content folder, a missing `uv`). The runner reads the one-seed
index, reports no failure, and the trial goes on to the stack with a baseline that lacks a seed;
`add-seeds` takes the same path. The reviewer did exactly this.

**Fix.** Write to a fresh path each call (or delete the index before running), and move it into
place only if it was written by this call. An index that this call did write, with failed seeds
in it, is still returned.

**Test.** The reviewer's: an existing one-seed index, a two-seed request, a simulator command
that exits non-zero and writes nothing; assert the error is raised.

### 10. A configured `standard` is silently ignored

**Where.** `TrialSpec.standard`
(`shared/wardsim_contracts/wardsim_contracts/trial.py:169–170`: "a standard to judge each arm
against too"); `Judge.standard` exists in `trial/wardsim_trial/outside.py`; nothing in
`trial/wardsim_trial/trial.py` calls it. `spec.check_paths` does check that the folder exists.

**What happens.** A specification with `standard:` is accepted, its folder checked, and the trial
returns `judged` with no judgement against the standard anywhere.

**Fix.** Either build it (for each arm, `Judge.standard` over its judged bundles, written to
`judgements/<arm>-standard.json` and a section of the report) or refuse the field at `check`
with "not yet supported". Refusing is the smaller change and the honest one until it is built;
record which was chosen in `DECISIONS.md`.

**Test.** If built: a trial with `standard` set calls the judge once per arm and the report has
the section. If refused: `wardsim-trial check` exits 2 with the reason.

---

## What this means for the release

These add to the blockers given to Sam on 16 December: CI on `main` red, the real-stack batch
unfinished, the README at 0.7.0. Version 0.9.0 should not be tagged until at least findings 5, 6
and 8–10 are fixed with tests; 1–3 break a rule the plan states and are small; 4 and 7 can only
be met on a given or shared stack, but 7 is destructive when met.

## What was not covered

- Nothing was run in this second check; the reviewer did not run the podman stack.
- The reviewer's scan of the ten PR commits found no private key or common provider token in the
  repository itself. The credential findings are about what the code writes at run time.
