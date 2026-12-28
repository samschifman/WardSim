# SPDX-License-Identifier: Apache-2.0
"""Seeds side by side (0.11.0; WardLab request 7; decisions 465 to 468): one stack a lane, one
ledger, one stop. Fake stacks, one for each lane, and the fake simulator and judge."""

from __future__ import annotations

import io
import json
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.trial import LedgerEntry

from wardsim_trial.lifecycle import Where
from wardsim_trial.spec import SpecError, load
from wardsim_trial.trial import StackUse, Trial, TrialError, lane_project

FAKES = Path(__file__).resolve().parent / "fakes"
sys.path.insert(0, str(FAKES))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fake_stack import FakeStack  # noqa: E402
from test_trial import FakeJudge, FakeSimulator, spec_file, system  # noqa: E402


class Together(FakeStack):
    """A lane's stack whose first test run starts only when every other lane's has too: the
    runs are in hand at once, whatever the machine's speed."""

    meet: threading.Barrier | None = None

    def start(self) -> None:
        if self.meet is not None and self.made[-1]["attachments"]:
            meet, self.meet = self.meet, None
            meet.wait(timeout=60)
        super().start()


class Lanes:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.stacks: dict[int, Together] = {}
        self.simulator = FakeSimulator(folder / "headless")
        self.judge = FakeJudge()
        self.closed: list[int] = []

    def stack(self, lane: int) -> Together:
        if lane not in self.stacks:
            self.stacks[lane] = Together(self.folder / f"stack-runs-{lane}")
        return self.stacks[lane]

    def meet(self, lanes: int) -> None:
        barrier = threading.Barrier(lanes)
        for lane in range(1, lanes + 1):
            self.stack(lane).meet = barrier

    def trial(self, spec: Path) -> Trial:
        def opener(_trial: Trial, lane: int) -> StackUse:
            stack = self.stack(lane)
            return StackUse(
                stack,
                Where(stack.api, stack.runs),
                owned=True,
                close=lambda: self.closed.append(lane),
                lane=lane,
            )

        return Trial(
            load(spec),
            open_stack=opener,
            simulator=self.simulator,
            judge=self.judge,
            log=lambda _m: None,
            watch_seconds=0.01,
        )


@pytest.fixture
def lanes(tmp_path: Path) -> Iterator[Lanes]:
    made = Lanes(tmp_path)
    yield made
    for stack in made.stacks.values():
        stack.close()


def two(folder: Path, count: int = 2, **change: Any) -> Path:
    return spec_file(folder, stack={"managed": {"lanes": count}}, **change)


def digests(trial: Trial, arm: str) -> list[tuple[int, str | None]]:
    index = trial.arm_index(trial.spec.arm(arm))
    return [(r.seed, r.simulation_digest) for r in index.runs]


def test_two_lanes_run_at_once_and_give_what_one_gives(lanes: Lanes, tmp_path: Path) -> None:
    lanes.meet(2)
    side = lanes.trial(two(tmp_path / "two", seeds=[1, 2, 3, 4]))
    assert side.run() == "judged"
    assert {e.lane for e in side.ledger.entries} == {1, 2}
    assert sorted(e.ordinal for e in side.ledger.entries) == [0, 1, 2, 3]
    assert sorted(e.seed for e in side.ledger.entries) == [1, 2, 3, 4]  # nothing twice
    assert sorted(lanes.closed) == [1, 2]
    # The gate is made on the first lane's stack only.
    assert [sum(1 for m in lanes.stacks[n].made if not m["attachments"]) for n in (1, 2)] == [1, 0]
    # The headless baselines take the count, and their run set does not say so.
    assert lanes.simulator.parallel == 2
    assert side.arm_index(side.spec.arm("baseline")).run_set.parallel == 1
    assert "| Lane |" in (side.record / "report.md").read_text()

    one = lanes.trial(two(tmp_path / "one", 1, seeds=[1, 2, 3, 4]))
    assert one.run() == "judged"
    assert "| Lane |" not in (one.record / "report.md").read_text()
    ((a2, b2), (a1, b1)) = lanes.judge.pairs
    for x, y in ((a2, a1), (b2, b1)):
        assert x["runSet"]["seeds"] == y["runSet"]["seeds"]
        assert [r["seed"] for r in x["runs"]] == [r["seed"] for r in y["runs"]]
    assert [s for s, _ in digests(side, "system")] == [s for s, _ in digests(one, "system")]


