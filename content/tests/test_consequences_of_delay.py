# SPDX-License-Identifier: Apache-2.0
"""Delay has operational consequences in the emergency department, and no clinical ones (H21)."""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path
from typing import Any

import pytest
from wardsim_content.schema import Override, Value
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, check_package, resolve_parameters
from wardsim_kernel import History, Kernel
from wardsim_plugins import default_registry
from wardsim_world import Case, Patient, RunClock, StepState, World

CONTENT = Path(__file__).resolve().parents[1]
DAY, HOUR = 86400.0, 3600.0
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)
#: The register's curve (lwbs_wait_curve), as the population package carries it.
CURVE = (0.02, 0.0467, 0.0733, 0.10)
FACTOR = {"1": 0.0, "2": 0.0, "3": 0.5, "4": 1.0, "5": 1.0}


def week(overrides: dict[str, Override] | None = None) -> tuple[World, ListSink]:
    """A simulated week of community-200, with some of its parameters replaced."""
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(H, "community-200"),
        library.package(P, "community-adults"),
        library.package(B, "plain"),
    )
    parameters, _ = resolve_parameters(packages, overrides)
    sink = ListSink()
    kernel = Kernel(11, clock_settings=NO_AGENTS, sink=sink)
    world = World(
        kernel,
        default_registry().resolve(),
        *packages,
        library.vocabularies(),
        calendar=RunClock(),
        parameters=parameters,
    )
    world.build()
    world.clock.set_horizon(7 * DAY)
    kernel.run_to_end()
    return world, sink


def minutes(median: float) -> Override:
    return Override(value=Value(dist="lognormal", median=median, sigma=0.5, unit="minutes"))


@pytest.fixture(scope="module")
def usual() -> tuple[World, ListSink]:
    return week()


@pytest.fixture(scope="module")
def slow() -> tuple[World, ListSink]:
    # One queue made longer: every patient needs far more of a nurse's time in the bay, so
    # bays empty slowly and the wait for one grows.
    return week({"nursing-care-duration": minutes(110)})


#: The waits a patient may give up: for triage, and then for a bay.
WAITS = ("triage", "rooming")


