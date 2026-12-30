# SPDX-License-Identifier: Apache-2.0
"""A trial: arms, comparisons, a ledger written ahead, a pin, and a report (part 4, H81).

The record is written beside the specification (``trials/<name>/``)::

    trial.yaml            the specification as run
    provenance.json       the runner's version, the simulator build, what was attached (§4.9)
    plan.json             what was to be run and the estimate
    ledger.json           every execution: arm, seed, repeat, attempt, lane, outcome, steps
    pin.json              what the trial is pinned to once its first test run is made
    sameness.json         the gate of T15: is a run on the stack the run made with no services?
    arms/<arm>/index.json the full run-set index of an arm
    pairs/<a>-vs-<b>/{a,b}.index.json   the indexes as judged: only seeds valid on both sides
    stacks-up.json        the runner's own stacks not yet taken down (0.11.0)
    lanes/<n>/stack-runs/ the bundles of each lane after the first, whose are in stack-runs/
    runs/<arm>/seed-<n>-r<k>-a<j>/      run card, outcome, the kept fields of the return card
    judgements/<a>-vs-<b>.json, judgements/<a>-vs-<b>.md, report.md
    judgements/<a>-vs-<b>.<scenario>.json and .md   each scenario the trial names (0.10.1)
    kept/                 only if asked (``keep:``); never quoted by the report

With ``baselines.store`` (0.10.2) the headless runs and the warm-ups are kept in the store, not
under ``headless-runs/`` and ``warm-ups/`` here: the simulator reuses a run there by its whole
identity, whichever trial made it.

With ``stack.managed.lanes`` above one (0.11.0) that many test runs are made at once, each lane
on a stack of its own with its own driver; the ledger, the stop and the limits are the trial's.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import threading
import time
import uuid
from collections import deque
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from wardsim_contracts.run_set import (
    DeclaredDifference,
    RunOutcome,
    RunSet,
    RunSetIndex,
    Told,
    told_words,
)
from wardsim_contracts.trial import (
    JUDGED,
    NOT_THE_SYSTEMS,
    Arm,
    Comparison,
    Ledger,
    LedgerEntry,
    Pin,
    TrialOutcome,
)

from . import __version__
from .lifecycle import Driver, Folders, RunPlan, Where, drained_or_why, scratch_folder
from .limits import limits_summary, reach, run_wall_seconds, wall_problems
from .outside import Judge, Simulator
from .sameness import check_one_seed, run_on_stack
from .spec import Loaded, declaration_digest, digest, lanes_of

DEFAULT_JUDGE = ("uv", "run", "wardsim-judge")

#: The heading a scenario judgement's report gives what every scenario of the hospital shares.
SHARED_COSTS = "\n## Shared costs\n"


class TrialError(RuntimeError):
    """A trial that cannot go on, with the reason."""


def say(line: str) -> None:
    """A line of the trial's log, out as it is written: a file it is sent to is read while the
    trial runs, for days (WardLab item 25)."""
    print(line, flush=True)


# ------------------------------------------------------------------------- the ledger


class LedgerFile:
    """The ledger, saved before anything is asked of the stack and after every step. Each change
    is made and saved under ``lock``: the lanes of a trial write to one ledger."""

    def __init__(self, path: Path, trial: str) -> None:
        self.path = path
        self.lock = threading.RLock()
        self.ledger = (
            Ledger.model_validate_json(path.read_text()) if path.exists() else Ledger(trial=trial)
        )

    def save(self) -> None:
        tmp = self.path.with_suffix(".part")
        tmp.write_text(self.ledger.model_dump_json(by_alias=True, indent=2))
        tmp.replace(self.path)

    @property
    def entries(self) -> list[LedgerEntry]:
        return list(self.ledger.entries)

    def add(self, entry: LedgerEntry) -> None:
        with self.lock:
            self.ledger = self.ledger.model_copy(update={"entries": (*self.ledger.entries, entry)})
            self.save()

    def update(self, attempt_id: str, **changes: Any) -> LedgerEntry:
        with self.lock:
            entries = list(self.ledger.entries)
            for i, e in enumerate(entries):
                if e.attempt_id == attempt_id:
                    entries[i] = e.model_copy(update=changes)
                    self.ledger = self.ledger.model_copy(update={"entries": tuple(entries)})
                    self.save()
                    return entries[i]
        raise KeyError(attempt_id)

    def step(self, attempt_id: str, step: str) -> None:
        with self.lock:
            entry = next(e for e in self.ledger.entries if e.attempt_id == attempt_id)
            self.update(attempt_id, steps=(*entry.steps, step))

    def add_wall(self, seconds: float) -> None:
        with self.lock:
            self.ledger = self.ledger.model_copy(
                update={"wall_seconds": self.ledger.wall_seconds + seconds}
            )
            self.save()


# -------------------------------------------------------------------- the stack used


@dataclass
class StackUse:
    """The stack a trial runs on: its operator face, how the system reaches it, where bundles
    are, and whether the runner owns it."""

    client: Any
    where: Where
    owned: bool
    close: Callable[[], None]
    managed: Any = None
    #: For a given stack: that it refused a call with no credential and one with a wrong one.
    credentials_checked: bool = False
    #: The lane it is for, from 1.
    lane: int = 1


def asks_for_credentials(api: str, timeout: float = 10.0) -> str | None:
    """None when the stack refuses a call with no credential and one with a wrong credential
    (401 both); else what it did. An open development API answers everyone as the operator, and
    every agent would be one too (second review, finding 4a)."""
    import httpx

    # A protected read: the observer's list of runs answers GET, 401 without a credential (the
    # operator's /api/sim/runs is POST only, and a secured API answers a GET there with 405:
    # third review, finding 1).
    url = f"{api.rstrip('/')}/api/observer/runs"
    for label, headers in (
        ("no credential", {}),
        ("a wrong credential", {"Authorization": f"Bearer wrong-{uuid.uuid4().hex}"}),
    ):
        try:
            status = httpx.get(url, headers=headers, timeout=timeout).status_code
        except httpx.HTTPError as exc:
            return f"it could not be asked ({exc})"
        if status != 401:
            return f"it answered {status} to a call with {label}"
    return None


StackOpener = Callable[["Trial", int], StackUse]


def lane_project(project: str, lane: int) -> str:
    """The compose project of a lane: the first has the specification's own."""
    return project if lane == 1 else f"{project}-lane-{lane}"