def test_a_record_resumes_with_another_count_of_lanes(lanes: Lanes, tmp_path: Path) -> None:
    spec = two(tmp_path / "spec", 1, seeds=[1, 2, 3])
    first = lanes.trial(spec)
    first.write_specification()
    first.baselines()
    first.check_pin()
    resumed = lanes.trial(two(tmp_path / "spec", 2, seeds=[1, 2, 3]))
    assert resumed.run() == "judged"  # the pin is the same
    # Never more stacks than runs left to make.
    added = lanes.trial(two(tmp_path / "spec", 4, seeds=[1, 2, 3]))
    lanes.closed.clear()
    assert added.add_seeds((4,)) == "judged"
    assert lanes.closed == [1]


def test_after_a_crash_both_lanes_are_reconciled(lanes: Lanes, tmp_path: Path) -> None:
    spec = two(tmp_path / "spec", seeds=[1, 2, 3])
    trial = lanes.trial(spec)
    trial.write_specification()
    trial.baselines()
    for lane in (1, 2):
        dead = f"t/system/{lane}/0/dead"
        trial.ledger.add(
            LedgerEntry(attemptId=dead, arm="system", seed=lane, steps=("intended",), lane=lane)
        )
        lanes.stack(lane).create_run({"name": "x"}, lane, attempt=dead)
    resumed = lanes.trial(spec)
    assert resumed.run() == "judged"
    for seed in (1, 2):
        first, second = [e for e in resumed.ledger.entries if e.seed == seed]
        assert first.outcome is not None and first.outcome.outcome == "interrupted"
        assert second.outcome is not None and second.outcome.judged and second.attempt == 1


def test_a_run_of_someone_elses_on_any_lane_stops_the_trial_with_nothing_cleared(
    lanes: Lanes, tmp_path: Path
) -> None:
    lanes.stack(2).foreign = "run-of-someone-else"
    trial = lanes.trial(two(tmp_path / "spec", seeds=[1, 2, 3]))
    with pytest.raises(TrialError, match="not this trial's"):
        trial.run()
    assert lanes.stack(1).made == [] and lanes.stack(2).made == []
    assert sorted(lanes.closed) == [1, 2]


def test_one_stop_ends_the_run_in_hand_on_every_lane(lanes: Lanes, tmp_path: Path) -> None:
    trial = lanes.trial(two(tmp_path / "spec", seeds=[1, 2, 3, 4]))
    both = threading.Barrier(2, action=lambda: (trial.record / "STOP").write_text(""))
    for lane in (1, 2):
        stack = lanes.stack(lane)
        stack.meet = both
        stack.run_calls = 10**9  # only a stop ends it
    assert trial.run() == "stopped"
    assert [e.outcome.outcome for e in trial.ledger.entries if e.outcome] == ["interrupted"] * 2
    assert all(e.closed for e in trial.ledger.entries)


def test_when_a_lane_fails_the_other_finishes_its_run_and_makes_no_more(
    lanes: Lanes, tmp_path: Path
) -> None:
    lanes.meet(2)
    lanes.stack(2).drained = False
    trial = lanes.trial(two(tmp_path / "spec", seeds=[1, 2, 3, 4]))
    failed = threading.Event()
    trial.log = lambda line: failed.set() if "lane 2 failed" in line else None
    # The first lane's run ends only once the second lane has failed.
    ended = lanes.stack(1).drain

    def drain(timeout: float = 60.0) -> bool:
        if len(lanes.stack(1).made) > 1:  # past the gate's run
            assert failed.wait(timeout=60)
        return ended(timeout)

    lanes.stack(1).drain = drain  # type: ignore[method-assign]
    with pytest.raises(TrialError, match="the next run is not made"):
        trial.run()
    assert [(e.lane, e.closed) for e in sorted(trial.ledger.entries, key=lambda e: e.lane)] == [
        (1, True),
        (2, True),
    ]
    assert all(e.outcome is not None and e.outcome.judged for e in trial.ledger.entries)