def looks(world: World, sink: ListSink) -> list[tuple[str, int, bool]]:
    """For every wait a patient could give up: their triage level, how many times the wait was
    looked at (once for each whole hour it lasted), and whether it ended in their leaving."""
    left_after = {
        e.payload["step"]: int(e.payload["waited"] // HOUR)
        for e in sink.entries
        if e.payload.get("event") == "wait_ended"
    }
    out = []
    # Finished cases have left memory (H27); the log has every one of them.
    everything = History(sink.entries)
    for case in everything.all(Case):
        if case.unit != "ed-1":
            continue  # the waits a patient may give up are the emergency department's
        patient = everything.get(Patient, case.subject)
        assert patient is not None
        for name in WAITS:
            state = everything.get(StepState, f"{case.id}/{name}")
            if state is None or state.ready_since is None:
                continue
            if state.id in left_after:
                out.append((patient.acuity or "", left_after[state.id], True))
                continue
            until = state.started if state.started is not None else world.clock.now
            out.append((patient.acuity or "", int((until - state.ready_since) // HOUR), False))
    return out


def left_rate(run: tuple[World, ListSink]) -> float:
    cases = History(run[1].entries).all(Case)
    return sum(c.path == "left-without-being-seen" for c in cases) / len(cases)


def expected_leavers(world: World, sink: ListSink) -> float:
    """How many the register's curve says should have left, given the waits that happened.

    Every look that was taken had the curve's chance, for that hour and that patient's triage
    level, of ending the wait. The sum of those chances over all the looks is the number the
    curve expects to leave.
    """
    total = 0.0
    for level, count, _left in looks(world, sink):
        for hour in range(1, count + 1):
            total += 1.0 - math.exp(-CURVE[min(hour, len(CURVE)) - 1] * FACTOR[level])
    return total


def test_a_longer_queue_means_more_patients_leave_without_being_seen(
    usual: tuple[World, ListSink], slow: tuple[World, ListSink]
) -> None:
    assert left_rate(slow) > 3 * left_rate(usual)
    assert left_rate(slow) > 0.03


def test_the_number_who_leave_is_what_the_registers_curve_implies_for_the_waits_that_happened(
    slow: tuple[World, ListSink],
) -> None:
    world, sink = slow
    left = sum(c.path == "left-without-being-seen" for c in History(sink.entries).all(Case))
    expected = expected_leavers(world, sink)
    assert left > 100
    assert 0.8 * expected < left < 1.25 * expected, (left, expected)


def test_who_leaves_follows_the_triage_level_as_the_curve_says(
    slow: tuple[World, ListSink],
) -> None:
    seen: dict[str, list[int]] = {}
    for level, count, left in looks(*slow):
        totals = seen.setdefault(level, [0, 0])
        totals[0] += left
        totals[1] += count
    assert seen["1"][0] == 0 and seen["2"][0] == 0  # the sickest never leave
    per_look = {level: gone / max(1, count) for level, (gone, count) in seen.items()}
    assert seen["3"][0] > 10 and seen["4"][0] > 10
    assert per_look["4"] > 1.3 * per_look["3"] > 0  # level 3 leaves at half the rate of level 4


def test_nobody_leaves_in_the_first_hour(slow: tuple[World, ListSink]) -> None:
    waited = [
        e.payload["waited"] for e in slow[1].entries if e.payload.get("event") == "wait_ended"
    ]
    assert waited and min(waited) >= HOUR


def test_a_clinical_course_is_unchanged_by_any_delay(
    usual: tuple[World, ListSink], slow: tuple[World, ListSink]
) -> None:
    def course(run: tuple[World, ListSink]) -> dict[str, Any]:
        return {
            p.id: (p.arrived, p.journey, p.acuity, p.needs, p.durations, p.hazards)
            for p in History(run[1].entries).all(Patient)
        }

    one, two = course(usual), course(slow)
    assert one == two and len(one) > 600  # the same people, needing the same things
    # ...though far more of them waited, and more left.
    assert left_rate(slow) > left_rate(usual)


def test_the_log_times_every_time_critical_step_and_judges_none(
    slow: tuple[World, ListSink],
) -> None:
    world, sink = slow
    notes = [e.payload for e in sink.entries if e.payload.get("event") == "time_critical_step"]
    steps = {n["step"] for n in notes}
    assert steps == {"triage", "assessment"}
    assessed = sum(
        1
        for s in History(sink.entries).all(StepState)
        if s.name == "assessment" and s.finished is not None
    )
    assert sum(n["step"] == "assessment" for n in notes) == assessed > 300
    for note in notes[:200]:
        assert set(note) - {"involves"} == {
            "event", "step", "subject", "unit", "ready", "started", "finished",
        }  # fmt: skip
        assert note["ready"] <= note["started"] <= note["finished"]
    text = json.dumps([e.to_dict() for e in sink.entries[:20000]]).lower()
    for word in ("late", "breach", "target", "overdue", "violation", "missed", "score"):
        assert f'"{word}' not in text, word


def test_no_consequence_hangs_on_a_stand_ins_drawn_delay() -> None:
    library = ContentLibrary(CONTENT)
    vocabularies = library.vocabularies()
    for name in ("community-200", "community-200-fast-track"):
        package = library.package(H, name)
        stand_ins = {s.service for s in package.hospital.stand_ins}  # type: ignore[union-attr]
        limited = [
            (unit.unit_definition, step.step, step.waits_for)
            for unit in package.units.values()
            for chain in unit.chains
            for step in chain.steps
            if step.time_limit is not None
        ]
        # The only waits that can end badly are for a bay or a chair: things an agent can act on.
        assert limited and all(waits_for not in stand_ins for _, _, waits_for in limited)
        assert {s for _, s, _ in limited} <= {"triage", "quick-look", "rooming", "assessment"}
        assert check_package(package, vocabularies) == []


def test_content_that_hangs_a_consequence_on_a_stand_in_is_refused(tmp_path: Path) -> None:
    import shutil

    content = tmp_path / "content"
    shutil.copytree(CONTENT, content, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    unit = content / "hospitals" / "community-200" / "units" / "emergency-department.yaml"
    text = unit.read_text()
    marker = "  - step: lab-result\n"  # a stand-in in the simpler hospital (H42)
    assert marker in text
    unit.write_text(
        text.replace(
            marker,
            marker
            + "    time_limit:\n      hazard: need:leaving-hazard\n"
            + "      otherwise: left-without-being-seen\n",
        )
    )
    library = ContentLibrary(content)
    problems = check_package(library.package(H, "community-200-stand-ins"), library.vocabularies())
    assert any("no consequence may depend on a stand-in's drawn delay" in str(p) for p in problems)


def test_the_curve_is_the_populations_and_the_behaviour_package_sets_only_the_level() -> None:
    library = ContentLibrary(CONTENT)
    population, behaviour = library.package(P, "community-adults"), library.package(B, "plain")
    hazard = population.parameters["leaving-hazard"]
    assert hazard.kind.value == "hazard_curve" and hazard.traces_to == ("lwbs_wait_curve",)
    assert hazard.by_key is not None and hazard.by_key["4"].curve == CURVE
    assert all(v == 0 for v in hazard.by_key["1"].curve or ())
    assert behaviour.parameters == {}  # nothing about patients here
    assert "consequences" not in behaviour.manifest.plugins.binds  # so: the default, level A+
    text = "".join(p.read_text() for p in CONTENT.rglob("*.yaml"))
    assert "lwbs_rate" not in text  # the comparison figure is loaded nowhere


def test_triage_is_first_come_first_served_whatever_the_level_turns_out_to_be(
    slow: tuple[World, ListSink],
) -> None:
    """H27: the triage level is not known until triage finds it, so the least sick no longer
    wait for triage behind everyone's nursing care in a slowed department."""
    everything = History(slow[1].entries)
    waits: dict[str, list[float]] = {}
    for case in everything.all(Case):
        patient = everything.get(Patient, case.subject)
        triage = everything.get(StepState, f"{case.id}/triage")
        if patient and triage and triage.started is not None and triage.ready_since is not None:
            waits.setdefault(patient.acuity, []).append(triage.started - triage.ready_since)
    sickest = statistics.median(waits["1"] + waits["2"])
    least = statistics.median(waits["4"] + waits["5"])
    assert least <= 1.5 * sickest + 60, (least, sickest)
    assert max(len(waits["4"]), len(waits["5"])) > 10
