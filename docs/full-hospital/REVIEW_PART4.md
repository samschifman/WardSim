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

## 2. What was not checked, and how to check it

Everything that needs the real stack is in one batch, because the podman machine's disk filled
during H76 (section 4). With the disk freed, in this order:

```bash
uv run python trial/acceptance/h76_stack.py --out working/part4-h76      # sameness, boundary, clean runs, timings
uv run python trial/acceptance/h79_gate.py --out working/part4-h79       # T7's gate: is "seen" earned?
uv run wardsim-trial run samples/early-beds/trial-short.yaml --yes       # the tutorial
uv run wardsim-trial run samples/early-beds/trial.yaml --yes --viewer    # H83's comparison; H84's viewer
```

Run the H76 script from a frozen copy of the source if anything is being built meanwhile (its
build must not move). Then compare the sample's report with
`working/part4-levers/bed-early.md` (the in-process lever, made again on this build) as §4.14 of
the plan says: about as many tasks (within 5%), the same measures moved the same way with
intervals that overlap, and section 2 of the report saying the hospital did less.

Not checked anywhere yet: Keycloak as an issuer (the third of H77's three; the same check as the
other two), whether HAPI 7.4.0 logs `X-Request-ID`, how long HAPI takes to empty after a two-week
run, the stream's delay, a five-minute `prepare`.

## 3. What was assumed

`DECISIONS.md` 364–382; the ones a reviewer may most want to question:

- **"Seen up to N" is not built** (378): its gate is the real-stack measurement above.
- **Write refused only once a run is made** (374), not before any run.
- **One pair of images per build** (376); old builds' images are never removed by the runner.
- **"Discharges a day" is departures** (381).
- **The viewer's proxy carries an observer's token** on a trial stack (382), a change to
  `ui/nginx.conf.template` that adds nothing in development.

## 4. What was found

`CHANGES_NEEDED.md` §21 (planning) and §22 (building). The one that needs Sam: **the podman
machine's disk is full.** Six images from H76's first runs
(`localhost/wardsim-trial-h76-{fixture,boundary,clean}-{sim-engine,api}:latest`, about 3 GB) are
there; removing them was refused to this session. Other containers on the machine may be affected
until space is freed.

Also: an API that answers before HAPI does (worked around: the stack waits for `/readyz`); the
stream's resume reads the run from the start (22.4); a test that left a warm-up thread behind
slowed `make ci` (fixed in the test).

## 5. Open points (plan §7)

Whether "seen" should become the only way, once measured; carried state from another trial;
whether the record should say who wrote; parallel seeds; stopping a trial early on a plain breach;
keeping trial records over time; a sample that helps, once a lever a record-only system can pull
exists (`CHANGES_NEEDED.md` §19.10).
