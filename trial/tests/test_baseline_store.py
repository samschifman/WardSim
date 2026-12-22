# SPDX-License-Identifier: Apache-2.0
"""Baselines shared by trials through a store (0.10.2; WardLab's item 22; decision 459).

The simulator is real, by command, on the test fixtures' content: reuse is its decision, by a
run's whole identity, and the runner never takes another trial's record on trust.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import yaml

from wardsim_trial.spec import load
from wardsim_trial.trial import Trial

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
FAKES = Path(__file__).resolve().parent / "fakes"
BIN = Path(sys.executable).parent


def specification(folder: Path, name: str, length: str = "2h") -> Path:
    folder.mkdir(parents=True)
    spec: dict[str, Any] = {
        "contract": "wardsim.trial/1",
        "name": name,
        "simulator": {"argv": [str(BIN / "wardsim")], "content": str(CONTENT)},
        "run": {"manifest": "fixture", "length": length},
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
                    "ready": {"kind": "line", "match": "^READY$"},
                    "alive": {"kind": "process"},
                },
            },
        ],
        "comparisons": [{"baseline": "baseline", "test": "system"}],
        "baselines": {"store": "../store"},
    }
    path = folder / "trial.yaml"
    path.write_text(yaml.safe_dump(spec))
    return path


def baselines_of(path: Path) -> tuple[Trial, dict[int, dict[str, Any]]]:
    trial = Trial(load(path), log=lambda _m: None)
    trial.baselines()
    trial.write_provenance(SimpleNamespace())  # type: ignore[arg-type]
    index = json.loads((trial.record / "arms" / "baseline" / "index.json").read_text())
    return trial, {r["seed"]: r for r in index["runs"]}


def test_two_trials_share_a_store_and_a_different_run_makes_its_own(tmp_path: Path) -> None:
    first, made = baselines_of(specification(tmp_path / "one", "one"))
    assert {r["status"] for r in made.values()} == {"ran"}
    store = (tmp_path / "store").resolve()
    assert first.headless_runs == store / "headless-runs"
    assert not (first.record / "headless-runs").exists()

    second, reused = baselines_of(specification(tmp_path / "two", "two"))
    assert {r["status"] for r in reused.values()} == {"reused"}  # no headless run made
    for seed in (1, 2):
        assert reused[seed]["simulationDigest"] == made[seed]["simulationDigest"]
        assert reused[seed]["bundle"] == made[seed]["bundle"]
    provenance = json.loads((second.record / "provenance.json").read_text())
    assert provenance["baselines"] == {
        "store": str(store),
        "seeds": {"baseline": {"1": "reused", "2": "reused"}},
    }
    assert json.loads((first.record / "provenance.json").read_text())["baselines"]["seeds"] == {
        "baseline": {"1": "made", "2": "made"}
    }
    # The store is not part of the pin.
    assert "store" not in second.pin().model_dump_json()

    _other, own = baselines_of(specification(tmp_path / "three", "three", length="3h"))
    assert {r["status"] for r in own.values()} == {"ran"}
    assert {r["simulationDigest"] for r in own.values()}.isdisjoint(
        {r["simulationDigest"] for r in made.values()}
    )
