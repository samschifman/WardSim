# SPDX-License-Identifier: Apache-2.0
"""A patient's hidden state and the episodes that move it (part 5, H89). An invented ward whose
patients may have an episode from arrival, and one from an exposure a step begins."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Patient
from wardsim_world.state import Curve, Episode, State, end, first_reaching, hold

from wardsim_plugins import default_registry

HOUR, DAY = 3600.0, 86400.0


def number(
    name: str, value: float, unit: str = "none", kind: str = "clinical_state"
) -> dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": value, "unit": unit},
        "traces_to": [],
        "confidence": "Assumed",
    }


def drawn(name: str, low: float, high: float, unit: str = "none") -> dict[str, Any]:
    return {
        "name": name,
        "kind": "clinical_state",
        "value": {"dist": "uniform", "low": low, "high": high, "unit": unit},
        "traces_to": [],
        "confidence": "Assumed",
    }


CLINICAL = {
    "clinical": {
        "dimensions": ["d1", "d2"],
        "shapes": [
            {"shape": "drift", "points": [[0, 0], [1, 1]], "continues": True},
            {"shape": "settle", "points": [[0, 0], [2, 1], [6, 0]]},
        ],
        "episodes": [
            {
                "episode": "k1",
                "shape": "drift",
                "sizes": {"d1": "param:k1-size"},
                "pace": "param:k1-pace",
                "chance": "param:k1-chance",
                "onset": "param:k1-onset",
                "responds": {"e1": {"how": "hold", "lasts": "param:hold-for"}},
            },
            {
                "episode": "k2",
                "shape": "settle",
                "sizes": {"d2": "param:k2-size"},
                "begins": "exposure",
                "exposure": "x1",
                "hazard": "param:x1-hazard",
            },
        ],
    }
}


def ward(exposure_hours: float) -> dict[str, Any]:
    return {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "start",
                        "how_long": "param:five",
                        "exposes": [{"exposure": "x1", "lasts": "param:exposed-for"}],
                    },
                    {"step": "stay", "after": ["start"], "how_long": "param:stay"},
                ],
            }
        ],
    }


def world(
    root: Path,
    seed: int,
    *,
    clinical: bool = True,
    exposure_hours: float = 8.0,
    sink: ListSink | None = None,
) -> Any:
    sink = sink if sink is not None else ListSink()
    w = bench(
        root,
        {"w": ward(exposure_hours)},
        [{"id": "w1", "definition": "w", "staff": {"r1": {"always": 6}}}],
        [
            fixed("stay", 36 * 60),
            fixed("five", 5),
            number("exposed-for", exposure_hours * 60, "minutes", "step_duration"),
        ],
        shifts={"always": {"start": "00:00", "end": "24:00"}},
        population_parameters=[
            drawn("k1-size", 0.5, 1.5),
            drawn("k1-pace", 1.0, 2.0),
            number("k1-chance", 0.4, "share"),
            drawn("k1-onset", 1, 20, "hours"),
            number("hold-for", 2, "hours"),
            drawn("k2-size", 1, 2),
            number("x1-hazard", 0.08),
        ],
        population_extra=CLINICAL if clinical else None,
        per_day=24,
        seed=seed,
        sink=sink,
        plugins=default_registry().resolve({}),
    )
    install_stop(w)
    return w


def patients(w: Any) -> list[Patient]:
    return sorted(w.truth.query(Patient), key=lambda p: p.id)


def sampled(root: str, seed: int) -> list[tuple[str, int, float, float]]:
    """Every patient's two dimensions on the hour, after a run of two days."""
    w = world(Path(root), seed)
    run(w, 2 * DAY)
    out = []
    for p in patients(w):
        for h in range(48):
            v = w.states.values(p, h * HOUR)
            out.append((p.id, h, round(v["d1"], 9), round(v["d2"], 9)))
    return out


# ------------------------------------------------------------------------------ the maths


def test_a_shape_is_straight_lines_and_a_hold_stands_its_own_time_still() -> None:
    shapes, kinds = {"drift": Curve(((0, 0), (1, 1)), continues=True)}, {"k": "drift"}
    episode = Episode("k", HOUR, 2.0, {"a": 2.0})
    state = State([episode])
    assert [state.value("a", h * HOUR, shapes, kinds) for h in (0, 1, 3, 5)] == [0, 0, 2, 4]
    assert first_reaching(state, "a", 3.0, 0, shapes, kinds) == 4 * HOUR
    held = State([hold(episode, 3 * HOUR, HOUR)])
    assert [held.value("a", h * HOUR, shapes, kinds) for h in (3, 4, 5)] == [2, 2, 3]
    assert first_reaching(held, "a", 3.0, 0, shapes, kinds) == 5 * HOUR
    ended = State([end(episode, 3 * HOUR, 2 * HOUR)])
    assert [ended.value("a", h * HOUR, shapes, kinds) for h in (3, 4, 5, 9)] == [2, 1, 0, 0]
    assert first_reaching(ended, "a", 3.0, 0, shapes, kinds) is None


