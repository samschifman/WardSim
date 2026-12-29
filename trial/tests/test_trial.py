# SPDX-License-Identifier: Apache-2.0
"""H81: a trial, unattended, with a fake stack, a fake simulator and a fake judge: stop and
resume, seeds added later, seeds left out on both sides, repeats, carried state, crash recovery,
a stack that is not the trial's, the pin, the gate of T15, and a folder outside the checkout."""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_contracts.run_set import RunOutcome, RunSet, RunSetIndex
from wardsim_contracts.trial import LedgerEntry

from wardsim_trial.lifecycle import Where
from wardsim_trial.outside import Judge, Simulator
from wardsim_trial.spec import load
from wardsim_trial.trial import StackUse, Trial, TrialError

FAKES = Path(__file__).resolve().parent / "fakes"
sys.path.insert(0, str(FAKES))

from fake_stack import FakeStack, write_bundle  # noqa: E402

CONTENT = (
    Path(__file__).resolve().parents[2]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)


class FakeSimulator(Simulator):
    """Headless runs, reused by identity as the real one does."""

    def __init__(self, runs: Path) -> None:
        super().__init__([], CONTENT, runs, runs)
        self.made: list[tuple[str, int]] = []

    def build(self) -> str:
        return "0.8.0+fake"

    def run_set(
        self,
        spec: RunSet,
        where: Path,
        *,
        limit: float | None = None,
        env: dict[str, str] | None = None,
        parallel: int | None = None,
    ) -> RunSetIndex:
        self.parallel = parallel
        runs = []
        for seed in spec.seeds:
            body = spec.model_dump(mode="json", by_alias=True)
            run_id = f"headless-{spec.name}-{seed}"
            bundle = self.runs_dir / run_id
            if not (bundle / "identity.json").exists():
                self.made.append((spec.name, seed))
                write_bundle(self.runs_dir, run_id, body, seed, "0.8.0+fake")
            runs.append(RunOutcome(seed=seed, status="ran", bundle=str(bundle)))
        return RunSetIndex(run_set=spec, build="0.8.0+fake", runs=tuple(runs))


class FakeJudge(Judge):
    def __init__(self) -> None:
        super().__init__([], Path("."))
        self.pairs: list[tuple[dict[str, Any], dict[str, Any]]] = []
        self.scenarios: list[str] = []

    def pair(
        self,
        baseline: Path,
        test: Path,
        out: Path,
        *,
        report: Path | None = None,
        markers: Path | None = None,
        thresholds: Path | None = None,
    ) -> Any:
        a, b = json.loads(baseline.read_text()), json.loads(test.read_text())
        self.pairs.append((a, b))
        out.write_text("{}")
        if report is not None:
            report.write_text("# Against a baseline\n\n## Did the hospital do the same work?\n")
        return None

    def scenario(
        self, name: str, baseline: Path, test: Path, out: Path, *, report: Path | None = None
    ) -> Any:
        if name == "refused-here":
            raise RuntimeError("the judge has no such scenario")
        self.scenarios.append(name)
        out.write_text("{}")
        if report is not None:
            report.write_text(
                f"# Scenario `{name}`\n\n| Measure | Unit | Worse |\n"
                "\n## Shared costs\n\nnurse-time-asked, for the pair\n"
            )
        return None


def spec_file(folder: Path, **change: Any) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    spec: dict[str, Any] = {
        "contract": "wardsim.trial/1",
        "name": "t",
        "simulator": {"argv": ["true"], "content": str(CONTENT)},
        "run": {"manifest": "fixture", "length": "2h"},
        "seeds": [1, 2, 3, 4, 5],
        "arms": [
            {"name": "baseline"},
            {"name": "system", "attached": system()},
        ],
        "comparisons": [{"baseline": "baseline", "test": "system"}],
    }
    spec.update(change)
    path = folder / "trial.yaml"
    path.write_text(yaml.safe_dump(spec))
    return path


def system(mode: str = "good", **extra: Any) -> dict[str, Any]:
    return {
        "label": "sys",
        "prepare": {
            "command": {"argv": [sys.executable, str(FAKES / "fake_system.py")], "stays": True}
        },
        "ready": {"kind": "line", "match": "^READY$", "timeoutSeconds": 5},
        "alive": {"kind": "process"},
        "stop": {"graceSeconds": 2},
        "options": {"mode": mode},
        **extra,
    }


