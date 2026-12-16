# Flaky tests: what fails, why, and where to start

16 December 2026. For planning the fix; the items are `CHANGES_NEEDED.md` §27 (and 25.5).

## What happened

`main`'s CI was red after the merges of PR #1 (14 December) and PR #2 (15 December), and green
again only after PR #3 (16 December). Leaving out a lint slip, every test failure in CI since part
2.5 was the same kind: **a test that passes on its own and fails sometimes under load or when
tests run in parallel.**

| Test | What made it fail | State |
|---|---|---|
| `services/sim-engine/tests/test_review_fixes_engine.py::test_r1_9_stop_then_reset_builds_the_index_once` | It patches the module-wide `view.build`; a build thread left running by another test on the same worker reached the patch and was counted | Fixed in the test (PR #3) |
| `ui/src/App.acceptance.test.tsx`, "gives the operator a manifest to choose and a run to start" | It asserts a message never appears by waiting up to 1 s for it; the message shows briefly while the page loads | **Open** (27.1) |
| `trial/tests/test_trial.py::test_a_seed_lost_is_left_out_on_both_sides…` | The fake system's exit (0.5 s) raced the fake run's end (0.6 s) | Fixed in the test (PR #3) |
| `services/sim-engine/tests/test_review2.py::test_review2_6…` | A one-hour fixture run could finish before the test acted on it | Fixed in the test (PR #3) |
| `services/sim-engine/tests/test_review2.py::test_review2_1…` | Stopping a run made and never started can close its log before the stop is recorded | Test changed; **the engine race is open** (25.5, 27.4) |

## The pattern

1. **Threads that outlive their test.** The engine starts work in background threads (view
   builds, warm-ups, making a run from a run set, the clock). Tests make an `EngineHost`, use it,
   and return; nothing waits for that work or stops it. The next test on the same pytest-xdist
   worker sees it, and any module-level monkeypatch catches it.
2. **Wall-clock margins.** Many tests sleep for a fixed time or poll with a deadline, sized on a
   fast laptop. GitHub's runners are slower and run tests in parallel; a 0.1 s margin is not a
   margin there.
3. **Asserting that something never happens with a timeout,** as the UI test does: it fails on
   any transient state.

The engine's design makes this easy to hit: the clock, the run maker and the view builder all
run on their own threads, and the tests drive them in real time.

## Where to start (a suggestion for the planning)

1. **27.1, the UI test**: small; check once after the first load, not with `findByText`.
2. **25.5 / 27.4, the engine race**: small; a real defect, not only a test problem.
3. **27.2, a leak detector**: an autouse fixture in the sim-engine (and trial) tests that records
   the live threads before a test and fails it if engine threads are still alive after it, plus a
   documented way to end a host (stop, reset, join). Running the suite once with it on finds the
   rest of this kind in one pass. This is the one that stops the problem coming back.
4. **27.3, the sleeps**: list the `time.sleep` and deadline loops in the sim-engine and trial
   tests; replace each with a wait for the event or state it means, or widen it with a comment.
5. **To find what is flaky now**: run the Python suite a few times in parallel with a fixed
   high load (for example `pytest -n 8 -p no:randomly --count=3` with `pytest-repeat`, or the
   suite twice at once) and list what fails at least once.

None of this changes a run: `content/tests/test_runs_unchanged.py` stays the check.

## What was done (the test clean-up, 16 December 2026)

Decisions 396–405; the branch `test-cleanup`. Every item of `CHANGES_NEEDED.md` §27, and 25.5,
is done.

- **The engine race (25.5, 27.4) is fixed in the engine.** A control call holds a stopped run's
  background close until the call is recorded, so the stop is in the log before the log is
  closed and its Parquet made. A new test in `test_hospital_control.py` failed without the fix.
- **The UI test (27.1)** waits for the run state to show, then checks once that the message is
  absent.
- **A host can be ended, and a test must end it (27.2).** `EngineHost.close()` stops the clock and
  joins every thread the host started; the `make_host` fixture closes every host it hands out; an
  autouse check in the root `conftest.py` fails a test whose `wardsim-clock`,
  `wardsim-bundle-close` or `make-*` thread is still alive after it (after up to 30 s for one that
  is ending). Run once over the suite with a strict variant, nine tests left a thread alive at
  their end; each ended by itself within the 30 s; eight now close their host.
- **No test waits for a length of time (27.3).** One `wait_until(predicate)` replaced the
  hand-written deadline loops; every assertion on how long something took is gone. The worst
  waits became events: an index build held on an event rather than slept through; a second build
  ruled out by joining the host's threads rather than by waiting 2.5 s; a late lease answered once
  the clock has moved on, and an on-time one while it waits a 60 s tail; a warm-up held until the
  answer is in hand; a lease hold seen as the clock's state; parallel record writes shown by a
  barrier. The trial runner's watch interval is a parameter, and its fake stack ends a run when
  the system has called five times, never after 0.6 s. The UI's playback tests run on fake timers.
- **Nothing was widened, retried, skipped or quarantined.**
- **Ceilings, so a hang fails rather than stalls**: 600 s a Python test (pytest-timeout), 15 s a
  UI test.

### What the repeated runs showed

After stage 2, the Python suite was run six times under load, two full runs at once (`-n auto`
each, on a 14-core Mac), three rounds: **6 of 6 passed, 1,149 tests each**, 518–537 s wall each.
The UI suite was run five times: **5 of 5 passed, 136 tests each**. Nothing failed even once.

After stage 5 (1,045 Python tests, 122 UI), the same check found three tests that failed once
each, none from the earlier list:

| Test | Why | Fixed by |
|---|---|---|
| `services/sim-engine/tests/test_hospital_manifest.py::test_a_run_manifest_runs_a_hospital_for_a_week_with_no_agents` | Not timing: the run's seed was drawn at random (the fixture manifest names none), and "fewer than 100 patients still in" held for most seeds, not all | A seed of its own; the unseeded manifest has its own test |
| `services/sim-engine/tests/test_run_sets.py::test_a_run_stopped_at_its_time_limit_is_never_reused_as_finished` | A limit of no time against a four-hour run: under load the run finished first, and the runner's stop raised. A runner defect (`CHANGES_NEEDED.md` 28.4), left for the engine | The run is held by a lease taken before its clock starts, so it cannot finish first |
| `ui/src/viewer/playing.test.tsx`, "moves at the speed asked even when slow" | The fake clock was moved before the page had finished loading, so the player's timer was not yet the one that would run | The test waits for the page to settle (a turn of the event loop that changes nothing) before moving the clock |

With those fixed, the check was run again, the UI suite this time beside the two Python runs for
more load: **6 of 6 Python runs passed (1,045 each) and 5 of 5 UI runs passed (122 each).**
Nothing is left marked as flaky.