SERVICE = {
    "prepare": {"http": {"url": "http://127.0.0.1:9/prepare"}},
    "ready": {"kind": "url", "url": "http://127.0.0.1:9/ready"},
    "alive": {"kind": "url", "url": "http://127.0.0.1:9/alive"},
    "stop": {"hook": {"http": {"url": "http://127.0.0.1:9/stop"}}},
    "state": {
        "mode": "none",
        "fresh": "reset",
        "reset": {"http": {"url": "http://127.0.0.1:9/reset"}},
    },
}
UP = {"command": {"argv": ["true"]}}
KEYS = {"issuer": "https://x.invalid", "keys": "keys/jwks.json"}


@pytest.mark.parametrize(
    ("change", "fields"),
    [
        ({"state": {"mode": "within-trial"}}, ["state.mode"]),
        ({"ready": {"kind": "file", "file": "ready.flag"}}, ["ready.file"]),
        ({"alive": {"kind": "url", "url": "http://127.0.0.1:9/a"}}, ["alive.url"]),
        ({"identity": KEYS}, ["identity.keys"]),
        ({"parallel": 1}, ["parallel"]),
        (
            SERVICE,
            ["prepare", "ready.url", "alive.url", "stop.hook.http.url", "state.reset.http.url"],
        ),
    ],
)
def test_what_two_runs_at_once_would_share_is_refused_by_its_field(
    tmp_path: Path, change: dict[str, Any], fields: list[str]
) -> None:
    arms = [{"name": "baseline"}, {"name": "system", "attached": system(**change)}]
    load(two(tmp_path / "one", 1, arms=arms))  # with one lane, all of it is allowed
    with pytest.raises(SpecError) as refused:
        load(two(tmp_path / "two", 2, arms=arms))
    named = [r.split(":")[0] for r in refused.value.reasons]
    assert named == [f"arms.system.attached.{f}" for f in fields]


def test_keys_made_once_a_trial_and_a_stated_count_large_enough_are_accepted(
    tmp_path: Path,
) -> None:
    attached = system(identity=KEYS, up=UP, parallel=2)
    load(two(tmp_path, 2, arms=[{"name": "baseline"}, {"name": "system", "attached": attached}]))


def test_one_address_for_every_lane_and_a_given_stack_are_refused(tmp_path: Path) -> None:
    managed = {"lanes": 2, "apiFromSystem": "http://host.example:18000"}
    with pytest.raises(SpecError, match="stack.managed.apiFromSystem"):
        load(spec_file(tmp_path / "a", stack={"managed": managed}))
    given = {"api": "http://127.0.0.1:9", "operatorTokenEnv": "T", "dedicated": True, "lanes": 2}
    with pytest.raises(SpecError, match="stack.given.lanes"):
        load(spec_file(tmp_path / "b", stack={"given": given}))


def test_stacks_left_by_a_runner_that_died_are_taken_down_by_a_session_with_fewer_lanes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from wardsim_trial.stack import ManagedStack

    cleared: list[str] = []

    def clear(stack: ManagedStack) -> bool:
        cleared.append(stack.project)
        return True

    monkeypatch.setattr(ManagedStack, "clear", clear)
    trial = Trial(load(two(tmp_path, 1)), log=lambda _m: None)
    for lane in (1, 2, 3):
        trial.stack_up(lane_project("wardsim-trial", lane), True)
    trial.clear_left_over(1)
    assert cleared == ["wardsim-trial-lane-2", "wardsim-trial-lane-3"]
    assert json.loads((trial.record / "stacks-up.json").read_text()) == ["wardsim-trial"]


def test_a_line_of_the_trials_log_is_out_as_it_is_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """WardLab item 25: sent to a file, the progress lines came only when the trial ended."""
    file = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(io.BufferedWriter(file)))  # type: ignore[arg-type]
    Trial(load(spec_file(tmp_path))).log("day 1 of 7 reached")
    assert file.getvalue() == b"day 1 of 7 reached\n"


def test_an_entry_written_before_there_were_lanes_is_the_first_lanes() -> None:
    old = {"attemptId": "a", "arm": "system", "seed": 1}
    assert LedgerEntry.model_validate(yaml.safe_load(json.dumps(old))).lane == 1