class Harness:
    def __init__(self, folder: Path, stack: FakeStack) -> None:
        self.folder = folder
        self.stack = stack
        self.simulator = FakeSimulator(folder / "headless")
        self.judge = FakeJudge()

    def trial(self, spec: Path, *, stop_after: int | None = None, **more: Any) -> Trial:
        def opener(trial: Trial, lane: int) -> StackUse:
            return StackUse(
                self.stack, Where(self.stack.api, self.stack.runs), owned=True, close=lambda: None
            )

        made = Trial(
            load(spec),
            open_stack=opener,
            simulator=self.simulator,
            judge=self.judge,
            log=lambda _m: None,
            watch_seconds=0.01,
            **more,
        )
        if stop_after is not None:
            original = made.ledger.step

            def step(attempt_id: str, step: str) -> None:
                original(attempt_id, step)
                closed = [e for e in made.ledger.entries if e.closed]
                if step == "closed" and len(closed) >= stop_after:
                    (made.record / "STOP").write_text("")

            made.ledger.step = step  # type: ignore[method-assign]
        return made


@pytest.fixture
def harness(tmp_path: Path):  # type: ignore[no-untyped-def]
    stack = FakeStack(tmp_path / "stack-runs")
    yield Harness(tmp_path, stack)
    stack.close()


def outcomes(trial: Trial) -> list[tuple[str, int, int, str]]:
    return [
        (e.arm, e.seed, e.repeat, e.outcome.outcome)
        for e in trial.ledger.entries
        if e.outcome is not None
    ]


def test_five_seeds_stopped_after_two_resumed_then_two_added(
    harness: Harness, tmp_path: Path
) -> None:
    spec = spec_file(tmp_path / "spec")
    first = harness.trial(spec, stop_after=2)
    assert first.run() == "stopped"
    assert [o[1] for o in outcomes(first)] == [1, 2]
    (first.record / "STOP").unlink()
    resumed = harness.trial(spec)
    assert resumed.run() == "judged"
    seeds = [o[1] for o in outcomes(resumed)]
    assert seeds == [1, 2, 3, 4, 5] and len(set(seeds)) == 5  # nothing twice
    assert (resumed.record / "report.md").is_file() and len(harness.judge.pairs) == 1
    added = harness.trial(spec)
    assert added.add_seeds((6, 7)) == "judged"
    assert [o[1] for o in outcomes(added)] == [1, 2, 3, 4, 5, 6, 7]
    assert ("t-baseline", 6) in harness.simulator.made and (
        "t-baseline",
        7,
    ) in harness.simulator.made
    assert sorted({e.seed for e in added.ledger.entries if e.batch > 0}) == [6, 7]  # added later


def test_a_seed_lost_is_left_out_on_both_sides_and_two_valid_are_incomplete(
    harness: Harness, tmp_path: Path
) -> None:
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    trial = harness.trial(spec)
    calls = {"n": 0}
    original = trial.ledger.add

    def add(entry: LedgerEntry) -> None:
        calls["n"] += 1
        original(entry)

    trial.ledger.add = add  # type: ignore[method-assign]
    data = yaml.safe_load(spec.read_text())
    data["arms"][1]["attached"]["options"] = {"mode": "good"}
    spec.write_text(yaml.safe_dump(data))
    # The second seed's system exits mid-run.
    real_run = trial.drive_all

    def drive_all(stack: list[StackUse], **kw: Any) -> None:
        arm = trial.spec.arm("system")
        assert arm.attached is not None
        good = arm.attached
        lost = good.model_copy(update={"options": {"mode": "exit-mid"}})
        for seed in trial.spec.seeds:
            arm_now = arm.model_copy(update={"attached": lost if seed == 2 else good})
            trial.spec = trial.spec.model_copy(update={"arms": (trial.spec.arms[0], arm_now)})
            real_run(stack, seeds=(seed,), batch=0, began=kw["began"])
        trial.spec = trial.spec.model_copy(update={"arms": (trial.spec.arms[0], arm)})

    trial.drive_all = drive_all  # type: ignore[method-assign]
    assert trial.run() == "incomplete"
    # Seed 2 was lost by the system, so it is left out of both sides: two valid seeds remain.
    assert ("system", 2, 0, "lost") in outcomes(trial)
    assert harness.judge.pairs == []