def open_stack(trial: Trial, lane: int = 1) -> StackUse:
    """The specification's stack: the runner's own, or a given one. Each lane after the first
    has its own project, a free port and its own folder of bundles."""
    from .stack import ManagedStack, StackClient

    spec, loaded = trial.spec, trial.loaded
    if spec.stack.given is not None:
        given = spec.stack.given
        token = os.environ.get(given.operator_token_env, "")
        if not token:
            raise TrialError(f"no operator token in ${given.operator_token_env}")
        refused = asks_for_credentials(given.api)
        if refused is not None:
            raise TrialError(
                f"the given stack at {given.api} does not ask for credentials: {refused}. A "
                "trial needs a stack where an agent cannot act as the operator"
            )
        client = StackClient(given.api, token)
        runs = loaded.resolve(given.runs_dir) if given.runs_dir else None
        fetch = None if runs is not None else client.fetch_bundle
        return StackUse(
            client,
            Where(given.api_from_system or given.api, runs, fetch),
            owned=False,
            close=client.close,
            credentials_checked=True,
        )
    managed = spec.stack.managed
    assert managed is not None
    content = loaded.resolve(spec.simulator.content)
    stack = ManagedStack(
        repo=Path(os.environ.get("WARDSIM_TRIAL_REPO", content.parent)).resolve(),
        content=content,
        runs=trial.record / "stack-runs"
        if lane == 1
        else trial.record / "lanes" / str(lane) / "stack-runs",
        warm_ups=trial.warm_ups,
        project=lane_project(managed.project, lane),
        api_port=managed.api_port if lane == 1 else 0,
        image_tag=trial.image_tag,
        event_login=managed.event_login,
        viewer=managed.viewer or trial.viewer,
        trace_link=spec.trace_link or "",
    )
    trial.stack_up(stack.project, True)
    try:
        client = stack.up()
    except BaseException:
        # Never leave containers, volumes or the broker's passwords behind (code review, 6).
        try:
            stack.down()
            trial.stack_up(stack.project, False)
        except Exception:
            pass
        raise
    trial.image_tag = stack.image_tag
    if stack.viewer_address:
        where = f"lane {lane}'s run in progress" if trial.lanes > 1 else "the run in progress"
        trial.log(f"the viewer follows {where} at {stack.viewer_address}")

    def close() -> None:
        client.close()
        stack.down()
        trial.stack_up(stack.project, False)

    return StackUse(
        client,
        Where(managed.api_from_system or stack.api, stack.runs),
        owned=True,
        close=close,
        managed=stack,
        lane=lane,
    )


# ----------------------------------------------------------------------------- a trial


@dataclass
class Execution:
    arm: str
    seed: int
    repeat: int


