# SPDX-License-Identifier: Apache-2.0
"""A trial that sets its clock is judged (decision 406; WardLab's request of 17 December 2026),
and one that sets its run wall-clock limit too (decision 457; WardLab's item 19, 22 December).

No attached trial with a clock setting had ever been judged: a test run carries its clock in its
run specification, and the judge refused any pair that differed in it. Here the whole path is
real but the stack's services: the runner, the simulator by command for the baselines, the
engine in process behind the stack's HTTP face for the test runs (``engine_stack``), and the
judge by command. Nothing of the engine or the judge is imported (rule 1).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import yaml

from wardsim_trial.lifecycle import Where
from wardsim_trial.spec import load
from wardsim_trial.stack import StackClient
from wardsim_trial.trial import StackUse, Trial

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
FAKES = Path(__file__).resolve().parent / "fakes"
BIN = Path(sys.executable).parent
CLOCK = {"tailSeconds": 0.2, "maxHoldSeconds": 1200}
#: Above the hold limit, as the check asks (decision 456).
RUN_WALL = 3600


def specification(folder: Path) -> Path:
    folder.mkdir(parents=True)
    spec: dict[str, Any] = {
        "contract": "wardsim.trial/1",
        "name": "clocked",
        "simulator": {"argv": [str(BIN / "wardsim")], "content": str(CONTENT)},
        "judge": {"argv": [str(BIN / "wardsim-judge")]},
        "run": {"manifest": "fixture", "length": "2h"},
        "seeds": [1, 2],
        "arms": [
            {"name": "baseline"},
            {
                "name": "system",
                "attached": {
                    "label": "sys",
                    "prepare": {
                        "command": {
                            "argv": [sys.executable, str(FAKES / "fake_system.py")],
                            "stays": True,
                        }
                    },
                    "ready": {"kind": "line", "match": "^READY$", "timeoutSeconds": 30},
                    "alive": {"kind": "process"},
                    "stop": {"graceSeconds": 5},
                    "options": {"mode": "good"},
                },
            },
        ],
        "comparisons": [{"baseline": "baseline", "test": "system"}],
        "clock": CLOCK,
        "limits": {"minimumSeeds": 2, "runWallSeconds": RUN_WALL},
    }
    path = folder / "trial.yaml"
    path.write_text(yaml.safe_dump(spec))
    return path


def test_a_trial_that_sets_its_clock_hold_limit_and_wall_limit_is_judged_by_the_real_judge(
    tmp_path: Path, engine_stack: Any
) -> None:
    stack = engine_stack(CONTENT, tmp_path / "stack-runs")

    def opener(_trial: Trial, _lane: int) -> StackUse:
        client = StackClient(stack.api, "a-token-the-stand-in-ignores")
        return StackUse(client, Where(stack.api, stack.runs), owned=True, close=client.close)

    trial = Trial(
        load(specification(tmp_path / "spec")),
        open_stack=opener,
        log=lambda _m: None,
        watch_seconds=0.01,
    )
    assert trial.run() == "judged", (trial.record / "report.md").read_text()

    # The pair was judged, not refused.
    judgement = json.loads((trial.record / "judgements" / "baseline-vs-system.json").read_text())
    assert judgement["measures"]
    test = json.loads((trial.record / "pairs" / "baseline-vs-system" / "b.index.json").read_text())
    base = json.loads((trial.record / "pairs" / "baseline-vs-system" / "a.index.json").read_text())
    assert sorted(r["seed"] for r in test["runs"]) == [1, 2]

    # Each test run was made with the trial's tail and hold limit, and says so in its identity;
    # no baseline carries a clock.
    for run in test["runs"]:
        identity = json.loads((Path(run["bundle"]) / "identity.json").read_text())
        assert identity["runSpec"]["clock"]["tailSeconds"] == CLOCK["tailSeconds"]
        assert identity["runSpec"]["clock"]["maxHoldSeconds"] == CLOCK["maxHoldSeconds"]
    for run in base["runs"]:
        identity = json.loads((Path(run["bundle"]) / "identity.json").read_text())
        assert "clock" not in identity["runSpec"] and not identity["runSpec"]["attached"]
        # The wall-clock limit is in no run's identity (WardLab's item 19).
        assert "runWallSeconds" not in json.dumps(identity)

    # The limit in effect is recorded, and is not in the pin.
    plan = json.loads((trial.record / "plan.json").read_text())
    assert plan["limits"]["runWallSeconds"] == RUN_WALL
    assert "runWallSeconds" not in (trial.record / "pin.json").read_text()

    # Every outcome says how far its run got: to the end of its measured part (item 20).
    ledger = json.loads((trial.record / "ledger.json").read_text())
    for entry in ledger["entries"]:
        outcome = entry["outcome"]
        identity = json.loads((Path(outcome["bundle"]) / "identity.json").read_text())
        assert outcome["measuredFrom"] == identity["measuredFrom"]
        assert outcome["measuredTo"] == identity["measuredTo"] == outcome["reached"]
    assert "| 2 h of 2 h |" in (trial.record / "report.md").read_text()
