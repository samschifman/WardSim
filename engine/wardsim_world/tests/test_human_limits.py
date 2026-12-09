# SPDX-License-Identifier: Apache-2.0
"""Human limits in staff behaviour (phase H23).

The same hospital and the same patients, run with the simple staff rules and with staff who look
at the board now and then and are interrupted while they work. The work is the same. The waits
are not.
"""

from __future__ import annotations

from pathlib import Path
from statistics import median
from typing import Any

import pytest
from wardsim_kernel.testing import ListSink
from wardsim_plugins.defaults import FirstComeByRole, HumanLimits, VariableResponse
from wardsim_world.testing import make_world

from wardsim_content import ContentLibrary, PackageKind
from wardsim_plugins import default_registry
from wardsim_world import Case, Message, Patient, Person, StepState, World

FIXTURES = (
    Path(__file__).resolve().parents[2] / "wardsim_content" / "tests" / "fixtures" / "content"
)
DAY = 86400.0
#: The fixture's chains, by what each step needs: these are attended by somebody.
ATTENDED = {"greet", "prepare", "mend", "tidy"}


def bound(behaviour: str) -> Any:
    """The plug-ins a behaviour package binds, as the engine host resolves them."""
    package = ContentLibrary(FIXTURES).package(PackageKind.BEHAVIOUR, behaviour)
    return default_registry().resolve(dict(package.manifest.plugins.binds))


def three_days(behaviour: str) -> tuple[World, ListSink]:
    sink = ListSink()
    world = make_world(
        FIXTURES, "fixture-a", "fixture-pop", behaviour, seed=3, sink=sink, plugins=bound(behaviour)
    )
    world.clock.set_horizon(3 * DAY)
    world.kernel.run_to_end()
    return world, sink


@pytest.fixture(scope="module")
def simple() -> tuple[World, ListSink]:
    return three_days("fixture-plain")


@pytest.fixture(scope="module")
def limited() -> tuple[World, ListSink]:
    return three_days("fixture-slow")


def waits(world: World) -> list[float]:
    """For every attended step that started: how long it sat ready before somebody took it."""
    return [
        s.started - s.ready_since
        for s in world.truth.all(StepState)
        if s.started is not None and s.ready_since is not None and s.workers
    ]


def test_a_behaviour_package_binds_the_staff_rules(simple: Any, limited: Any) -> None:
    assert isinstance(simple[0].plugins.staff_rules, FirstComeByRole)
    assert isinstance(limited[0].plugins.staff_rules, HumanLimits)
    assert isinstance(limited[0].plugins.response, VariableResponse)


def test_with_human_limits_a_step_sits_ready_before_anyone_notices_it(
    simple: Any, limited: Any
) -> None:
    before, after = waits(simple[0]), waits(limited[0])
    assert len(before) > 300 and len(after) > 300
    # With the simple rules most work is taken the instant it is ready.
    assert median(before) == 0.0
    assert sum(w == 0.0 for w in before) / len(before) > 0.5
    # With human limits it waits for somebody's next look: up to the interval, often less,
    # because there is more than one person looking.
    assert median(after) > 60.0
    assert sum(w == 0.0 for w in after) / len(after) < 0.2
    assert sum(after) / len(after) > sum(before) / len(before) + 120.0


def test_the_wait_is_bounded_by_how_often_people_look_when_someone_is_free(limited: Any) -> None:
    world, _ = limited
    interval = world.params.fixed_seconds("board-check-interval")
    assert interval == 1200.0
    # A unit with several people rarely leaves work unseen for a whole interval.
    after = sorted(waits(world))
    assert after[len(after) // 2] < interval


def test_the_two_runs_differ_in_the_waits_and_not_in_what_work_exists(
    simple: Any, limited: Any
) -> None:
    one, two = simple[0], limited[0]

    def course(world: World) -> dict[str, Any]:
        return {
            p.id: (p.arrived, p.journey, p.acuity, p.needs, p.durations, p.hazards)
            for p in world.truth.all(Patient)
        }

    assert course(one) == course(
        two
    )  # the same people arrive at the same moments, needing the same
    assert {p.id: (p.unit, p.roles, p.shift) for p in one.truth.all(Person)} == {
        p.id: (p.unit, p.roles, p.shift) for p in two.truth.all(Person)
    }

    def first_case(world: World) -> dict[str, tuple[str, str, tuple[str, ...]]]:
        """Each patient's first case: where, which chain, and the steps it is made of."""
        return {
            c.subject: (c.unit, c.chain, tuple(sorted(s.name for s in world.steps_of(c.id))))
            for c in world.truth.all(Case)
            if c.id.endswith("/1")
        }

    assert first_case(one) == first_case(two)
    # The definition of every piece of work is the same; only when it was done differs.
    started_one = {s.id: s.started for s in one.truth.all(StepState) if s.started is not None}
    started_two = {s.id: s.started for s in two.truth.all(StepState) if s.started is not None}
    shared = started_one.keys() & started_two.keys()
    assert len(shared) > 300
    assert sum(started_two[k] >= started_one[k] for k in shared) / len(shared) > 0.9


def test_interruptions_make_attended_work_take_longer(simple: Any, limited: Any) -> None:
    def taken(world: World) -> dict[str, float]:
        return {
            s.id: s.finished - s.started
            for s in world.truth.all(StepState)
            if s.finished is not None and s.started is not None and s.workers
        }

    one, two = taken(simple[0]), taken(limited[0])
    shared = sorted(one.keys() & two.keys())
    assert len(shared) > 300
    assert all(two[k] >= one[k] - 1e-6 for k in shared)  # never shorter
    longer = [k for k in shared if two[k] > one[k] + 1.0]
    assert 0.1 < len(longer) / len(shared) < 0.9  # some were interrupted, some were not
    extra = [two[k] - one[k] for k in longer]
    assert all(abs(e / 60.0 - round(e / 60.0)) < 1e-6 for e in extra)  # whole interruptions


def test_replies_take_the_time_the_behaviour_package_says(limited: Any) -> None:
    world = make_world(
        FIXTURES, "fixture-a", "fixture-pop", "fixture-slow", seed=3, plugins=bound("fixture-slow")
    )
    for n in range(200):
        world.deliver_message("back-1/mover/night-1", f"message/{n}", sender="agent-1", text="hi")
    delays = sorted(m.due for m in world.truth.all(Message) if m.due is not None)
    assert len(delays) == 200 and len(set(delays)) > 150
    assert 120 < delays[100] < 260  # a median of about three minutes, scaled by the person
    assert delays[-1] > 4 * delays[100]  # with a long tail


def test_the_same_seed_gives_the_same_run_with_human_limits(limited: Any) -> None:
    again, sink = three_days("fixture-slow")
    first = [(e.sim_time, e.kind, repr(e.payload)) for e in limited[1].entries]
    second = [(e.sim_time, e.kind, repr(e.payload)) for e in sink.entries]
    assert first == second and len(first) > 2000