@dataclass
class Trial:
    loaded: Loaded
    open_stack: StackOpener = open_stack
    simulator: Simulator | None = None
    judge: Judge | None = None
    environ: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    log: Callable[[str], None] = say
    #: Start the viewer beside the runner's own stack (``--viewer``).
    viewer: bool = False
    #: How often the driver looks at a running run; None is the driver's own default.
    watch_seconds: float | None = None
    #: The wall clock a test run's limit is measured by (tests give their own).
    now: Callable[[], float] = time.monotonic

    def __post_init__(self) -> None:
        spec = self.loaded.spec
        self.spec = spec
        self.record = self.loaded.record
        self.record.mkdir(parents=True, exist_ok=True)
        #: Where headless baselines and warm-ups are kept: a shared store, or this record.
        self.store = (
            self.loaded.resolve(spec.baselines.store) if spec.baselines.store is not None else None
        )
        keep = self.store if self.store is not None else self.record
        self.headless_runs = keep / "headless-runs"
        self.warm_ups = keep / "warm-ups"
        self.ledger = LedgerFile(self.record / "ledger.json", spec.name)
        added = self.record / ADDED_SEEDS
        if added.exists():
            more = [int(x) for x in json.loads(added.read_text()) if int(x) not in spec.seeds]
            if more:
                self._use_seeds((*spec.seeds, *more))
                spec = self.spec
        root = self.loaded.root
        if self.simulator is None:
            self.simulator = Simulator(
                list(spec.simulator.argv),
                self.loaded.resolve(spec.simulator.content),
                self.headless_runs,
                root,
            )
        if self.judge is None:
            argv = list(spec.judge.argv) if spec.judge is not None else list(DEFAULT_JUDGE)
            self.judge = Judge(argv, root)
        self._stop = False
        #: Set to end every run in hand, whichever lane's.
        self._end_runs = threading.Event()
        #: A lane has failed: the others finish the run in hand and make no other.
        self._halt = False
        #: How many test runs are made at once (0.11.0).
        self.lanes = lanes_of(spec)
        #: The images' tag, once the first lane's stack has made sure of them.
        self.image_tag = ""

    # -------------------------------------------------------------- run sets of the arms

    def run_set(self, arm: Arm, seeds: tuple[int, ...] | None = None) -> RunSet:
        run, spec = self.spec.run, self.spec
        body: dict[str, Any] = {
            "name": f"{spec.name}-{arm.name}",
            "manifest": run.manifest,
            "seeds": list(seeds or spec.seeds),
            "configuration": run.configuration.model_dump(by_alias=True, exclude_none=True),
            "overrides": run.overrides,
            "disruptions": list(run.disruptions) if run.disruptions is not None else None,
        }
        for key, value in (("length", run.length), ("start", run.start), ("warmUp", run.warm_up)):
            if value is not None:
                body[key] = value
        if arm.attached is not None:
            body["attached"] = [arm.attached.label]
            body["attachOptions"] = {
                arm.attached.label: {
                    "declaration": declaration_digest(arm.attached),
                    "options": digest(arm.attached.options),
                }
            }
        return RunSet.model_validate(body)

    def clock(self) -> dict[str, Any]:
        """The clock every test run is made with: what the specification's ``clock`` gives, the
        simulator's own defaults for the rest. Sent even when empty, so a test run never has the
        clock of the run manifest, which is written for runs with nobody to wait for
        (decision 407)."""
        return self.spec.clock.model_dump(by_alias=True, exclude_none=True)

    def executions(self, seeds: tuple[int, ...] | None = None) -> list[Execution]:
        """Every test execution, in a fixed order: seed by seed, arm by arm, repeat by repeat
        (carried state goes in this order; added seeds go after)."""
        found = []
        for seed in seeds or self.spec.seeds:
            for arm in self.spec.arms:
                if arm.attached is None:
                    continue
                for repeat in range(arm.repeats):
                    found.append(Execution(arm.name, seed, repeat))
        return found

    # -------------------------------------------------------------------------- plan

    def plan(self) -> dict[str, Any]:
        baselines = [a.name for a in self.spec.arms if a.attached is None]
        tests = self.executions()
        done = {
            (e.arm, e.seed, e.repeat)
            for e in self.ledger.entries
            if e.outcome is not None and e.outcome.outcome not in NOT_THE_SYSTEMS
        }
        plan = {
            "trial": self.spec.name,
            "baselineArms": baselines,
            "testRuns": [
                {
                    "arm": e.arm,
                    "seed": e.seed,
                    "repeat": e.repeat,
                    "done": (e.arm, e.seed, e.repeat) in done,
                }
                for e in tests
            ],
            "comparisons": [c.name for c in self.spec.comparisons],
            "limits": limits_summary(self.loaded),
            "lanes": self.lanes,
            "estimate": self.estimate(),
        }
        (self.record / "plan.json").write_text(json.dumps(plan, indent=2))
        return plan

    def estimate(self) -> dict[str, Any]:
        """A floor, counted from each arm's baseline bundles where they exist: the instants that
        publish something followed, times the tail; plus what a test run has cost so far."""
        found: dict[str, Any] = {}
        tail = self.spec.clock.tail_seconds
        costs = [
            e.outcome.times.get("ended", 0.0)
            for e in self.ledger.entries
            if e.outcome is not None and e.outcome.times
        ]
        if costs:
            found["wallSecondsPerTestRunSoFar"] = round(sum(costs) / len(costs), 1)
        index = self.record / "arms"
        for arm in self.spec.arms:
            if arm.attached is None or not arm.attached.follows.subjects:
                continue
            base = next((a for a in self.spec.arms if a.attached is None), None)
            path = index / (base.name if base else "") / "index.json"
            if base is None or not path.exists():
                continue
            bundles = RunSetIndex.model_validate_json(path.read_text()).bundles()
            first = next(iter(bundles.values()), None)
            if first is None:
                continue
            instants = followed_instants(Path(first), arm.attached.follows.subjects)
            found[arm.name] = {
                "followedInstantsPerRun": instants,
                "tailSecondsPerRunFloor": None if tail is None else round(instants * tail, 1),
            }
        return found

    # --------------------------------------------------------------------------- run

    def write_specification(self) -> None:
        shutil.copy(self.loaded.path, self.record / "trial.yaml")
        gitignore = self.record / ".gitignore"
        if not gitignore.exists():
            gitignore.write_text(
                "kept/\nstack-runs/\nlanes/\nheadless-runs/\nwarm-ups/\nfetched/\nstate/\n"
            )

    def baselines(self, stack: StackUse | None = None, *, on_stack: bool = False) -> None:
        """Every arm with nothing attached: headless and reused by identity, or on the stack if
        the gate of T15 said so."""
        for arm in self.spec.arms:
            if arm.attached is not None:
                continue
            where = self.record / "arms" / arm.name
            where.mkdir(parents=True, exist_ok=True)
            run_set = self.run_set(arm)
            if not on_stack:
                assert self.simulator is not None
                index = self.simulator.run_set(
                    run_set,
                    where,
                    env={"WARDSIM_WARM_UP_CACHE": str(self.warm_ups)},
                    parallel=self.lanes,
                )
            else:
                assert stack is not None
                runs = []
                for seed in self.spec.seeds:
                    made = run_on_stack(
                        stack.client,
                        run_set.model_copy(),
                        seed,
                        runs_dir=stack.where.runs_dir,
                        fetch_into=self.record / "fetched",
                        attempt=self.own_attempt("baseline"),
                    )
                    runs.append(
                        RunOutcome(
                            seed=seed,
                            status="ran",
                            bundle=str(made.bundle),
                            run_spec_digest=made.identity.run_spec_digest,
                            simulation_digest=made.identity.simulation_digest,
                        )
                    )
                index = RunSetIndex(run_set=run_set, build=made.identity.build, runs=tuple(runs))
            (where / "index.json").write_text(index.model_dump_json(by_alias=True, indent=2))
            self._baseline_sources(arm.name, index, on_stack=on_stack)
            failed = [r.seed for r in index.runs if r.status == "failed"]
            if failed:
                self.log(f"baseline {arm.name}: seeds {failed} failed")

    def _baseline_sources(self, arm: str, index: RunSetIndex, *, on_stack: bool) -> None:
        """For each seed of a baseline: made by this trial, or reused (from the store, or from
        an earlier session of this trial). The first word for a seed stands; a baseline run on
        the stack after a failed gate replaces it."""
        path = self.record / BASELINE_SOURCES
        found: dict[str, dict[str, str]] = json.loads(path.read_text()) if path.exists() else {}
        seeds = found.setdefault(arm, {})
        for r in index.runs:
            if on_stack:
                seeds[str(r.seed)] = "made on the stack"
            elif str(r.seed) not in seeds and r.status in ("ran", "reused"):
                seeds[str(r.seed)] = "made" if r.status == "ran" else "reused"
        path.write_text(json.dumps(found, indent=2, sort_keys=True))

    def record_id(self) -> str:
        """This trial record's own id, made once: two records may share a trial's name."""
        path = self.record / RECORD_ID
        if not path.exists():
            path.write_text(uuid.uuid4().hex[:12])
        return path.read_text().strip()

    def own_attempts(self) -> set[str]:
        path = self.record / OWN_ATTEMPTS
        return set(json.loads(path.read_text())) if path.exists() else set()

    def own_attempt(self, what: str) -> str:
        """An attempt id for a run the runner makes for itself (the gate, baselines on the
        stack), written down before the run is made, so ``reconcile`` after a crash knows the
        run is this record's, by its exact id (second review, finding 7)."""
        attempt = f"{self.spec.name}/{self.record_id()}/{what}/{uuid.uuid4().hex[:8]}"
        path = self.record / OWN_ATTEMPTS
        path.write_text(json.dumps(sorted(self.own_attempts() | {attempt}), indent=2))
        return attempt

    def gate(self, stack: StackUse) -> bool:
        """T15: one run on the stack with nothing attached, for the trial's first seed, must be
        the headless baseline's. Recorded; on a difference, baselines go to the stack. Made on
        the first lane's stack only: every lane's is the same images and configuration, and
        ``check_build`` asks each its build (decision 466)."""
        path = self.record / "sameness.json"
        if path.exists():
            return bool(json.loads(path.read_text())["same"])
        base = next((a for a in self.spec.arms if a.attached is None), None)
        if base is None:
            return True
        index = RunSetIndex.model_validate_json(
            (self.record / "arms" / base.name / "index.json").read_text()
        )
        seed = self.spec.seeds[0]
        bundle = index.bundles().get(seed)
        if bundle is None:
            raise TrialError(f"no headless baseline for seed {seed}")
        result = check_one_seed(
            stack.client,
            self.run_set(base),
            seed,
            Path(bundle),
            runs_dir=stack.where.runs_dir,
            fetch_into=self.record / "fetched",
            attempt=self.own_attempt("sameness"),
        )
        path.write_text(json.dumps(result.as_dict(), indent=2))
        if not result.same:
            self.log(
                "the stack's run is not the headless one: every baseline runs on the stack"
                + (", and none is shared through the store" if self.store is not None else "")
                + f". From 0.10.1 that is a fault to report, with {path}"
            )
        return result.same

    def pin(self) -> Pin:
        """What the trial is pinned to (plan §4.12): the build; by arm, the baseline's run
        specification digest, or the test arm's declaration, options, clock and run set; every
        digest the runner took itself."""
        arms: dict[str, dict[str, str]] = {}
        build = ""
        for arm in self.spec.arms:
            run_set = self.run_set(arm)
            entry = {
                "runSet": digest(
                    run_set.model_dump(mode="json", by_alias=True, exclude={"seeds", "name"})
                ),
                "manifest": self.manifest_digest(),
            }
            path = self.record / "arms" / arm.name / "index.json"
            if arm.attached is None and path.exists():
                index = RunSetIndex.model_validate_json(path.read_text())
                build = index.build
                specs = {r.run_spec_digest for r in index.runs if r.run_spec_digest}
                entry["runSpec"] = ",".join(sorted(s for s in specs if s))
            if arm.attached is not None:
                entry["declaration"] = declaration_digest(arm.attached)
                entry["options"] = digest(arm.attached.options)
                entry["clock"] = digest(self.clock())
                if arm.tell:
                    # Only when told: any other arm's pin is as it was before 0.12.1.
                    entry["tell"] = ",".join(arm.tell)
            arms[arm.name] = entry
        taken: dict[str, str] = {}
        for arm in self.spec.arms:
            if arm.attached is None:
                continue
            for source in arm.attached.provenance.sources:
                taken[f"{arm.name}:{source}"] = file_digest(self.loaded.resolve(source))
        return Pin(build=build, arms=arms, taken=taken)

    def manifest_digest(self) -> str:
        content = self.loaded.resolve(self.spec.simulator.content)
        path = content / "runs" / f"{self.spec.run.manifest}.yaml"
        return file_digest(path) if path.exists() else ""

    def check_pin(self) -> None:
        path = self.record / "pin.json"
        now = self.pin()
        if not path.exists():
            path.write_text(now.model_dump_json(by_alias=True, indent=2))
            return
        was = Pin.model_validate_json(path.read_text())
        differ = []
        if was.build != now.build:
            differ.append(f"the simulator build ({was.build} → {now.build})")
        for arm, fields in was.arms.items():
            for key, value in fields.items():
                if now.arms.get(arm, {}).get(key) != value:
                    differ.append(f"{arm}: {key}")
        # What was not pinned is compared too for this one: a told arm must be in the pin, which is
        # where its mark is read from (``told``).
        for arm, fields in now.arms.items():
            if "tell" in fields and "tell" not in was.arms.get(arm, {}):
                differ.append(f"{arm}: tell")
        for key, value in was.taken.items():
            if now.taken.get(key) != value:
                differ.append(f"taken: {key}")
        if differ:
            raise TrialError(
                "this trial's pin has changed, so its runs would not be the same experiment: "
                + "; ".join(differ)
                + ". Start a new trial."
            )

    def run(self, *, seeds: tuple[int, ...] | None = None, batch: int = 0) -> str:
        """Run every execution not yet done, then judge and report. Stopped by a ``STOP`` file
        in the record or an interrupt, after the run in hand is stopped cleanly."""
        began = time.monotonic()
        for note in wall_problems(self.loaded)[1]:
            self.log(f"note: {note}")
        self.write_specification()
        self.baselines()
        self.check_pin()
        self.plan()
        with self._stop_on_signal():
            stacks: list[StackUse] = []
            try:
                self.open_stacks(stacks, seeds)
                self.reconcile(stacks)
                for stack in stacks:
                    self.check_build(stack)
                if not self.gate(stacks[0]):
                    self.baselines(stacks[0], on_stack=True)
                self.write_provenance(stacks[0])
                with self._systems_up():
                    self.drive_all(stacks, seeds=seeds, batch=batch, began=began)
            finally:
                try:
                    self.close_stacks(stacks)
                finally:
                    self.ledger.add_wall(time.monotonic() - began)
        if self._stop:
            # Named by the CLI only because it exists (WardLab item 21): what was run, and what
            # it cost, with nothing judged and nothing an earlier judging wrote taken away.
            self.write_stopped_report()
            return "stopped"
        return self.judge_and_report()

    def left_to_do(self, seeds: tuple[int, ...] | None) -> int:
        """How many executions still need a test run."""
        return sum(1 for e in self.executions(seeds) if not self.finished(e))

    def open_stacks(self, stacks: list[StackUse], seeds: tuple[int, ...] | None) -> None:
        """A stack for each lane, put in ``stacks`` as it opens so that whatever is open is
        closed. The first alone, since it builds the images if there are none; then the others
        at once. Never more than there are runs left to make."""
        wanted = max(1, min(self.lanes, self.left_to_do(seeds)))
        self.clear_left_over(wanted)
        stacks.append(self.open_stack(self, 1))
        if wanted == 1:
            return
        failed: list[Exception] = []
        with ThreadPoolExecutor(wanted - 1) as pool:
            for made in [pool.submit(self.open_stack, self, n) for n in range(2, wanted + 1)]:
                try:
                    stacks.append(made.result())
                except Exception as exc:
                    failed.append(exc)
        if failed:
            raise failed[0]

    def close_stacks(self, stacks: list[StackUse]) -> None:
        """Every one is closed, whatever becomes of another."""
        failed: list[Exception] = []
        for stack in stacks:
            try:
                stack.close()
            except Exception as exc:
                failed.append(exc)
        if failed:
            raise failed[0]

    def stack_up(self, project: str, up: bool) -> None:
        """Keep the list of the runner's own stacks not yet taken down, written before one is
        brought up: a runner that dies leaves its lanes' stacks, and the next may have fewer."""
        with self.ledger.lock:
            path = self.record / STACKS_UP
            held = set(json.loads(path.read_text())) if path.exists() else set()
            held = held | {project} if up else held - {project}
            path.write_text(json.dumps(sorted(held)))

    def clear_left_over(self, wanted: int) -> None:
        """Take down the stacks a runner that died left, but for those this session opens again
        under the same project."""
        managed, path = self.spec.stack.managed, self.record / STACKS_UP
        if managed is None or not path.exists():
            return
        from .stack import ManagedStack

        ours = {lane_project(managed.project, n) for n in range(1, wanted + 1)}
        for project in sorted(set(json.loads(path.read_text())) - ours):
            nowhere = self.record
            left = ManagedStack(nowhere, nowhere, nowhere, nowhere, project=project)
            if left.clear():
                self.log(f"took down the stack {project}, left by a runner that stopped")
            self.stack_up(project, False)

    def write_stopped_report(self) -> None:
        """Sections 1 and 7, nothing judged; unless a comparison has a judgement from an earlier
        session, whose report is left as it was (decision 459)."""
        judgements = self.record / "judgements"
        if (
            any((judgements / f"{c.name}.json").exists() for c in self.spec.comparisons)
            and (self.record / "report.md").exists()
        ):
            self.log(
                "stopped: the report of the earlier judging is left as it was; "
                "`wardsim-trial judge` judges again with what there is now"
            )
            return
        completion = self.completion()
        judged: dict[str, Any] = {}
        for comparison in self.spec.comparisons:
            seeds = sorted(
                set(completion[comparison.baseline]["validSeeds"])
                & set(completion[comparison.test]["validSeeds"])
            )
            judged[comparison.name] = {
                "seeds": seeds,
                "leftOut": sorted(set(self.spec.seeds) - set(seeds)),
                "status": "not yet judged",
            }
        (self.record / "report.md").write_text(self.report(completion, judged, stopped=True))

    def check_build(self, stack: StackUse) -> None:
        base = next((a for a in self.spec.arms if a.attached is None), None)
        if base is None:
            return
        index = RunSetIndex.model_validate_json(
            (self.record / "arms" / base.name / "index.json").read_text()
        )
        try:
            build = str(stack.client.build())
        except Exception:
            return
        if build and index.build and build != index.build:
            raise TrialError(
                f"the stack is build {build}, the baselines were made on {index.build}: a pair "
                "across builds is refused"
            )

    def write_provenance(self, stack: StackUse) -> None:
        attached = {}
        for arm in self.spec.arms:
            if arm.attached is None:
                continue
            d = arm.attached
            attached[arm.name] = {
                "claimed": {
                    "label": d.label,
                    "commit": d.provenance.commit,
                    "images": list(d.provenance.images),
                    "declaration": declaration_digest(d),
                    "options": digest(d.options),
                    **(
                        {"version": d.provenance.version, "claims": d.provenance.claims}
                        if "claims" in d.keep
                        else {}
                    ),
                },
                "taken": {s: file_digest(self.loaded.resolve(s)) for s in d.provenance.sources},
                "state": d.state.mode,
                "fresh": d.state.fresh or ("process" if d.stays else None),
                "unverified": "WardSim can check none of the system's own claims",
            }
        managed = self.spec.stack.managed is not None
        provenance = {
            "runner": __version__,
            "stack": "managed" if managed else "given",
            "lanes": self.lanes,
            "stackBoundary": "verified: only the API published, credentials required"
            if managed
            else "credentials verified (no credential and a wrong one both refused); declared "
            "dedicated, not verified: whether its FHIR server and "
            "broker are private, and whether anyone else uses it",
            "configuration": self.spec.run.configuration.model_dump(
                by_alias=True, exclude_none=True
            ),
            "attached": attached,
            "baselines": {
                "store": str(self.store) if self.store is not None else None,
                "seeds": json.loads((self.record / BASELINE_SOURCES).read_text())
                if (self.record / BASELINE_SOURCES).exists()
                else {},
            },
        }
        (self.record / "provenance.json").write_text(json.dumps(provenance, indent=2))

    @contextmanager
    def _stop_on_signal(self) -> Iterator[None]:
        previous = signal.getsignal(signal.SIGINT)

        def stop(_signum: int, _frame: Any) -> None:
            self._stop = True
            self._end_runs.set()

        try:
            signal.signal(signal.SIGINT, stop)
        except ValueError:  # not the main thread
            previous = None
        try:
            yield
        finally:
            if previous is not None:
                signal.signal(signal.SIGINT, previous)

    def stopping(self) -> bool:
        if (self.record / "STOP").exists():
            self._stop = True
        return self._stop

    def reconcile(self, stacks: list[StackUse]) -> None:
        """After a crash (plan §4.12): each attempt not closed is stopped and drained if a stack
        holds it, and recorded as ``interrupted``; one whose outcome was saved is completed from
        what was saved. A run on a stack that is not this trial's is never touched: every stack
        is looked at before any is cleared or anything is written."""
        held = [(stack, state) for stack in stacks if (state := self._held(stack)) is not None]
        for stack, state in held:
            self._clear(stack, state, str(state.get("attempt")))
        for entry in self.ledger.entries:
            if entry.closed:
                continue
            if entry.outcome is not None:
                self.ledger.update(entry.attempt_id, steps=(*entry.steps, "closed"))
                continue
            outcome = TrialOutcome(
                attempt_id=entry.attempt_id,
                arm=entry.arm,
                seed=entry.seed,
                repeat=entry.repeat,
                attempt=entry.attempt,
                outcome="interrupted",
                run_id=entry.run_id,
                reasons=("the runner stopped watching this run; it is run again",),
            )
            self.ledger.update(entry.attempt_id, outcome=outcome, steps=(*entry.steps, "closed"))

    def _held(self, stack: StackUse) -> dict[str, Any] | None:
        """The state of a stack holding a run of this trial's to be cleared; None if there is
        nothing to clear."""
        state: dict[str, Any] = stack.client.state()
        known = {e.attempt_id for e in self.ledger.entries}
        held = state.get("attempt")
        # Only the exact ids this record wrote down are its own: a trial's name is not unique,
        # and a run of another trial of the same name is never touched (second review, 7).
        own = isinstance(held, str) and held in self.own_attempts()
        if not state.get("runId") or state.get("state") in ("IDLE", None):
            return None
        if not own and held not in known:
            raise TrialError(
                f"the stack holds the run {state.get('runId')} (attempt {held!r}), which is "
                "not this trial's: it is left untouched, and the trial stops"
            )
        return state

    def _clear(self, stack: StackUse, state: dict[str, Any], attempt: str) -> None:
        """Stop and reset a run of this trial's left on the stack, and drain the gateway: a
        stack that will not drain is not fit for the next run (second review, finding 5)."""
        try:
            if state.get("state") in ("RUNNING", "PAUSED", "SEEDING"):
                stack.client.stop()
            stack.client.reset()
        except Exception as exc:
            self.log(f"reconcile {attempt}: {exc}")
        unclean = drained_or_why(stack.client)
        if unclean is not None:
            raise TrialError(f"after the run of {attempt}: {unclean}; no further run is made")

    def counted(self, arm: str, seed: int, repeat: int) -> list[LedgerEntry]:
        return [
            e
            for e in self.ledger.entries
            if (e.arm, e.seed, e.repeat) == (arm, seed, repeat) and e.outcome is not None
        ]

    def finished(self, execution: Execution) -> bool:
        """Whether an execution needs no further run: one may be judged, or its attempts are
        spent."""
        done = self.counted(execution.arm, execution.seed, execution.repeat)
        return (
            any(e.outcome is not None and e.outcome.judged for e in done)
            or len(self.charged(done)) >= self.spec.limits.attempts
        )

    @staticmethod
    def charged(done: list[LedgerEntry]) -> list[LedgerEntry]:
        return [
            e for e in done if e.outcome is not None and e.outcome.outcome not in NOT_THE_SYSTEMS
        ]

    def drive_all(
        self,
        stacks: list[StackUse],
        *,
        seeds: tuple[int, ...] | None,
        batch: int,
        began: float,
    ) -> None:
        """Every execution not yet done, taken in order: by the one stack here, or by whichever
        lane is free. When a lane fails, the others finish the run in hand and make no other,
        and the trial stops with that lane's reason."""
        waiting = deque(self.executions(seeds))
        measured = self.measured_period()
        if len(stacks) == 1:
            self._drive_lane(stacks[0], waiting, measured, batch, began)
            return
        failed: list[Exception] = []

        def lane(stack: StackUse) -> None:
            try:
                self._drive_lane(stack, waiting, measured, batch, began)
            except Exception as exc:
                self._halt = True
                failed.append(exc)
                self.log(f"lane {stack.lane} failed: {exc}; the others finish the run in hand")

        threads = [threading.Thread(target=lane, args=(s,), name=f"lane-{s.lane}") for s in stacks]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        if failed:
            raise failed[0]

    def told(self, arm: Arm) -> tuple[Told, ...]:
        """What an arm's runs were told: as pinned, once the trial is, so that a specification
        changed since cannot take the mark off runs already made (``judge`` checks no pin)."""
        path = self.record / "pin.json"
        if not path.exists():
            return arm.tell
        pinned = Pin.model_validate_json(path.read_text()).arms.get(arm.name, {})
        return Arm.model_validate(
            {"name": arm.name, "tell": [t for t in pinned.get("tell", "").split(",") if t]}
        ).tell

    def paired_baseline(self, arm: Arm, seed: int) -> str | None:
        """The digest of the baseline run a told arm's run of this seed is paired with, from the
        bundle's own ``identity.json``, where the judge reads it too; None if there is none."""
        base = next(c.baseline for c in self.spec.comparisons if c.test == arm.name)
        path = self.record / "arms" / base / "index.json"
        try:
            bundle = RunSetIndex.model_validate_json(path.read_text()).bundles()[seed]
            identity = json.loads((Path(bundle) / "identity.json").read_text())
        except (OSError, ValueError, KeyError):
            return None
        return identity.get("simulationDigest") or None

    def _drive_lane(
        self,
        stack: StackUse,
        waiting: deque[Execution],
        measured: tuple[float | None, float | None],
        batch: int,
        began: float,
    ) -> None:
        log = self.log
        if self.lanes > 1:
            log = lambda line: self.log(f"lane {stack.lane}: {line}")  # noqa: E731
        driver = Driver(
            stack.client,
            stack.where,
            self.loaded.root,
            environ=self.environ,
            watch_seconds=self.watch_seconds,
            log=log,
            now=self.now,
            stop=self._end_runs,
        )
        limits = self.spec.limits
        run_wall, _given = run_wall_seconds(self.loaded)
        measured_from, measured_to = measured
        while True:
            try:
                execution = waiting.popleft()
            except IndexError:
                return
            arm = self.spec.arm(execution.arm)
            assert arm.attached is not None
            while True:
                if self.stopping() or self._halt:
                    return
                spent = self.ledger.ledger.wall_seconds + time.monotonic() - began
                if spent > limits.trial_wall_seconds:
                    log("the trial's wall-clock limit is reached")
                    self._stop = True
                    return
                if self.finished(execution):
                    break
                baseline = None
                if "baseline" in arm.tell:
                    baseline = self.paired_baseline(arm, execution.seed)
                    if baseline is None:
                        # Its seed could not be judged in the pair anyway (decision 494).
                        log(
                            f"{execution.arm} seed {execution.seed} r{execution.repeat}: not "
                            "made: it is told its paired baseline run, and that seed has none"
                        )
                        break
                done = self.counted(execution.arm, execution.seed, execution.repeat)
                attempt = len(self.charged(done)) + 1
                attempt_id = (
                    f"{self.spec.name}/{execution.arm}/{execution.seed}/"
                    f"{execution.repeat}/{uuid.uuid4().hex[:8]}"
                )
                with self.ledger.lock:
                    ordinal = len(self.ledger.entries)
                    entry = LedgerEntry(
                        attempt_id=attempt_id,
                        arm=execution.arm,
                        seed=execution.seed,
                        repeat=execution.repeat,
                        attempt=attempt,
                        ordinal=ordinal,
                        steps=("intended",),
                        batch=batch,
                        lane=stack.lane,
                    )
                    self.ledger.add(entry)
                state_in, state_out = self._state_folders(arm, ordinal)
                plan = RunPlan(
                    trial=self.spec.name,
                    arm=execution.arm,
                    seed=execution.seed,
                    repeat=execution.repeat,
                    attempt=attempt,
                    attempt_id=attempt_id,
                    ordinal=ordinal,
                    run_set=self.run_set(arm),
                    declaration=arm.attached,
                    clock=self.clock(),
                    run_wall_seconds=run_wall,
                    hold_limit=limits.hold_limit,
                    state_in=state_in,
                    state_out=state_out,
                    measured_from=measured_from,
                    measured_to=measured_to,
                    stop_file=self.record / "STOP",
                    baseline=baseline,
                )
                driver.on_step = self._stepper(attempt_id)
                name = f"seed-{execution.seed}-r{execution.repeat}-a{attempt}"
                folders = Folders(
                    record=self.record / "runs" / execution.arm / name,
                    scratch=scratch_folder(f"wardsim-trial-{name}-"),
                    kept=self.record / "kept" / execution.arm / name,
                    fetched=self.record / "fetched",
                )
                outcome = driver.run(plan, folders)
                shutil.rmtree(folders.scratch, ignore_errors=True)
                self.ledger.update(attempt_id, outcome=outcome, run_id=outcome.run_id)
                self.ledger.step(attempt_id, "closed")
                if driver.unclean is not None:
                    raise TrialError(
                        f"after {execution.arm} seed {execution.seed}: {driver.unclean}; the "
                        "next run is not made, so no write in flight can reach its record"
                    )
                got = reach(outcome)
                log(
                    f"{execution.arm} seed {execution.seed} r{execution.repeat} "
                    f"a{attempt}: {outcome.outcome}" + (f" (reached {got})" if got else "")
                )
                if outcome.outcome == "interrupted":
                    self._stop = True
                    return

    def measured_period(self) -> tuple[float | None, float | None]:
        """The measured part of each run, in simulated seconds as a bundle's identity counts
        them, from the first baseline bundle there is: every arm shares the run part, and what
        is attached changes neither its warm-up nor its length."""
        for arm in self.spec.arms:
            path = self.record / "arms" / arm.name / "index.json"
            if arm.attached is not None or not path.exists():
                continue
            index = RunSetIndex.model_validate_json(path.read_text())
            for bundle in index.bundles().values():
                try:
                    identity = json.loads((Path(bundle) / "identity.json").read_text())
                except (OSError, ValueError):
                    continue
                start, end = identity.get("measuredFrom"), identity.get("measuredTo")
                if isinstance(start, (int, float)):
                    return float(start), float(end) if isinstance(end, (int, float)) else None
        return None, None

    @contextmanager
    def _systems_up(self) -> Iterator[None]:
        """Each attached system's ``up`` once a trial, and its ``down`` after (plan §4.2)."""
        from .lifecycle import Hooks

        done: list[tuple[Hooks, Any]] = []
        scratch = scratch_folder("wardsim-trial-up-")
        try:
            for arm in self.spec.arms:
                d = arm.attached
                if d is None:
                    continue
                hooks = Hooks(d, self.loaded.root, scratch, self.environ)
                if d.up is not None:
                    hooks.call("up", d.up, None, {"trial": self.spec.name, "label": d.label})
                done.append((hooks, d))
            yield
        finally:
            for hooks, d in done:
                if d.down is not None:
                    try:
                        hooks.call("down", d.down, None, {"trial": self.spec.name})
                    except Exception as exc:
                        self.log(f"down for {d.label}: {exc}")
                hooks.end_all()
            shutil.rmtree(scratch, ignore_errors=True)

    def _stepper(self, attempt_id: str) -> Callable[[str], None]:
        def step(name: str) -> None:
            self.ledger.step(attempt_id, name)

        return step

    def _state_folders(self, arm: Arm, ordinal: int) -> tuple[Path | None, Path | None]:
        """Carried state: each run is handed what the last run of this arm that may be judged
        wrote, found from the ledger; a failed or abandoned attempt's folder is never handed on
        (code review, finding 2; assumption 383)."""
        assert arm.attached is not None
        if arm.attached.state.mode != "within-trial":
            return None, None
        root = self.record / "state" / arm.name
        root.mkdir(parents=True, exist_ok=True)
        good = [
            e.ordinal
            for e in self.ledger.entries
            if e.arm == arm.name
            and e.ordinal < ordinal
            and e.outcome is not None
            and e.outcome.judged
        ]
        state_in = root / f"out-{max(good)}" if good else None
        state_out = root / f"out-{ordinal}"
        state_out.mkdir(parents=True, exist_ok=True)
        return state_in, state_out

    # ------------------------------------------------------------------ judging, report

    def arm_index(self, arm: Arm) -> RunSetIndex:
        """An arm's full index: for a test arm, the last outcome of each seed and repeat."""
        if arm.attached is None:
            return RunSetIndex.model_validate_json(
                (self.record / "arms" / arm.name / "index.json").read_text()
            )
        runs = []
        build = ""
        for e in self.ledger.entries:
            if e.arm != arm.name or e.outcome is None:
                continue
            o = e.outcome
            if not build and o.bundle:
                identity = Path(o.bundle) / "identity.json"
                if identity.is_file():
                    build = str(json.loads(identity.read_text()).get("build") or "")
            runs.append(
                RunOutcome(
                    seed=o.seed,
                    repeat=o.repeat,
                    status=o.outcome,
                    bundle=o.bundle,
                    run_spec_digest=o.run_spec_digest,
                    simulation_digest=o.simulation_digest,
                    health=o.health or None,
                )
            )
        latest: dict[tuple[int, int], RunOutcome] = {}
        for r in runs:
            key = (r.seed, r.repeat or 0)
            if key not in latest or latest[key].status not in JUDGED:
                latest[key] = r
        index = RunSetIndex(
            contract="wardsim.run-set-index/2",
            run_set=self.run_set(arm),
            build=build,
            runs=tuple(latest[k] for k in sorted(latest)),
            dependent=arm.attached.state.mode == "within-trial" or None,
            told=self.told(arm),
        )
        where = self.record / "arms" / arm.name
        where.mkdir(parents=True, exist_ok=True)
        (where / "index.json").write_text(index.model_dump_json(by_alias=True, indent=2))
        return index

    def valid_seeds(self, arm: Arm, index: RunSetIndex) -> set[int]:
        """Seeds whose every repeat asked for is valid (T9)."""
        found = set()
        for seed in self.spec.seeds:
            if arm.attached is None:
                if any(
                    r.seed == seed and r.bundle and r.status in JUDGED | {"reused"}
                    for r in index.runs
                ):
                    found.add(seed)
                continue
            good = {r.repeat or 0 for r in index.runs if r.seed == seed and r.status in JUDGED}
            if good >= set(range(arm.repeats)):
                found.add(seed)
        return found

    def completion(self) -> dict[str, dict[str, Any]]:
        """By arm: runs asked for, valid, and each other outcome by count (T9)."""
        found: dict[str, dict[str, Any]] = {}
        for arm in self.spec.arms:
            index = self.arm_index(arm)
            counts: dict[str, int] = {}
            for r in index.runs:
                counts[r.status] = counts.get(r.status, 0) + 1
            asked = len(self.spec.seeds) * (arm.repeats if arm.attached else 1)
            found[arm.name] = {
                "asked": asked,
                "valid": sum(n for k, n in counts.items() if k in JUDGED | {"reused"}),
                "outcomes": counts,
                "validSeeds": sorted(self.valid_seeds(arm, index)),
            }
        return found

    def judge_and_report(self) -> str:
        completion = self.completion()
        judged: dict[str, Any] = {}
        incomplete = refused = False
        for comparison in self.spec.comparisons:
            name = comparison.name
            # What an earlier judging wrote never stands for this one (second review, 8).
            for stale in (
                self.record / "judgements" / f"{name}.json",
                self.record / "judgements" / f"{name}.md",
                *(self.record / "judgements").glob(f"{name}.*.json"),
                *(self.record / "judgements").glob(f"{name}.*.md"),
            ):
                stale.unlink(missing_ok=True)
            shutil.rmtree(self.record / "markers" / name, ignore_errors=True)
            seeds = sorted(
                set(completion[comparison.baseline]["validSeeds"])
                & set(completion[comparison.test]["validSeeds"])
            )
            left_out = sorted(set(self.spec.seeds) - set(seeds))
            entry: dict[str, Any] = {"seeds": seeds, "leftOut": left_out}
            if len(seeds) < self.spec.limits.minimum_seeds:
                entry["status"] = "incomplete"
                incomplete = True
                judged[name] = entry
                continue
            pair = self.record / "pairs" / name
            pair.mkdir(parents=True, exist_ok=True)
            a_path, b_path = self.pair_indexes(comparison, seeds, pair)
            out = self.record / "judgements" / f"{name}.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            report = out.with_suffix(".md")
            assert self.judge is not None
            markers = self.record / "markers" / name
            markers.mkdir(parents=True, exist_ok=True)
            thresholds = None
            if self.spec.markers:
                thresholds = self.record / "markers" / f"{name}.thresholds.yaml"
                thresholds.write_text(yaml.safe_dump(dict(self.spec.markers)))
            try:
                self.judge.pair(
                    a_path, b_path, out, report=report, markers=markers, thresholds=thresholds
                )
                entry["status"] = "judged"
            except Exception as exc:
                entry["status"] = "refused"
                entry["reason"] = str(exc)
                refused = True
                for partial in (out, report):
                    partial.unlink(missing_ok=True)
            # Each scenario the trial names, on the same pair (0.10.1). A refusal is recorded as
            # the flow judgement's is, and undoes nothing of it.
            for scenario in self.spec.scenarios:
                found: dict[str, Any] = {}
                s_out = self.record / "judgements" / f"{name}.{scenario}.json"
                s_report = s_out.with_suffix(".md")
                try:
                    self.judge.scenario(scenario, a_path, b_path, s_out, report=s_report)
                    found["status"] = "judged"
                except Exception as exc:
                    found["status"] = "refused"
                    found["reason"] = str(exc)
                    refused = True
                    for partial in (s_out, s_report):
                        partial.unlink(missing_ok=True)
                entry.setdefault("scenarios", {})[scenario] = found
            judged[name] = entry
        text = self.report(completion, judged)
        (self.record / "report.md").write_text(text)
        if refused:
            return "refused"
        return "incomplete" if incomplete else "judged"

    def pair_indexes(
        self, comparison: Comparison, seeds: list[int], pair: Path
    ) -> tuple[Path, Path]:
        """The pair's two indexes, as judged: only the seeds valid on both sides; the full
        indexes are kept beside the arms."""
        paths = []
        a_arm, b_arm = self.spec.arm(comparison.baseline), self.spec.arm(comparison.test)
        for side, arm in (("a", a_arm), ("b", b_arm)):
            index = self.arm_index(arm)
            keep = [
                r
                for r in index.runs
                if r.seed in seeds and r.bundle and r.status in JUDGED | {"reused"}
            ]
            run_set = index.run_set.model_copy(update={"seeds": tuple(seeds)})
            if side == "b":
                run_set = run_set.model_copy(
                    update={
                        "declared_difference": DeclaredDifference.model_validate(
                            {
                                "baseline": str(pair / "a.index.json"),
                                "kind": "attached",
                                "description": f"{comparison.test} against {comparison.baseline}",
                            }
                        )
                    }
                )
            dependent = bool(
                a_arm.attached and a_arm.attached.state.mode == "within-trial"
            ) or bool(b_arm.attached and b_arm.attached.state.mode == "within-trial")
            pair_index = RunSetIndex(
                contract="wardsim.run-set-index/2",
                run_set=run_set,
                build=index.build,
                runs=tuple(keep),
                dependent=dependent or None,
                told=index.told,
            )
            path = pair / f"{side}.index.json"
            path.write_text(pair_index.model_dump_json(by_alias=True, indent=2))
            paths.append(path)
        return paths[0], paths[1]

    def report(
        self, completion: dict[str, Any], judged: dict[str, Any], *, stopped: bool = False
    ) -> str:
        """Sections 1 and 7 are the runner's; 2–6 are each comparison's judge report (§4.13).
        A trial stopped before it was judged has sections 1 and 7 only (0.10.2)."""
        spec = self.spec
        lines = [f"# Trial {spec.name}", ""]
        if stopped:
            lines += [
                "**This trial was stopped before it was judged.** What follows is what was run "
                "and what it cost; no comparison is judged here. `wardsim-trial judge "
                f"{self.loaded.path.name}` judges what there is; `wardsim-trial resume` goes on.",
                "",
            ]
        for arm in spec.arms:
            # The arm's own words, whatever they say (WardLab request 2, 0.10.1): the runner
            # prints what the author wrote in options.instrument, and nothing when there is none.
            instrument = arm.attached.options.get("instrument") if arm.attached else None
            if isinstance(instrument, str) and instrument.strip():
                lines += [f"**{arm.name}: {instrument.strip().rstrip('.')}.**", ""]
            if told := self.told(arm):
                lines += [f"**{arm.name}: {told_words(told)}.**", ""]
        lines += ["## 1. What was run", ""]
        added = sorted({e.seed for e in self.ledger.entries if e.batch > 0})
        lines.append(
            f"Seeds asked for: {', '.join(map(str, spec.seeds))}"
            + (f" (added later: {', '.join(map(str, added))})" if added else "")
            + "."
        )
        for name, entry in judged.items():
            left = entry["leftOut"]
            lines.append(
                f"- **{name}**: judged on {len(entry['seeds'])} seeds"
                + (f"; left out on both sides: {', '.join(map(str, left))}" if left else "")
                + (f" — **{entry['status']}**" if entry["status"] != "judged" else "")
                + (f" ({entry.get('reason')})" if entry.get("reason") else "")
            )
            for seed in left:
                outcomes = [
                    f"{e.arm}: {e.outcome.outcome}"
                    + (f", reached {reach(e.outcome)}" if reach(e.outcome) else "")
                    for e in self.ledger.entries
                    if e.seed == seed and e.outcome is not None and e.outcome.outcome not in JUDGED
                ]
                comparison = next(c for c in spec.comparisons if c.name == name)
                test = spec.arm(comparison.test)
                if "baseline" in self.told(test) and self.paired_baseline(test, seed) is None:
                    outcomes.append(
                        f"{test.name}: not made, for it is told its paired baseline run and "
                        "this seed has none"
                    )
                if outcomes:
                    lines.append(f"  - seed {seed}: {'; '.join(outcomes)}")
        if any(e["status"] == "incomplete" for e in judged.values()):
            lines.append(
                f"- Below {spec.limits.minimum_seeds} seeds valid on both sides, no "
                "judgement is made: the trial is **incomplete**."
            )
        lines += [
            "",
            "Completion by arm:",
            "",
            "| Arm | Asked | Valid | Outcomes |",
            "|---|---|---|---|",
        ]
        for arm_name, c in completion.items():
            counts = ", ".join(f"{k} {n}" for k, n in sorted(c["outcomes"].items()))
            lines.append(f"| {arm_name} | {c['asked']} | {c['valid']} | {counts} |")
        degraded = [
            e
            for e in self.ledger.entries
            if e.outcome is not None and e.outcome.outcome == "ran-degraded"
        ]
        if degraded:
            lines += ["", "Degraded runs:", ""]
            lines += [
                f"- {e.arm} seed {e.seed} r{e.repeat}: {'; '.join(e.outcome.reasons)}"
                for e in degraded
                if e.outcome is not None
            ]
        lines += [
            "",
            "Every comparison below is of the seeds valid on both sides, and names "
            "them. What was attached is as the trial claimed it: WardSim can check none of "
            "the system's own claims.",
            "",
        ]
        for arm in spec.arms:
            if arm.attached is not None:
                d = arm.attached
                lines.append(
                    f"- {arm.name}: `{d.label}`, carried state `{d.state.mode}`"
                    + (
                        f" (fresh by {d.state.fresh or 'process'}, as declared)"
                        if d.state.mode == "none"
                        else " — runs depend on each other: differences, no interval"
                    )
                )
        lines.append("")
        for name, entry in judged.items():
            report = self.record / "judgements" / f"{name}.md"
            comparison = next(c for c in spec.comparisons if c.name == name)
            # Beside every heading of a comparison with an arm that was told (decision 495).
            mark = [
                line
                for side in (comparison.baseline, comparison.test)
                if (told := self.told(spec.arm(side)))
                for line in (f"**{side}: {told_words(told)}.**", "")
            ]
            if stopped:
                lines += [f"## Comparison {name}", "", *mark, "**Not yet judged.**", ""]
                continue
            if entry.get("status") == "judged" and report.exists():
                text = report.read_text()
                lines += [
                    f"## Comparison {name}",
                    "",
                    *mark,
                    text.split("\n", 1)[1] if "\n" in text else text,
                    "",
                ]
            # Each scenario's judgement of the pair, after the flow judgement's (0.10.1); what the
            # scenarios share, which each of their reports ends with, once and above them (0.12.0).
            shared = ""
            sections: list[str] = []
            for scenario, found in entry.get("scenarios", {}).items():
                sections += [f"## Comparison {name}: scenario {scenario}", "", *mark]
                s_report = self.record / "judgements" / f"{name}.{scenario}.md"
                if found["status"] == "judged" and s_report.exists():
                    text, _, costs = s_report.read_text().partition(SHARED_COSTS)
                    shared = shared or costs.strip()
                    sections += [text.split("\n", 1)[1] if "\n" in text else text, ""]
                else:
                    sections += [f"**Not judged**: {found.get('reason', found['status'])}", ""]
            if shared:
                lines += [f"## Comparison {name}: what the scenarios share", "", *mark, shared, ""]
            lines += sections
        by_lane = any(e.lane > 1 for e in self.ledger.entries)
        lines += [
            "## 7. What it cost",
            "",
            "| Arm | Seed | Repeat | Attempt | Outcome | Reached | Wall seconds | Requests |"
            + (" Lane |" if by_lane else ""),
            "|---|---|---|---|---|---|---|---|" + ("---|" if by_lane else ""),
        ]
        for e in self.ledger.entries:
            if e.outcome is None:
                continue
            o = e.outcome
            lines.append(
                f"| {e.arm} | {e.seed} | {e.repeat} | {e.attempt} | {o.outcome} | {reach(o)} | "
                f"{o.times.get('ended', '')} | {o.health.get('requests', '')} |"
                + (f" {e.lane} |" if by_lane else "")
            )
        lines += [
            "",
            f"Runner {__version__}; wall seconds over every session: "
            f"{round(self.ledger.ledger.wall_seconds)}.",
            "",
        ]
        return "\n".join(lines)

    # --------------------------------------------------------------------- add seeds

    def add_seeds(self, seeds: tuple[int, ...]) -> str:
        new = tuple(s for s in seeds if s not in self.spec.seeds)
        if not new:
            raise TrialError("no new seeds")
        batch = 1 + max((e.batch for e in self.ledger.entries), default=0)
        # The pin first: a trial that is no longer the same experiment is refused before
        # anything is written. The author's file is never rewritten (its header and comments
        # would be lost, code review finding 10): added seeds are kept in the record.
        self.check_pin()
        self._use_seeds((*self.spec.seeds, *new))
        (self.record / ADDED_SEEDS).write_text(json.dumps(list(new_seeds_of(self))))
        return self.run(seeds=new, batch=batch)

    def _use_seeds(self, seeds: tuple[int, ...]) -> None:
        spec = self.spec.model_copy(update={"seeds": seeds})
        self.spec = spec
        self.loaded.spec = spec