def test_a_against_b_and_one_system_with_two_option_blocks_are_judged(
    harness: Harness, tmp_path: Path
) -> None:
    spec = spec_file(
        tmp_path / "spec",
        seeds=[1, 2, 3],
        arms=[
            {"name": "a", "attached": system(options={"mode": "good", "x": 1})},
            {"name": "b", "attached": system(options={"mode": "good", "x": 2})},
        ],
        comparisons=[{"baseline": "a", "test": "b"}],
    )
    assert harness.trial(spec).run() == "judged"
    ((a, b),) = harness.judge.pairs
    assert a["runSet"]["attachOptions"] != b["runSet"]["attachOptions"]
    assert b["runSet"]["declaredDifference"]["kind"] == "attached"


@pytest.mark.parametrize(
    ("clock", "sent"),
    [
        (None, {}),
        (
            {"tailSeconds": 0.5, "maxHoldSeconds": 3600},
            {"tailSeconds": 0.5, "maxHoldSeconds": 3600.0},
        ),
    ],
)
def test_every_test_run_is_sent_the_trials_clock_even_an_empty_one(
    harness: Harness, tmp_path: Path, clock: dict[str, float] | None, sent: dict[str, float]
) -> None:
    """Decision 407: with no ``clock:`` the stack is still sent one, empty, so a test run has
    the simulator's own clock and never the run manifest's; baselines are sent none."""
    change: dict[str, Any] = {"seeds": [1, 2, 3]}
    if clock is not None:
        change["clock"] = clock
    assert harness.trial(spec_file(tmp_path / "spec", **change)).run() == "judged"
    attached = [m for m in harness.stack.made if m["attachments"]]
    assert attached and all(m["clock"] == sent for m in attached)
    assert all(m["clock"] is None for m in harness.stack.made if not m["attachments"])


def test_three_repeats_with_one_timed_out_leave_the_seed_out_of_that_arm(
    harness: Harness, tmp_path: Path
) -> None:
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    data = yaml.safe_load(spec.read_text())
    data["arms"][1]["repeats"] = 3
    spec.write_text(yaml.safe_dump(data))
    trial = harness.trial(spec)
    original = trial.drive_all

    def drive_all(stack: list[StackUse], **kw: Any) -> None:
        original(stack, **kw)
        # One repeat of seed 3 went past its wall-clock limit.
        for e in trial.ledger.entries:
            if e.seed == 3 and e.repeat == 1 and e.outcome is not None:
                trial.ledger.update(
                    e.attempt_id, outcome=e.outcome.model_copy(update={"outcome": "wall-limit"})
                )

    trial.drive_all = drive_all  # type: ignore[method-assign]
    trial.spec = trial.spec.model_copy(
        update={"limits": trial.spec.limits.model_copy(update={"minimum_seeds": 2})}
    )
    assert trial.run() == "judged"
    completion = trial.completion()["system"]
    assert completion["asked"] == 9 and completion["valid"] == 8
    assert completion["validSeeds"] == [1, 2]
    ((a, b),) = harness.judge.pairs
    assert a["runSet"]["seeds"] == [1, 2]
    assert sorted((r["seed"], r["repeat"]) for r in b["runs"]) == [
        (1, 0),
        (1, 1),
        (1, 2),
        (2, 0),
        (2, 1),
        (2, 2),
    ]


def test_carried_state_passes_on_in_order_and_is_marked_dependent(
    harness: Harness, tmp_path: Path
) -> None:
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    data = yaml.safe_load(spec.read_text())
    data["arms"][1]["attached"]["state"] = {"mode": "within-trial"}
    spec.write_text(yaml.safe_dump(data))
    trial = harness.trial(spec)
    assert trial.run() == "judged"
    cards = [h["attempt"] for h in harness.stack.made]
    assert len(cards) == 4  # the gate, then three runs
    outs = sorted((trial.record / "state" / "system").glob("out-*"))
    assert len(outs) == 3
    ((_, b),) = harness.judge.pairs
    assert b["dependent"] is True
    with pytest.raises(Exception, match="repeats are refused with carried state"):
        data["arms"][1]["repeats"] = 2
        spec.write_text(yaml.safe_dump(data))
        load(spec)


def test_after_a_crash_resume_reconciles_from_the_ledger(harness: Harness, tmp_path: Path) -> None:
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    trial = harness.trial(spec)
    trial.write_specification()
    trial.baselines()
    # Killed after the stack accepted the create and before the ledger saved the run id.
    crashed = LedgerEntry(attemptId="t/system/1/0/dead", arm="system", seed=1, steps=("intended",))
    trial.ledger.add(crashed)
    harness.stack.create_run(
        {"name": "x", "manifest": "fixture", "seeds": [1]}, 1, attempt="t/system/1/0/dead"
    )
    # Killed after a run ended and its outcome was saved, before the ledger was closed.
    resumed = harness.trial(spec)
    assert resumed.run() == "judged"
    first = [e for e in resumed.ledger.entries if e.seed == 1]
    assert first[0].outcome is not None and first[0].outcome.outcome == "interrupted"
    assert first[1].outcome is not None and first[1].outcome.judged
    assert first[1].attempt == 1  # an interruption is not charged to the system
    assert harness.stack.made_for["t/system/1/0/dead"] == "run-fake-1"  # no second run made


