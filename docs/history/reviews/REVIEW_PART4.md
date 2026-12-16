# Part 4 — the trial runner: hand-over for the review

Built 15 December 2026 on `part-4-trial-runner`, straight through from H74 to H85, in four local
commits (`H74–H76`, `H77–H79`, `H80–H82`, `H83–H85`). Nothing is pushed, merged or tagged.
The plan is `DEVELOPMENT_PLAN_PART4.md`; what each phase did and each acceptance line's result is
in `PROGRESS.md`; decisions and assumptions are `DECISIONS.md` §32 (349–382).

## 1. What there is

- **`wardsim-trial`** (`trial/`): `check`, `plan`, `run`, `resume`, `add-seeds`, `judge`,
  `report`. An outsider: it imports the contracts and nothing else; nothing imports it.
- **The attachment contract** and the trial's own contracts in `shared/wardsim_contracts`
  (`attachment.py`, `trial.py`, the run-set index's form 2), each marking what may be kept.
- **The simulator and API**, each change off until a run asks for it: live runs from a run set
  (answered at once, idempotent by attempt id); a signed token per agent; the run stamp; the
  drain; notes; the stream with an identity, `Last-Event-ID` and `?subject=`; the clock waiting
  only after what is followed, and late leases written down; writes refused between made and
  started; the build on the observer's health; a bundle download.
- **The judge** (0.9.0): throughput first, a measure on one side only named, repeats, dependent
  runs, the report's new order, two guards fixed.
- **The sample**, `samples/early-beds/`: a test instrument that harms on purpose, a separate
  program using the whole contract; a full trial and a short one.
- **The guide**, `ATTACHING.md`, every example run by a test; `TRIALS.md` around the runner.

## 2. What was checked on the real stack, and what was not

Run on 16 December 2026, cut short at Sam's word; `PROGRESS.md`'s last section has each result.
**Passed:** the boundary, clean runs, Keycloak as an issuer, sameness on the fixture hospital and
(through the sample's gate) on the conditions hospital, and the short sample trial end to end.
**Found and fixed on the way:** an empty `Location/` reference HAPI refuses (385), the record
server's version count in the digest (384), and leases refused as "not yet published" because the
engine heard of an event after publishing it (`CHANGES_NEEDED.md` §23.12). **The gate earned
"seen up to N"** (386); it is not built.

Not run: the two-week timing and HAPI's emptying after it, the full sample trial against
`working/part4-levers/bed-early.md`, the viewer in a browser, `X-Request-ID` in HAPI's log, the
stream's delay, a five-minute `prepare`. The commands:

```bash
uv run python trial/acceptance/h76_stack.py --out working/part4-h76 --part timing
uv run wardsim-trial run samples/early-beds/trial.yaml --yes --viewer
```

The code review (`findings/part4-code-review.md`) is fixed in full, each finding with a test
(`CHANGES_NEEDED.md` §23); so is the second review of the PR (`findings/part4-code-review-2.md`,
§24, decisions 387–392). The second round's fixes have not been run on the real stack.

## 3. What was assumed

`DECISIONS.md` 364–382; the ones a reviewer may most want to question:

- **"Seen up to N" is earned and not built** (378, 386): the measurement above says to build it.
- **Write refused only once a run is made** (374), not before any run.
- **One pair of images per build** (376); old builds' images are never removed by the runner.
- **"Discharges a day" is departures** (381).
- **The viewer's proxy carries an observer's token** on a trial stack (382), a change to
  `ui/nginx.conf.template` that adds nothing in development.

## 4. What was found

`CHANGES_NEEDED.md` §21 (planning), §22 (building) and §23 (the code review and the real stack).
The podman machine's disk filled during H76; Sam freed it on 16 December.

Also: an API that answers before HAPI does (worked around: the stack waits for `/readyz`); the
stream's resume reads the run from the start (22.4); a test that left a warm-up thread behind
slowed `make ci` (fixed in the test).

## 5. Open points (plan §7)

Whether "seen" should become the only way, once measured; carried state from another trial;
whether the record should say who wrote; parallel seeds; stopping a trial early on a plain breach;
keeping trial records over time; a sample that helps, once a lever a record-only system can pull
exists (`CHANGES_NEEDED.md` §19.10).
