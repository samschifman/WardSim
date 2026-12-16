# Part 4 code review: findings

**What was reviewed.** The whole of part 4: `git diff main...part-4-trial-runner`, at commit
`88f6b1c` against `main` at `a9e7264` (103 files, about 11,450 lines added). Date: 16 December 2026.

**How.** By reading the code: the services diff, the contracts, the judge changes, the whole
`trial/` package and the sample. **No test was run and nothing was run on a stack.** Each finding
below says how sure it is. Line numbers are as of `88f6b1c`.

**How to use this.** Findings 1–9 are bugs to fix before the merge; 10 is a conventions nit; the
last section lists smaller things seen in passing. Each finding has: where, what goes wrong, a
concrete case, a suggested fix, and a test that would have caught it. None of the fixes should
change a run with nothing attached (`content/tests/test_runs_unchanged.py` must stay green).

| # | Where | In short | Sure? |
|---|---|---|---|
| 1 | `trial/wardsim_trial/lifecycle.py:596`, `trial.py:676` | Fetched bundles are deleted before judging | Confirmed by reading |
| 2 | `trial/wardsim_trial/trial.py:727–738` | Carried state is taken from failed attempts | Confirmed by reading |
| 3 | `trial/wardsim_trial/trial.py:608`, `:720` | One arm's `keep:` applies to every arm | Confirmed by reading |
| 4 | `services/api/wardsim_api/routers/stream.py:132–135` | Unfollow and unsubscribe skipped on disconnect | Plausible; needs a test |
| 5 | `trial/wardsim_trial/lifecycle.py:473–482`, `:533–543` | `stop` hook not called when a run is abandoned early | Confirmed by reading |
| 6 | `trial/wardsim_trial/trial.py:156` | Managed stack left running when it never answers | Confirmed by reading |
| 7 | `trial/wardsim_trial/lifecycle.py:259` | A stale ready file makes the next run ready at once | Confirmed by reading |
| 8 | `services/sim-engine/wardsim_engine/host.py:721–727` | `after` on a lease is refused with nothing attached | Confirmed by reading |
| 9 | `services/api/wardsim_api/tokens.py:114`, `:123` | An unusable key set gives 500s, not a refusal | Confirmed by reading |
| 10 | `trial/wardsim_trial/trial.py:1018–1020` | `add-seeds` strips the spec's SPDX header and comments | Confirmed by reading |

---

## 1. Fetched bundles are deleted before they are judged

**Where.** `Driver._bundle` (`trial/wardsim_trial/lifecycle.py:592–597`) and `Trial.drive_all`
(`trial/wardsim_trial/trial.py:675–677`).

**What happens.** For a stack whose runs folder is not on this machine (`stack.given` with no
`runsDir`), `open_stack` sets `Where.runs_dir = None` and `Where.fetch = client.fetch_bundle`.
`_bundle` then fetches into `folders.scratch / "bundle"`. The outcome records that path
(`bundle=str(bundle)`). Straight after `driver.run` returns, `drive_all` runs
`shutil.rmtree(folders.scratch, ignore_errors=True)`. The ledger now names a bundle that no longer
exists.

**Case.** A trial on a given, remote stack. Every test run ends `ran`, with
`bundle: /tmp/wardsim-trial-seed-11-r0-a1-…/bundle/run-…`. `judge_and_report` writes pair indexes
naming those paths; the judge's `open_bundle` fails; every comparison is `refused`.

**Fix.** Fetch into the trial record, not scratch: the baselines and the gate already use
`self.record / "fetched"` (`trial.py:345`, `:384`). Either give `Folders` a place for bundles, or
have `Where.fetch` close over `record / "fetched"`.

**Also here.** `_bundle` is called from `_close` outside any `try`. If the fetch raises (a 404, a
time-out), `_close` raises inside `run`'s `try`, the `except` calls `_close` again, it raises
again, and the exception leaves `Driver.run` with no outcome written. `drive_all` then crashes
with the ledger entry not closed. Catch the fetch error in `_close` and record it as a reason.

**Test.** `trial/tests/test_trial.py` with the fake stack set up as fetch-only (`runs_dir=None`):
after `drive_all`, assert `Path(outcome.bundle).is_dir()`.

## 2. Carried state is taken from failed attempts

**Where.** `Trial._state_folders` (`trial/wardsim_trial/trial.py:727–738`).