@pytest.mark.parametrize(
    "attempt",
    [None, "t/sameness/0badc0de"],  # someone else's, or a namesake trial's (review 2, finding 7)
)
def test_a_stack_holding_someone_elses_run_is_left_untouched(
    harness: Harness, tmp_path: Path, attempt: str | None
) -> None:
    """Only the exact ids this record wrote down are its own."""
    harness.stack.foreign = "run-of-someone-else"
    harness.stack.foreign_attempt = attempt
    with pytest.raises(TrialError, match="not this trial's"):
        harness.trial(spec_file(tmp_path / "spec", seeds=[1, 2, 3])).run()
    assert harness.stack.made == []


@pytest.mark.parametrize(
    ("what", "change"),
    [
        (
            "a content package",
            lambda c, d: (c / "runs" / "fixture.yaml").write_text(
                (c / "runs" / "fixture.yaml").read_text() + "\n# changed\n"
            ),
        ),
        ("a clock setting", lambda c, d: d.update(clock={"tailSeconds": 0.3})),
        ("an option block", lambda c, d: d["arms"][1]["attached"]["options"].update(x=2)),
        (
            "an image",
            lambda c, d: (
                d["arms"][1]["attached"]
                .setdefault("provenance", {})
                .update(images=["sha256:" + "1" * 64])
            ),
        ),
        ("a source file", lambda c, d: None),
    ],
)
def test_a_changed_pin_refuses_resume_and_add_seeds(
    harness: Harness, tmp_path: Path, what: str, change: Any
) -> None:
    content = tmp_path / "content"
    shutil.copytree(CONTENT, content)
    source = tmp_path / "spec" / "system.py"
    source.parent.mkdir(parents=True)
    source.write_text("# the system\n")
    spec = spec_file(
        tmp_path / "spec", seeds=[1, 2, 3], simulator={"argv": ["true"], "content": str(content)}
    )
    data = yaml.safe_load(spec.read_text())
    data["arms"][1]["attached"]["provenance"] = {"sources": ["system.py"]}
    spec.write_text(yaml.safe_dump(data))
    assert harness.trial(spec, stop_after=2).run() == "stopped"
    data = yaml.safe_load(spec.read_text())
    change(content, data)
    if what == "a source file":
        source.write_text("# changed\n")
    spec.write_text(yaml.safe_dump(data))
    trial = harness.trial(spec)
    if what == "a content package":
        # The headless runs are keyed by the manifest here: a new one is made, a new pin.
        pass
    (trial.record / "STOP").unlink()
    with pytest.raises(TrialError, match="pin has changed"):
        trial.run()
    with pytest.raises(TrialError, match="pin has changed"):
        harness.trial(spec).add_seeds((9,))


def test_the_gate_sends_baselines_to_the_stack_when_it_differs(
    harness: Harness, tmp_path: Path
) -> None:
    harness.stack.differ = True
    trial = harness.trial(spec_file(tmp_path / "spec", seeds=[1, 2, 3]))
    assert trial.run() == "judged"
    assert json.loads((trial.record / "sameness.json").read_text())["same"] is False
    ((a, _),) = harness.judge.pairs
    assert all("headless" not in str(r["bundle"]) for r in a["runs"])


def test_the_whole_of_it_runs_from_a_folder_outside_the_repository(
    harness: Harness, tmp_path: Path
) -> None:
    outside = tmp_path / "elsewhere" / "my-trial"
    shutil.copytree(CONTENT, outside / "content")
    spec = spec_file(outside, seeds=[1, 2, 3], simulator={"argv": ["true"], "content": "content"})
    trial = harness.trial(spec)
    assert trial.run() == "judged"
    assert (outside / "trials" / "t" / "report.md").is_file()
    assert os.path.commonpath([trial.record, outside]) == str(outside)


# ------------------------------------------------------------- the part 4 code review