#: The trial record's own id, and the attempt ids of the runs the runner made for itself.
RECORD_ID = "record-id"
OWN_ATTEMPTS = "own-attempts.json"
#: The compose projects of this record's stacks that are up, or were when the runner died.
STACKS_UP = "stacks-up.json"
#: Seeds added to a trial by ``add-seeds``, kept beside its ledger.
ADDED_SEEDS = "added-seeds.json"
#: For each baseline seed, whether this trial made it or reused it (0.10.2).
BASELINE_SOURCES = "baseline-sources.json"


def new_seeds_of(trial: Trial) -> tuple[int, ...]:
    """The seeds a trial has beyond those its specification names."""
    named = set(yaml.safe_load(trial.loaded.path.read_text()).get("seeds") or [])
    return tuple(s for s in trial.spec.seeds if s not in named)


def file_digest(path: Path) -> str:
    import hashlib

    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return "missing"


def followed_instants(bundle: Path, patterns: tuple[str, ...]) -> int:
    """Distinct simulated instants at which a baseline run published something these patterns
    follow: the floor of how many tails a test run of it will wait."""
    from wardsim_contracts.bundle import read_entries

    instants = set()
    path = bundle / "log.ndjson"
    if not path.exists():
        path = bundle / "log.ndjson.gz"
    if not path.exists():
        return 0
    for entry in read_entries(path):
        if entry.get("visibility") != "observable":
            continue
        subject = subject_of(entry)
        if subject and any(matches(p, subject) for p in patterns):
            instants.add(entry.get("simTime"))
    return len(instants)


def subject_of(entry: dict[str, Any]) -> str | None:
    """An observable entry's stream subject, without its unit (the unit needs the record)."""
    payload = entry.get("payload") or {}
    if entry.get("kind") == "record":
        resource = payload.get("resource") or {}
        kind = resource.get("resourceType") or payload.get("resourceType")
        change = (
            "deleted"
            if payload.get("deleted")
            else "created"
            if int(payload.get("version", 1)) == 1
            else "updated"
        )
        return f"wardsim.event.record.{kind}.{change}.*"
    if entry.get("kind") == "timer":
        return f"wardsim.event.timer.{payload.get('topic')}"
    return None


def matches(pattern: str, subject: str) -> bool:
    want, have = pattern.split("."), subject.split(".")
    for i, token in enumerate(want):
        if token == ">":
            return len(have) > i
        if i >= len(have):
            return False
        if token != "*" and have[i] != "*" and token != have[i]:
            return False
    return len(want) == len(have)