**What happens.** For an arm with `state: {mode: within-trial}`, every attempt gets
`state/<arm>/out-<ordinal>`, made with `mkdir` before the run. The next attempt is handed
`previous[-1]`: the highest-numbered `out-*`, whatever became of the attempt that owned it.

**Case.** Seed 11 runs and writes `out-0`. Seed 12 is `not-ready` (or `lost`, or the trial is
interrupted and resumed), leaving an empty or half-written `out-1`. Seed 13 is given
`read: …/out-1`, finds nothing, and starts as if it were the first run. Nothing in the report says
so. The same happens on a second attempt of the same seed when `limits.attempts > 1`.

**Fix.** Hand in the output of the last attempt of this arm whose outcome may be judged
(`outcome.judged`), found from the ledger rather than from the folder listing. Decide and record
(in `DECISIONS.md`, with an **[A]**) what a `ran-degraded` run's state counts as.

**Test.** A carried-state arm in `test_trial.py` where the fake system fails the second run:
assert the third run's card has `state.read` equal to the first run's folder.

## 3. One arm's `keep:` applies to every arm

**Where.** `Trial.drive_all` (`trial/wardsim_trial/trial.py:607–609`) and `Trial._keep` (`:720–725`).

**What happens.** One `Driver` is built for the whole trial with `keep=self._keep()`, the union of
`keep` over all arms. `Driver._close` uses `self.keep` to decide what of the return card is
written to the record (`kept_return_card(return_card, tuple(self.keep))`), whether the raw return
card is copied to `kept/`, and whether `*.out` / `*.err` are copied to `kept/`.

**Case.** Arm A declares `keep: [output, return-card, claims]`; arm B declares none. B's process
output and whole return card are copied under `kept/B/…`, and B's free-form `version`, `claims`
and `notes` are written to `runs/B/…/return-card.json`. Rule 4 of the plan says nothing is kept
unless asked.

**Fix.** Use the arm's own `plan.declaration.keep` inside `Driver.run` / `_close`; drop the
driver-level `keep` (or keep it only as a default for tests).

**Test.** Two attached arms with different `keep`; assert nothing appears under `kept/<B>/` and
that B's kept return card has no `claims`.

## 4. A follower that disconnects is probably never unregistered

**Where.** `event_stream._generate` (`services/api/wardsim_api/routers/stream.py:132–135`).

**What happens.** The generator's `finally` does `await _follow("unfollow")` and then
`await sub.unsubscribe()`. When the client drops the connection, sse-starlette cancels the task
group the generator runs in. Under anyio a cancelled scope cancels every later `await` in it too,
so the NATS request in `_follow` is likely cancelled before it is sent or answered.
`_follow` catches `Exception`, not `CancelledError`, so the cancellation leaves the `finally` and
`sub.unsubscribe()` is skipped as well. Before part 4 the `finally` held only the unsubscribe,
which may complete without suspending; the new round-trip in front of it is what exposes this.

**Case.** An agent opens `/api/stream?subject=wardsim.event.record.Task.>` and later drops the
connection (a crash, a reconnect with `Last-Event-ID`). The engine still lists `stream:<id>` in
`Following` until the run ends, so every instant that publishes a Task waits a full tail for
nobody; and each reconnect adds another follower and leaks a NATS subscription in the API.

**How sure.** Not confirmed: it depends on the installed sse-starlette and anyio. Confirm first
with a test that opens the stream with `subject=`, closes the client, and asserts that
`wardsim.ctrl.unfollow` was received and the subscription is gone.

**Fix.** Unsubscribe first; send the unfollow in a way cancellation cannot stop
(`anyio.CancelScope(shield=True)` with a short time limit, or a plain `nc.publish` that needs no
reply). Consider also having the engine drop `stream:*` followers that have not been renewed for
a while, so a crashed API cannot leave them behind.

## 5. The `stop` hook is not called when a run is abandoned early

**Where.** `Driver.run` (`trial/wardsim_trial/lifecycle.py`): the `not-ready` return at `:473–482`
and the `except Exception` path at `:533–543`.

**What happens.** Both paths go straight to `_close`. `_stop`, the only caller of the
declaration's `stop` hook, is reached only after the watch loop. The module's own header (step 6)
and `Stop` in `wardsim_contracts/attachment.py` say `stop` comes once a run, "ended or abandoned".
For a staying process this is harmless (`hooks.end_all()` ends it). For a **service** (an http
`prepare` that does not stay) it is not.