def test_carried_state_skips_an_attempt_that_failed(harness: Harness, tmp_path: Path) -> None:
    """Finding 2: the third run is handed the first run's state, not the failed second's."""
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    data = yaml.safe_load(spec.read_text())
    data["arms"][1]["attached"]["state"] = {"mode": "within-trial"}
    spec.write_text(yaml.safe_dump(data))
    trial = harness.trial(spec)
    handed: dict[int, Path | None] = {}
    original = trial._state_folders

    def spy(arm: Any, ordinal: int) -> tuple[Path | None, Path | None]:
        found = original(arm, ordinal)
        handed[ordinal] = found[0]
        return found

    trial._state_folders = spy  # type: ignore[method-assign]
    real_run = trial.drive_all

    def drive_all(stack: Any, **kw: Any) -> None:
        arm = trial.spec.arm("system")
        assert arm.attached is not None
        good = arm.attached
        bad = good.model_copy(update={"options": {"mode": "never-ready"}})
        for seed in trial.spec.seeds:
            now = arm.model_copy(update={"attached": bad if seed == 2 else good})
            trial.spec = trial.spec.model_copy(update={"arms": (trial.spec.arms[0], now)})
            real_run(stack, seeds=(seed,), batch=0, began=kw["began"])
        trial.spec = trial.spec.model_copy(update={"arms": (trial.spec.arms[0], arm)})

    trial.drive_all = drive_all  # type: ignore[method-assign]
    trial.run()
    by_seed = {e.seed: e for e in trial.ledger.entries}
    assert by_seed[2].outcome is not None and by_seed[2].outcome.outcome == "not-ready"
    first, third = by_seed[1].ordinal, by_seed[3].ordinal
    assert handed[third] == trial.record / "state" / "system" / f"out-{first}"


def test_one_arms_keep_is_its_own(harness: Harness, tmp_path: Path) -> None:
    """Finding 3: an arm that asks to keep nothing has nothing kept."""
    spec = spec_file(
        tmp_path / "spec",
        seeds=[1],
        arms=[
            {"name": "baseline"},
            {"name": "a", "attached": system("leak", keep=["output", "return-card", "claims"])},
            {"name": "b", "attached": system("leak")},
        ],
        comparisons=[{"baseline": "baseline", "test": "a"}, {"baseline": "baseline", "test": "b"}],
    )
    trial = harness.trial(spec)
    trial.run()
    assert (trial.record / "kept" / "a").is_dir()
    assert not (trial.record / "kept" / "b").exists()
    (card,) = (trial.record / "runs" / "b").glob("*/return-card.json")
    assert "claims" not in json.loads(card.read_text())


