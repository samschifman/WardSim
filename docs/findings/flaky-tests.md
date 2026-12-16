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
