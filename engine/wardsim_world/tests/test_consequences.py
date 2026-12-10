# SPDX-License-Identifier: Apache-2.0
"""Consequences of delay, level A+ (phase H21).

Delay has consequences where the link is mechanical: a patient who waits too long leaves; work
that misses its hours waits for tomorrow; a case not ready for its booked slot loses it (tested
with bookings, in ``test_flow``). Nothing clinical is claimed, and nothing is judged.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink
from wardsim_plugins.contracts import check
from wardsim_plugins.interfaces import Consequence, WaitContext
from wardsim_world.bench import bench, fixed, install_stop, run

from wardsim_content import ContentError
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_world import Case, Patient, StepState, World

HOUR = 3600.0
DAY = 86400.0
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)


def unit(**step: Any) -> dict[str, Any]:
    """One room, one member of staff, and a wait for the room that a patient may give up."""
    return {
        "offers": ["s1"],
        "roles": ["r1"],
        "places": [{"kind": "room"}],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "see",
                        "who": ["r1"],
                        "where": "room",
                        "how_long": "param:ta",
                        "time_limit": {"hazard": "need:patience", "otherwise": "gave-up"},
                        **step,
                    }
                ],
                "paths": {"gave-up": {"point": "p3"}},
            }
        ],
    }


def crowd(
    tmp_path: Path,
    patience: dict[str, tuple[float, ...]],
    *,
    patients: int = 400,
    plugins: Any = None,
    sink: ListSink | None = None,
    **step: Any,
) -> World:
    """Many patients arrive at once at a unit where nobody is working, so all of them wait."""
    kernel = Kernel(1, clock_settings=NO_AGENTS, sink=sink) if sink else None
    world = bench(
        tmp_path,
        {"u": unit(**step)},
        [{"id": "u1", "definition": "u", "places": {"room": 1}, "staff": {"r1": {"always": 1}}}],
        [fixed("ta", 10)],
        patience=patience,
        plugins=plugins,
        kernel=kernel,
    )
    install_stop(world)
    world.apply_change({"change": "staff_absent", "unit": "u1", "role": "r1"})
    for ordinal in range(patients):
        world.admit("door", ordinal)
    return world


def left_by_level(world: World) -> dict[str, tuple[int, int]]:
    """For each level: how many gave up, of how many."""
    out: dict[str, list[int]] = {}
    for case in world.truth.all(Case):
        patient = world.truth.require(Patient, case.subject)
        counts = out.setdefault(patient.acuity or "", [0, 0])
        counts[1] += 1
        counts[0] += case.path == "gave-up"
    return {level: (gone, of) for level, (gone, of) in out.items()}


# ================================================================ leaving


def test_a_patient_who_waits_gives_up_at_the_rate_their_own_curve_gives(tmp_path: Path) -> None:
    # Low: 10% an hour from the first hour. High: never. The curve is the population's.
    world = crowd(tmp_path, {"high": (0.0,), "low": (0.1,), "default": (0.0,)})
    run(world, 5 * HOUR + 1)
    left = left_by_level(world)
    assert left["high"][0] == 0  # nobody at this level ever leaves
    gone, of = left["low"]
    expected = 1 - math.exp(-0.1 * 5)  # five hourly looks at a hazard of 0.1
    assert of > 150 and abs(gone / of - expected) < 0.08, (gone, of, expected)


def test_the_chance_follows_the_curve_hour_by_hour(tmp_path: Path) -> None:
    # Nothing in the first two hours, then 30% an hour: the last value carries on.
    world = crowd(tmp_path, {"default": (0.0, 0.0, 0.3)})
    run(world, 2 * HOUR + 1)
    assert sum(gone for gone, _ in left_by_level(world).values()) == 0
    run(world, 3 * HOUR + 1)
    first = sum(gone for gone, _ in left_by_level(world).values())
    assert abs(first / 400 - (1 - math.exp(-0.3))) < 0.07
    run(world, 6 * HOUR + 1)
    later = sum(gone for gone, _ in left_by_level(world).values())
    assert abs(later / 400 - (1 - math.exp(-0.3 * 4))) < 0.07


def test_a_longer_wait_means_more_leave_and_a_shorter_one_fewer(tmp_path: Path) -> None:
    counts = []
    for hours in (2, 8):
        world = crowd(tmp_path / str(hours), {"default": (0.05,)})
        run(world, hours * HOUR + 1)
        counts.append(sum(gone for gone, _ in left_by_level(world).values()))
    assert counts[0] < counts[1]
    assert abs(counts[1] / 400 - (1 - math.exp(-0.05 * 8))) < 0.07


def test_someone_who_is_seen_in_time_does_not_leave(tmp_path: Path) -> None:
    world = crowd(tmp_path, {"default": (5.0,)}, patients=1)  # would certainly leave at one hour
    world.apply_change({"change": "staff_return", "unit": "u1", "role": "r1"})
    run(world, 3 * HOUR)
    (case,) = world.truth.all(Case)
    assert case.path is None and case.status == "done"


def test_the_same_patients_leave_whatever_else_is_going_on(tmp_path: Path) -> None:
    """The draw is named by the patient, the step and the hour: it is not "the next number"."""
    gone = []
    for patients in (200, 400):
        world = crowd(tmp_path / str(patients), {"default": (0.2,)}, patients=patients)
        run(world, 3 * HOUR + 1)
        gone.append({c.subject for c in world.truth.all(Case) if c.path == "gave-up"})
    first_200 = {f"p/door/{n}" for n in range(200)}
    assert gone[0] == gone[1] & first_200 and gone[0]


# ======================================================== nothing clinical


def test_a_clinical_course_is_unchanged_by_any_delay(tmp_path: Path) -> None:
    def course(world: World) -> list[tuple[Any, ...]]:
        return [
            (p.id, p.journey, p.acuity, sorted(p.needs.items()), sorted(p.durations.items()))
            for p in world.truth.all(Patient)
        ]

    waited = crowd(tmp_path / "a", {"default": (0.3,)}, patients=100)
    before = course(waited)
    run(waited, 12 * HOUR)
    assert any(c.path == "gave-up" for c in waited.truth.all(Case))
    assert course(waited) == before  # hours of waiting, and people leaving: nobody's course moved
    prompt = crowd(tmp_path / "b", {"default": (0.3,)}, patients=100)
    prompt.apply_change({"change": "staff_return", "unit": "u1", "role": "r1"})
    run(prompt, 12 * HOUR)
    assert course(prompt) == before  # and it is the same course when they did not wait


def test_the_default_makes_no_clinical_claim() -> None:
    plugin = default_registry().create("consequences")
    check("consequences", plugin)
    world_rng = Kernel(1).randomness
    for hour in range(1, 200):
        wait = WaitContext("s", "step", hour * HOUR, alternative="gone", hazard_per_hour=0.5)
        result = plugin.consequence(wait, world_rng)
        assert result is None or (result.path == "gone" and result.course == {})


# ============================================================ the level-B hook


class Worsens:
    """A stand-in for level B: after three hours' wait the patient is sicker and leaves the queue
    by another door. Not a claim about medicine — proof that the seam is there."""

    def consequence(self, wait: WaitContext, rng: Any) -> Consequence | None:
        if wait.waited >= 3 * HOUR and wait.alternative:
            return Consequence(wait.subject, wait.step, wait.alternative, course={"level": "high"})
        return None


def test_another_consequence_model_can_be_swapped_in(tmp_path: Path) -> None:
    check("consequences", Worsens())
    registry = default_registry()
    registry.register("consequences", "worsens", Worsens)
    world = crowd(
        tmp_path,
        {"default": (0.0,)},
        patients=20,
        plugins=registry.resolve({"consequences": "worsens"}),
    )
    run(world, 2 * HOUR + 1)
    assert not any(c.path for c in world.truth.all(Case))
    run(world, 3 * HOUR + 1)
    assert all(c.path == "gave-up" for c in world.truth.all(Case))
    assert {p.needs.get("level") for p in world.truth.all(Patient)} == {"high"}


# ==================================================== timing, and no judgement


def test_the_log_carries_when_a_time_critical_step_happened_and_no_judgement(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    world = crowd(tmp_path, {"default": (0.0,)}, patients=3, sink=sink, time_critical=True)
    run(world, 2 * HOUR)
    world.apply_change({"change": "staff_return", "unit": "u1", "role": "r1"})
    run(world, 4 * HOUR)
    notes = [e.payload for e in sink.entries if e.payload.get("event") == "time_critical_step"]
    assert len(notes) == 3
    first = min(notes, key=lambda n: n["started"])
    assert set(first) - {"involves"} == {
        "event", "step", "subject", "unit", "ready", "started", "finished",
    }  # fmt: skip
    assert first["ready"] == 0.0 and first["started"] == 2 * HOUR
    assert first["finished"] == 2 * HOUR + 600
    # Times, and nothing that says whether they were good enough.
    text = json.dumps([e.to_dict() for e in sink.entries]).lower()
    for word in ("late", "breach", "target", "overdue", "violation", "missed", "score"):
        assert f'"{word}' not in text, word


def test_a_step_that_is_not_marked_leaves_no_such_note(tmp_path: Path) -> None:
    sink = ListSink()
    world = crowd(tmp_path, {"default": (0.0,)}, patients=1, sink=sink)
    world.apply_change({"change": "staff_return", "unit": "u1", "role": "r1"})
    run(world, HOUR)
    assert not [e for e in sink.entries if e.payload.get("event") == "time_critical_step"]


# ================================================= missing the hours of the day


def test_work_that_misses_its_hours_happens_tomorrow(tmp_path: Path) -> None:
    hours = {
        "name": "office-hours",
        "kind": "hours",
        "value": {"dist": "hours", "start": "09:00", "end": "15:00"},
        "traces_to": [],
        "confidence": "Assumed",
    }
    two_steps = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "work", "who": ["r1"], "how_long": "param:long"},
                    {
                        "step": "send-home",
                        "who": ["r1"],
                        "after": ["work"],
                        "how_long": "param:ta",
                        "when_allowed": "param:office-hours",
                    },
                ],
            }
        ],
    }
    world = bench(
        tmp_path,
        {"u": two_steps},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 2}}}],
        [fixed("ta", 10), fixed("long", 60), hours],
    )
    install_stop(world)
    run(world, 13.5 * HOUR)
    early = world.admit("door", 0)  # ready to go at 14:30: inside the hours
    run(world, 14.5 * HOUR)
    late = world.admit("door", 1)  # ready to go at 15:30: the cut-off has passed
    run(world, 2 * DAY)
    sent = {
        patient: world.truth.require(StepState, f"case/{patient}/1/send-home").started
        for patient in (early, late)
    }
    assert sent[early] == 14.5 * HOUR
    assert sent[late] == DAY + 9 * HOUR  # nine o'clock the next morning


# ============================================================ what content may say


def test_a_time_limit_is_a_deadline_or_a_hazard_and_a_hazard_is_the_patients(
    tmp_path: Path,
) -> None:
    both = {
        "hazard": "need:patience",
        "deadline": {"anchor": "ready", "offset": "param:ta"},
        "otherwise": "gave-up",
    }
    for bad in (both, {"otherwise": "gave-up"}, {"hazard": "param:ta", "otherwise": "gave-up"}):
        with pytest.raises((ContentError, ValueError)):
            bench(
                tmp_path / str(len(bad)) / str("hazard" in bad),
                {"u": unit(time_limit=bad)},
                [{"id": "u1", "definition": "u", "places": {"room": 1}}],
                [fixed("ta", 10)],
            )