def test_an_effect_before_onset_or_after_the_end_changes_nothing() -> None:
    episode = Episode("k", 5 * HOUR, 1.0, {"a": 1.0})
    assert hold(episode, HOUR, HOUR) == episode
    over = end(episode, 6 * HOUR, 0.0)
    assert hold(over, 7 * HOUR, HOUR) == over and end(over, 8 * HOUR, 0.0) == over


# ------------------------------------------------------------------------------ in a world


def test_the_same_seed_gives_the_same_state_at_every_moment_in_two_processes(
    tmp_path: Path,
) -> None:
    here = sampled(str(tmp_path / "a"), 5)
    code = (
        f"import json, sys; sys.path.insert(0, {str(Path(__file__).parent)!r}); "
        f"from test_state import sampled; print(json.dumps(sampled({str(tmp_path / 'b')!r}, 5)))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=600)
    assert done.returncode == 0, done.stderr
    there = json.loads(done.stdout.strip().splitlines()[-1])
    assert here == [tuple(x) for x in there]
    assert any(d1 > 0 for _, _, d1, _ in here) and any(d2 > 0 for _, _, _, d2 in here)


def test_a_patient_with_no_episode_is_at_rest_for_the_whole_stay(tmp_path: Path) -> None:
    w = world(tmp_path, 3)
    run(w, 2 * DAY)
    quiet = [p for p in patients(w) if not p.clinical.get("episodes")]
    assert quiet
    for p in quiet:
        assert all(w.states.values(p, h * HOUR) == {"d1": 0.0, "d2": 0.0} for h in range(48))


def test_state_at_a_moment_does_not_depend_on_how_often_it_was_asked_for(
    tmp_path: Path,
) -> None:
    left, right = world(tmp_path / "l", 9), world(tmp_path / "r", 9)
    asked = 0
    for minute in range(0, 2 * 24 * 60, 10):
        run(left, minute * 60.0)
        for p in patients(left):
            left.states.values(p)
            asked += 1
    run(left, 2 * DAY)
    run(right, 2 * DAY)
    assert asked > 1000
    assert [p.clinical for p in patients(left)] == [p.clinical for p in patients(right)]


def began(w: Any) -> dict[str, float]:
    return {
        p.id: e["onset"]
        for p in patients(w)
        for e in p.clinical.get("episodes", ())
        if e["kind"] == "k2"
    }


def test_the_same_exposure_begins_the_same_episode_at_the_same_moment_and_less_begins_later(
    tmp_path: Path,
) -> None:
    long_a, long_b = world(tmp_path / "a", 4), world(tmp_path / "b", 4)
    short = world(tmp_path / "c", 4, exposure_hours=3.0)
    for w in (long_a, long_b, short):
        run(w, 2 * DAY)
    assert began(long_a) == began(long_b) and began(long_a)
    fewer = began(short)
    assert len(fewer) < len(began(long_a))
    for patient, at in fewer.items():  # the same luck: no sooner with less exposure
        assert began(long_a)[patient] <= at + 1e-6


def test_a_run_that_turns_none_of_it_on_writes_nothing_of_it(tmp_path: Path) -> None:
    sink = ListSink()
    w = world(tmp_path, 2, clinical=False, sink=sink)
    run(w, DAY)
    assert patients(w) and all(not p.clinical for p in patients(w))
    text = json.dumps([e.payload for e in sink.entries], default=str)
    assert "episode" not in text and '"exposure"' not in text and "clinical" not in text


def test_time_already_at_a_level_counts_when_an_unrelated_episode_begins() -> None:
    """Regression (review of part 5): every change reckoned a consequence's time at its level
    afresh from now, so an episode beginning on another dimension put the deadline back."""
    from wardsim_world.state import States

    shapes = {"drift": Curve(((0.0, 0.0), (1.0, 1.0)), continues=True)}
    kinds = {"k1": "drift", "k2": "drift"}
    states = States.__new__(States)
    states.shapes, states.kinds = shapes, kinds
    # d1 reaches 1.0 at 60 minutes and stays above it; the consequence wants 30 minutes there.
    state = State([Episode("k1", 0.0, 1.0, {"d1": 1.0})])
    assert states._when(state, "d1", 1.0, 0.0, 30 * 60) == 90 * 60
    state.episodes.append(Episode("k2", 80 * 60, 1.0, {"d2": 1.0}))
    assert states._when(state, "d1", 1.0, 80 * 60, 30 * 60) == 90 * 60


def test_an_occurrence_added_during_an_exposure_leaves_it_running(tmp_path: Path) -> None:
    """Regression (review of part 5): adding an occurrence cleared the running exposure, so its
    hours stopped counting and a pending onset could be lost."""
    w = world(tmp_path, 4)
    run(w, 2 * HOUR)
    patient = next(p for p in patients(w) if "x1" in p.clinical.get("exposure", {}))
    before = dict(patient.clinical["exposure"]["x1"])
    assert before.get("since") is not None
    w.states.exposed(patient.id, "x1", "adds", None, 1.0)
    after = w.truth.require(Patient, patient.id).clinical["exposure"]["x1"]
    assert after.get("since") == w.clock.now and after.get("until") == before.get("until")
    later = w.clock.now + HOUR
    assert w.states._amount(after, later) >= w.states._amount(before, w.clock.now) + 1.0 + 1.0