**Case.** A service accepts the run card (2xx) but its `ready` URL does not answer in time; or
`ready` comes and `stack.start()` fails. The runner resets the run and makes the next one. The
service was never told, still holds the old run card, and may go on calling the API (it will be
refused by the run check of H78, and those refusals look like faults of the next run's system).

**Fix.** Once `prepare` has been called, call `_stop(…, {**card_body, "reason": "abandoned"}, …)`
on every path out, before `_close`. Keep it best-effort: a failing stop on an abandoned run adds a
reason and nothing else.

**Test.** `test_lifecycle.py` with the fake system as a service that never becomes ready: assert
the stop hook was called with `reason: abandoned`.

## 6. The managed stack is left running when it never answers

**Where.** `open_stack` (`trial/wardsim_trial/trial.py:156`), `ManagedStack.up`
(`trial/wardsim_trial/stack/__init__.py:294–353`), `Trial.run` (`trial.py:462–473`).

**What happens.** `up()` runs `podman compose up -d` and then waits up to 600 s for `/readyz` and
the observer's health. If that never comes it raises `StackError`. `open_stack` has no cleanup
around `stack.up()`, and in `Trial.run` the `try/finally` that calls `stack.close()` starts only
after `open_stack` has returned.

**Case.** HAPI is slow to start, or the API crashes on boot. The trial exits with an error; the
`wardsim-trial` containers, their volumes, and the temporary folder holding `nats.conf` (with the
broker's passwords) stay behind. The next `run` on the same project name collides with them.

**Fix.** In `open_stack` (or inside `up()` itself), on any exception after `compose up`, call
`stack.down()` and re-raise. An interrupt during the wait should take the same path
(`except BaseException`).

**Test.** A unit test with `_compose` and the readiness check patched to fail: assert `down` was
called and the work folder is gone.

## 7. `ready: file` is satisfied by the file the last run left

**Where.** `wait_ready` (`trial/wardsim_trial/lifecycle.py:259`).

**What happens.** Ready of kind `file` is `(root / ready.file).exists()`. The path is fixed by the
declaration and relative to the specification's folder, and nothing removes the file before
`prepare`.

**Case.** Run 1's system writes `ready.flag`. In run 2 `wait_ready` returns true on its first
pass. The clock starts before the system has connected: its first leases are late, or with no
request at all the run is `silent`.

**Fix.** Remove the file (if present) before calling `prepare`, and say so in `ATTACHING.md`.
An alternative is to require a modification time later than the `prepare` call.

**Test.** `test_lifecycle.py`: create the file beforehand with a fake system that never writes
it; expect `not-ready`.

## 8. A lease that gives `after` is refused when nothing is attached

**Where.** `EngineHost.start_work` (`services/sim-engine/wardsim_engine/host.py:718–735`).

**What happens.** `when = instants.time_of(after) if instants is not None else None`, then
`if when is None: raise ValueError("a lease names the event …, which is not yet published")`.
`self.instants` is set only for a run made with attachments. `WorkStartRequest.after`
(`services/api/wardsim_api/models.py`) is accepted from any caller.

**Case.** An agent with a static token, written to the agent guide, posts `/api/sim/work/start`
with `after: 1234` on a run made from a manifest. Every lease is refused with an error that is
false (the event was published), so the clock never holds for that agent.

**Fix.** When `instants is None`, ignore `after`: start the lease as before, write no
`lease_answers` entry. That keeps runs with nothing attached exactly as they were.

**Smaller, same function.** The `lease_answers` entry is recorded before `clock.start_work`; if
the lease is then refused (no clock running), the log holds an answer for a lease that never
started. Record after the lease is taken.

**Test.** `services/sim-engine/tests/test_clock_attached.py`: a run with no attachments,
`start_work("w", after=1)` does not raise.

## 9. An unusable key set gives 500s, not a refusal

**Where.** `Verifier._keys` (`services/api/wardsim_api/tokens.py:109–129`), `_parse` (`:194–201`),
`EngineHost.hand_in_keys` (`services/sim-engine/wardsim_engine/host.py`).

**What happens.** `_parse` calls `PyJWKSet.from_dict`, which raises `PyJWKSetError` when the set
holds no usable key. That is a `PyJWTError`, not a `ValueError`. The hand-in path (line 114) has
no `try` at all; the fetch path (line 123) catches only `httpx.HTTPError` and `ValueError`. The
caller, `_attachment_caller` in `identity.py`, catches only `TokenRefused`. So the error escapes
as a 500. On the engine side `hand_in_keys` stores any dict that has no private member, including
`{}` and `{"keys": []}`.

**Case.** The system's `jwks.json` is empty or half-written when the runner reads it. The engine
takes it; every request with a signed token then answers 500 for the rest of the run (or until the
file changes and is handed in again).

**Fix.** In `_keys`, catch `jwt.PyJWTError` (and a non-dict body) on both paths and raise
`TokenRefused`. In `hand_in_keys`, refuse a set with no members, so the runner's reason says why.

**Related, in the runner.** `Driver.run`'s `hand_in_keys` (`lifecycle.py:409–424`) does not
remember a text it failed to hand in, so while the stack keeps refusing it, it retries every
0.5 s for the whole run and appends the same "keys … not taken" reason each time. Remember the
last text tried, and add the reason once.

**Test.** `services/api/tests/test_agent_tokens.py`: an attachment with `handedInKeys: {"keys": []}`
answers 401 with a reason.

## 10. `add-seeds` strips the specification's SPDX header and comments (nit)

**Where.** `Trial.add_seeds` (`trial/wardsim_trial/trial.py:1010–1021`).

**What happens.** The user's specification is read with `yaml.safe_load` and written back with
`yaml.safe_dump`. That drops every comment, including the SPDX line, and expands YAML anchors
(the sample uses `attached: &early-beds`). It is written before `run()` reaches `check_pin`, so a
trial whose pin has changed is refused with its file already rewritten.

**Rule.** `CLAUDE.md`, Conventions: "SPDX header on every source file
(`.py/.ts/.tsx/.js/.jsx/.mjs/.cjs/.yml/.yaml`) … Enforced by `scripts/check_license_headers.py`".

**Case.** `wardsim-trial add-seeds samples/early-beds/trial.yaml 16` leaves the checked-in sample
without its header; `make check-licenses` and so `make ci` fail.

**Fix.** Do not rewrite the author's file. Keep added seeds in the trial record (a `seeds.json`
beside the ledger, read by `Trial.__post_init__`), or edit only the `seeds:` line as text; and
write only after the pin check passes.

---

## Smaller things seen in passing

Not in the ten; each is small and worth a line in `CHANGES_NEEDED.md` if not fixed with the above.

- **Judge report, dependent pairs.** `baseline_report` (`judge/wardsim_judge/report.py:103`) builds
  "What nothing moved" from `not m.shown`. For dependent runs `shown` is `None` (no interval was
  made), so every measure is listed as unmoved. Filter on `m.shown is False`.
- **Notes with a key named `event`.** `EngineHost.note` passes the caller's detail as keyword
  arguments to `record_run_event(event, **detail)`; a detail key `event` raises `TypeError`.
  Operator only; nest the detail under one key or drop reserved names.
- **Resume after a crash in the gate, on a given stack.** `run_on_stack` uses an attempt id
  `sameness-…` that is not in the ledger. If the runner dies mid-gate, `reconcile` on the next
  start finds a run that is "not this trial's" and stops, until someone resets the stack by hand.
  Write the gate's attempt id down before making the run.
- **`arm_index` writes `build: ""`** for a test arm (`trial.py:749`, never assigned). Take it
  from the bundles' identities or the stack's health.
- **`followed_instants` may be counted twice** in one instant (`Following.take()` is called by the
  timer path and by the record flush). It is evidence for the report only; count per instant.
- **`measure_groups` sums `cases` over repeats** while averaging the value
  (`judge/wardsim_judge/pairs.py`), so a seed with three repeats shows three times the cases.
- **`ready: url` and `alive: url` accept any status below 300**, including 1xx; the contract says
  2xx.
- **`strip_address` drops the brackets of an IPv6 host** (`wardsim_contracts/attachment.py`).
- **A whole-stream follower gets no tail.** A stream opened without `?subject=` is not registered
  as a follower, so with nothing declared in `follows` the clock waits for nobody. This is as
  designed (plan §4.7); check that `ATTACHING.md` says it plainly, since the symptom is "all my
  leases are late".

## What was not covered

- Nothing was run: no unit tests, no stack. Finding 4 in particular needs a test to confirm.
- The tests themselves, the documents, the FHIR guide pages and `openapi.json` were not reviewed
  for content, only the code they describe.
- The real-stack checks batched in `REVIEW_PART4.md` are separate from this and still to do.