def test_a_stack_that_never_answers_is_taken_down(
    harness: Harness, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Finding 6: containers, volumes and the passwords file are not left behind."""
    from wardsim_trial import stack as stack_module
    from wardsim_trial.trial import open_stack

    downs: list[bool] = []

    def up(self: Any) -> Any:
        raise stack_module.StackError("the API did not answer /readyz within 600 s")

    monkeypatch.setattr(stack_module.ManagedStack, "up", up)
    monkeypatch.setattr(stack_module.ManagedStack, "down", lambda self: downs.append(True))
    trial = harness.trial(spec_file(tmp_path / "spec", seeds=[1]))
    with pytest.raises(stack_module.StackError):
        open_stack(trial)
    assert downs == [True]


def test_add_seeds_leaves_the_authors_file_as_it_was(harness: Harness, tmp_path: Path) -> None:
    """Finding 10: the header and comments stay; the added seeds are kept in the record and are
    part of the trial when it is opened again."""
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    text = "# SPDX-License-Identifier: Apache-2.0\n# the author's comment\n" + spec.read_text()
    spec.write_text(text)
    assert harness.trial(spec).run() == "judged"
    assert harness.trial(spec).add_seeds((4,)) == "judged"
    assert spec.read_text() == text
    again = harness.trial(spec)
    assert again.spec.seeds == (1, 2, 3, 4)


def test_a_crash_in_the_gate_does_not_block_resume(harness: Harness, tmp_path: Path) -> None:
    """Smaller things: a run the runner made for itself is known as this trial's after a crash."""
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    trial = harness.trial(spec)
    trial.write_specification()
    trial.baselines()
    harness.stack.create_run(
        {"name": "x", "manifest": "fixture", "seeds": [1]}, 1, attempt=trial.own_attempt("sameness")
    )
    harness.stack.start()
    assert harness.trial(spec).run() == "judged"


# ------------------------------------------------------------- the second review


def test_a_stack_that_will_not_drain_gets_no_next_run(harness: Harness, tmp_path: Path) -> None:
    """Finding 5: the run that ended keeps its outcome; the next is not made."""
    harness.stack.drained = False
    trial = harness.trial(spec_file(tmp_path / "spec", seeds=[1, 2, 3]))
    with pytest.raises(TrialError, match="did not drain"):
        trial.run()
    test_runs = [m for m in harness.stack.made if "/system/" in m["attempt"]]
    assert len(test_runs) == 1
    (entry,) = [e for e in trial.ledger.entries if e.arm == "system"]
    assert entry.outcome is not None and entry.closed


def test_a_refused_rejudgement_is_not_judged_and_shows_no_old_verdict(
    harness: Harness, tmp_path: Path
) -> None:
    trial = harness.trial(spec_file(tmp_path / "spec", seeds=[1, 2, 3]))
    assert trial.run() == "judged"
    assert list((trial.record / "judgements").glob("*"))

    def refuse(*_: Any, **__: Any) -> Any:
        raise RuntimeError("the bundles differ beyond the declared difference")

    harness.judge.pair = refuse  # type: ignore[method-assign]
    again = harness.trial(spec_file(tmp_path / "spec", seeds=[1, 2, 3]))
    assert again.judge_and_report() == "refused"
    assert not list((again.record / "judgements").glob("*"))


def test_a_failed_simulator_never_passes_an_old_index_for_its_own(
    tmp_path: Path,
) -> None:
    from wardsim_trial.outside import OutsideError

    where = tmp_path / "arm"
    where.mkdir()
    one = RunSet.model_validate({"name": "b", "manifest": "fixture", "seeds": [1]})
    (where / "b.index.json").write_text(
        RunSetIndex(
            run_set=one, build="x", runs=(RunOutcome(seed=1, status="ran"),)
        ).model_dump_json(by_alias=True)
    )
    simulator = Simulator(["false"], CONTENT, tmp_path / "runs", tmp_path)
    two = one.model_copy(update={"seeds": (1, 2)})
    with pytest.raises(OutsideError):
        simulator.run_set(two, where)


def test_a_standard_is_refused_until_it_is_judged(tmp_path: Path) -> None:
    from wardsim_trial.spec import SpecError

    (tmp_path / "standard").mkdir()
    spec = spec_file(tmp_path / "spec", standard=str(tmp_path / "standard"))
    with pytest.raises(SpecError, match="not yet supported"):
        load(spec)


def test_a_given_stack_that_answers_everyone_is_refused(
    harness: Harness,
) -> None:
    from wardsim_trial.trial import asks_for_credentials

    found = asks_for_credentials(harness.stack.api)
    assert found is not None and "to a call with no credential" in found


def test_a_secured_given_stack_is_accepted_and_an_open_one_refused() -> None:
    """Third review, finding 1: the probe must use a route the real API serves for GET. Its
    POST-only routes answer 405 to a GET, which a correctly secured stack must not fail on."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from wardsim_trial.trial import asks_for_credentials

    def api(secured: bool) -> ThreadingHTTPServer:
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_: Any) -> None:
                return

            def do_GET(self) -> None:  # noqa: N802
                path = self.path.split("?")[0]
                if path == "/api/sim/runs":  # POST only, as services/api's control router
                    status = 405
                elif path == "/api/observer/runs":
                    good = self.headers.get("Authorization") == "Bearer operator-token"
                    status = 200 if good or not secured else 401
                else:
                    status = 404
                self.send_response(status)
                self.end_headers()

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server

    secured, open_ = api(True), api(False)
    try:
        assert asks_for_credentials(f"http://127.0.0.1:{secured.server_address[1]}") is None
        found = asks_for_credentials(f"http://127.0.0.1:{open_.server_address[1]}")
        assert found is not None and "answered 200" in found
    finally:
        secured.shutdown()
        open_.shutdown()


def test_the_report_prints_each_arms_own_instrument_words_and_none_without(
    harness: Harness, tmp_path: Path
) -> None:
    """WardLab request 2 (0.10.1): the runner prints an arm's options.instrument as written, and
    prints no instrument line for an arm without one, whatever else its options say."""
    spec = spec_file(
        tmp_path / "spec",
        seeds=[1],
        arms=[
            {"name": "baseline"},
            {"name": "own", "attached": system()},
            {"name": "quiet", "attached": system()},
        ],
        comparisons=[
            {"baseline": "baseline", "test": "own"},
            {"baseline": "baseline", "test": "quiet"},
        ],
    )
    text = yaml.safe_load(spec.read_text())
    text["arms"][1]["attached"]["options"]["instrument"] = "an agent system on trial"
    text["arms"][2]["attached"]["options"]["note"] = "not a test instrument"
    spec.write_text(yaml.safe_dump(text))
    trial = harness.trial(spec)
    trial.run()  # one seed is fewer than a judgement needs; the report is written all the same
    report = (trial.record / "report.md").read_text()
    assert "**own: an agent system on trial.**" in report
    assert "harms on purpose" not in report and "**quiet:" not in report


def test_each_named_scenario_is_judged_on_each_pair_and_reported_after_the_flow(
    harness: Harness, tmp_path: Path
) -> None:
    """WardLab request 5 (0.10.1): ``scenarios:`` judges every comparison on each one too, beside
    the flow judgement; a refused scenario is recorded and undoes nothing of the flow's."""
    spec = spec_file(tmp_path / "spec", scenarios=["scenario-x", "refused-here"])
    trial = harness.trial(spec)
    assert trial.run() == "refused"
    judgements = trial.record / "judgements"
    assert (judgements / "baseline-vs-system.json").is_file()  # the flow judgement stands
    assert (judgements / "baseline-vs-system.scenario-x.json").is_file()
    assert not (judgements / "baseline-vs-system.refused-here.json").exists()
    assert harness.judge.scenarios == ["scenario-x"]
    report = (trial.record / "report.md").read_text()
    flow = report.index("## Comparison baseline-vs-system\n")
    scenario = report.index("## Comparison baseline-vs-system: scenario scenario-x")
    assert flow < scenario and "| Measure | Unit | Worse |" in report[scenario:]
    assert "**Not judged**: the judge has no such scenario" in report


def test_what_the_scenarios_share_is_reported_once_and_above_them(
    harness: Harness, tmp_path: Path
) -> None:
    trial = harness.trial(spec_file(tmp_path / "spec", scenarios=["scenario-x", "scenario-y"]))
    trial.run()
    report = (trial.record / "report.md").read_text()
    assert report.count("nurse-time-asked, for the pair") == 1
    shared = report.index("what the scenarios share")
    assert shared < report.index("scenario scenario-x") < report.index("scenario scenario-y")


def test_a_trial_naming_no_scenario_is_as_before_and_check_refuses_one_the_judge_lacks(
    tmp_path: Path,
) -> None:
    from wardsim_contracts.judgement import JudgeDescription

    from wardsim_trial.spec import load, scenarios_refused

    plain = load(spec_file(tmp_path / "a"))
    assert plain.spec.scenarios == () and scenarios_refused(plain, "never asked") == []
    named = load(spec_file(tmp_path / "b", scenarios=["scenario-1", "scenario-9"]))
    judge = JudgeDescription.model_validate(
        {
            "name": "j",
            "version": "1",
            "measuresDigest": "d",
            "commands": ["describe", "baseline", "scenario"],
            "measures": [],
            "scenarios": [{"name": "scenario-1", "mechanisms": ["clinical"]}],
        }
    )
    assert scenarios_refused(named, judge) == [
        "scenarios: the judge has no scenario 'scenario-9' (it has: scenario-1)"
    ]
    assert scenarios_refused(named, "it failed")[0].startswith("scenarios: the judge could not")


# ------------------------------------------- the wall-clock limit and a stopped trial (0.10.2)


def test_setting_the_run_wall_limit_changes_no_pin_and_no_run_set(
    harness: Harness, tmp_path: Path
) -> None:
    """WardLab's item 19: a record made without the limit accepts a re-run with it, and judges
    against the same baselines (decision 457)."""
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    first = harness.trial(spec, stop_after=1)
    assert first.run() == "stopped"
    pin = (first.record / "pin.json").read_text()
    sets = {a.name: first.run_set(a) for a in first.spec.arms}
    (first.record / "STOP").unlink()
    data = yaml.safe_load(spec.read_text())
    data["limits"] = {"runWallSeconds": 30000}
    spec.write_text(yaml.safe_dump(data))
    again = harness.trial(spec)
    assert {a.name: again.run_set(a) for a in again.spec.arms} == sets
    assert again.pin().model_dump_json(by_alias=True, indent=2) == pin
    made = len(harness.simulator.made)
    assert again.run() == "judged"
    assert len(harness.simulator.made) == made  # the same baselines, reused
    assert json.loads((again.record / "plan.json").read_text())["limits"]["runWallSeconds"] == 30000


def test_a_stopped_trial_of_wall_limited_runs_writes_its_report_and_names_it(
    harness: Harness, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """WardLab's item 21: every run past its wall-clock limit, then a STOP: the report exists,
    with the seeds asked for, each run's outcome and how far it got, and the cost."""
    from wardsim_trial.cli import main

    harness.stack.run_calls = 10**9  # the system's runs never end by themselves
    harness.stack.measured = (3 * 86400.0, 10 * 86400.0)
    sim = iter(range(3 * 86400, 10**9, 4 * 3600))
    harness.stack.sim_seconds = lambda: float(next(sim))
    wall = iter(range(0, 10**9, 2000))
    spec = spec_file(tmp_path / "spec", seeds=[1, 2], run={"manifest": "fixture", "length": "7d"})
    trial = harness.trial(spec, stop_after=2, now=lambda: float(next(wall)))
    judged_before = trial.record / "judgements" / "baseline-vs-system.json"
    judged_before.parent.mkdir(parents=True)
    judged_before.write_text("{}")  # an earlier session's judgement is left alone
    assert trial.run() == "stopped"
    assert [o[3] for o in outcomes(trial)] == ["wall-limit", "wall-limit"]
    report = (trial.record / "report.md").read_text()
    assert "stopped before it was judged" in report
    assert "Seeds asked for: 1, 2." in report
    assert "## Comparison baseline-vs-system\n\n**Not yet judged.**" in report
    assert "- seed 1: system: wall-limit, reached " in report
    rows = [line for line in report.splitlines() if line.startswith("| system | ")]
    cost = [r for r in rows if "| wall-limit | " in r]  # the rest is completion by arm
    assert len(cost) == 2 and all(" of 7 d |" in r for r in cost), rows
    assert "## 7. What it cost" in report
    assert judged_before.read_text() == "{}" and not harness.judge.pairs
    assert main(["report", str(spec)]) == 0
    assert "stopped before it was judged" in capsys.readouterr().out


def test_a_stop_after_judging_leaves_the_judged_report_as_it_was(
    harness: Harness, tmp_path: Path
) -> None:
    """Decision 459: a trial judged, then run again with a STOP file left in its record, keeps
    the report its judging wrote; a stopped session takes nothing an earlier judging wrote."""
    spec = spec_file(tmp_path / "spec", seeds=[1, 2, 3])
    judged = harness.trial(spec)
    assert judged.run() == "judged"
    report = (judged.record / "report.md").read_text()
    assert "stopped before it was judged" not in report
    (judged.record / "STOP").write_text("")
    again = harness.trial(spec)
    assert again.run() == "stopped"
    assert (again.record / "report.md").read_text() == report
    assert (again.record / "judgements" / "baseline-vs-system.json").exists()


def test_the_cli_names_a_report_only_when_there_is_one(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from wardsim_trial.cli import _said

    trial = SimpleNamespace(record=tmp_path, spec=SimpleNamespace(name="t"))
    assert _said(trial, "stopped") == "t: stopped"
    (tmp_path / "report.md").write_text("# Trial t\n")
    assert _said(trial, "stopped") == f"t: stopped; the report is {tmp_path / 'report.md'}"


def test_a_record_written_by_0_10_1_still_loads() -> None:
    """Additive only: an outcome, a ledger and a specification as 0.10.1 wrote them."""
    from wardsim_contracts.trial import Ledger, TrialSpec

    outcome = {
        "contract": "wardsim.trial-outcome/1",
        "attemptId": "t/system/1/0/abcd1234",
        "arm": "system",
        "seed": 1,
        "outcome": "wall-limit",
        "reasons": ["past the run's wall-clock limit (21600.0 s)"],
        "times": {"made": 60.6, "ended": 21605.29},
    }
    ledger = Ledger.model_validate(
        {
            "contract": "wardsim.trial-ledger/1",
            "trial": "t",
            "entries": [
                {
                    "attemptId": "t/system/1/0/abcd1234",
                    "arm": "system",
                    "seed": 1,
                    "steps": ["intended", "closed"],
                    "outcome": outcome,
                }
            ],
            "wallSeconds": 46774.5,
        }
    )
    assert ledger.entries[0].outcome is not None and ledger.entries[0].outcome.reached is None
    spec = TrialSpec.model_validate(
        {
            "name": "t",
            "run": {"manifest": "m"},
            "seeds": [1],
            "arms": [{"name": "baseline"}],
            "limits": {"runWallSeconds": 21600.0, "minimumSeeds": 2},
        }
    )
    assert spec.limits.run_wall_seconds == 21600.0 and spec.baselines.store is None
