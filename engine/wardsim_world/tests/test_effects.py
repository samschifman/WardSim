# SPDX-License-Identifier: Apache-2.0
"""Effects, limits and consequences (part 5, H92). An invented ward where each patient's one
episode begins five hours after arrival and reaches its level in four; a step a fixed time after
arrival may act on it; a responder of one person; a unit with places that a consequence asks for.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Case, Patient, StepState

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


CLINICAL = {
    "clinical": {
        "dimensions": ["d1"],
        "shapes": [{"shape": "drift", "points": [[0, 0], [1, 1]], "continues": True}],
        "episodes": [
            {
                "episode": "k1",
                "shape": "drift",
                "sizes": {"d1": "param:size"},
                "pace": "param:pace",
                "chance": "param:chance",
                "onset": "param:onset",
                "responds": {"e1": {"how": "hold", "lasts": "param:hold-for"}},
            }
        ],
        "consequences": [
            {
                "consequence": "c1",
                "dimension": "d1",
                "level": 1.0,
                "after": "param:after",
                "asks_for": "s2",
                "consequence_is": "moved",
                "also_is": ["harmed"],
                "draws": {"span": "param:away"},
            }
        ],
    }
}


def ward(treat_after_hours: float | None) -> dict[str, Any]:
    steps: list[dict[str, Any]] = [{"step": "arrive", "how_long": "param:five"}]
    if treat_after_hours is not None:
        steps += [
            {"step": "wait", "after": ["arrive"], "how_long": "param:treat-at"},
            {
                "step": "treat",
                "after": ["wait"],
                "who": ["r1"],
                "how_long": "zero",
                "effects": ["e1"],
            },
        ]
    steps.append({"step": "stay", "after": ["arrive"], "how_long": "param:stay"})
    return {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": steps}],
    }


AWAY = {
    "offers": ["s2"],
    "places": [{"kind": "k-bed"}],
    "roles": ["r2"],
    "demand": [{"source": "request", "service": "s2", "chain": "away"}],
    "chains": [
        {
            "chain": "away",
            "steps": [
                {
                    "step": "stay",
                    "who": ["r2"],
                    "where": {"kind": "k-bed"},
                    "how_long": "need:span",
                    "holds": {"acquire": ["place:k-bed"]},
                }
            ],
        }
    ],
}

RESPONDER = {
    "offers": ["s3"],
    "roles": ["r5"],
    "demand": [{"source": "request", "service": "s3", "chain": "respond"}],
    "chains": [
        {
            "chain": "respond",
            "patient_comes": False,
            "steps": [{"step": "attend", "who": ["r5"], "how_long": "param:attend"}],
        }
    ],
}


def world(
    root: Path,
    *,
    treat_after: float | None = None,
    per_day: float = 2,
    sink: ListSink | None = None,
) -> Any:
    w = bench(
        root,
        {"w": ward(treat_after), "a": AWAY, "rrt": RESPONDER},
        [
            {"id": "w1", "definition": "w", "staff": {"r1": {"always": 4}}},
            {"id": "a1", "definition": "a", "places": {"k-bed": 3}, "staff": {"r2": {"always": 3}}},
            {"id": "rrt1", "definition": "rrt", "staff": {"r5": {"always": 1}}},
        ],
        [
            fixed("five", 5),
            fixed("stay", 3 * 24 * 60),
            fixed("attend", 30),
            number("treat-at", (treat_after or 0) * 60, "minutes", "step_duration"),
        ],
        services=["s1"],
        shifts={"always": {"start": "00:00", "end": "24:00"}},
        population_parameters=[
            number("size", 1.0),
            number("pace", 4.0),
            number("chance", 1.0, "share"),
            number("onset", 5, "hours", "clinical_duration"),
            number("hold-for", 2, "hours"),
            number("after", 30, "minutes"),
            number("away", 2, "days", "clinical_duration"),
        ],
        population_extra=CLINICAL,
        per_day=per_day,
        seed=3,
        sink=sink if sink is not None else ListSink(),
        plugins=default_registry().resolve({}),
    )
    install_stop(w)
    return w


def first(w: Any) -> Patient:
    return sorted(w.truth.query(Patient), key=lambda p: p.arrived)[0]


def test_an_effect_before_onset_changes_nothing(tmp_path: Path) -> None:
    plain, early = world(tmp_path / "a"), world(tmp_path / "b", treat_after=2)
    for w in (plain, early):
        run(w, 1.5 * DAY)
    p, q = first(plain), first(early)
    assert p.id == q.id
    assert [e["onset"] for e in p.clinical["episodes"]] == [
        e["onset"] for e in q.clinical["episodes"]
    ]
    assert "holds" not in q.clinical["episodes"][0]
    assert all(
        plain.states.value(p, "d1", t * HOUR) == early.states.value(q, "d1", t * HOUR)
        for t in range(0, 30)
    )


def test_an_effect_during_an_episode_holds_it_for_the_declared_time_and_no_longer(
    tmp_path: Path,
) -> None:
    w = world(tmp_path, treat_after=7)  # two hours into the episode
    run(w, 1.5 * DAY)
    p = first(w)
    onset = p.clinical["episodes"][0]["onset"]
    treated = onset + 2 * HOUR + 5 * 60  # arrival step was five minutes
    value = lambda t: w.states.value(p, "d1", t)  # noqa: E731
    assert abs(value(treated + HOUR) - value(treated)) < 1e-9  # held
    assert abs(value(treated + 2 * HOUR) - value(treated)) < 1e-9  # to the end of the hold
    assert value(treated + 3 * HOUR) > value(treated) + 0.2  # and no longer


def test_a_patient_left_past_the_level_is_moved_and_takes_a_place(tmp_path: Path) -> None:
    w = world(tmp_path)
    run(w, 1.5 * DAY)
    p = first(w)
    onset = p.clinical["episodes"][0]["onset"]
    assert "c1" in p.clinical.get("happened", ())
    assert p.unit == "a1"
    cases = {c.id for c in w.truth.query(Case, unit="a1") if c.subject == p.id}
    steps = [s for s in w.truth.query(StepState, unit="a1") if s.case in cases]
    assert any(s.place for s in steps), "it takes a place there"
    # It happened when the level had been held for its time: four hours of run-up, half an hour.
    assert min(s.ready_since or 0 for s in steps) >= onset + 4.5 * HOUR - 1


def test_with_one_responder_and_two_calls_the_second_waits_and_the_log_says_why(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    w = bench(
        tmp_path,
        {"w": ward(None), "a": AWAY, "rrt": RESPONDER},
        [
            {"id": "w1", "definition": "w", "staff": {"r1": {"always": 4}}},
            {"id": "a1", "definition": "a", "places": {"k-bed": 3}, "staff": {"r2": {"always": 3}}},
            {"id": "rrt1", "definition": "rrt", "staff": {"r5": {"always": 1}}},
        ],
        [
            fixed("five", 5),
            fixed("stay", 3 * 24 * 60),
            fixed("attend", 30),
            number("treat-at", 0, "minutes", "step_duration"),
        ],
        services=["s1"],
        population_parameters=[
            number("size", 1.0),
            number("pace", 4.0),
            number("chance", 0.0, "share"),
            number("onset", 5, "hours", "clinical_duration"),
            number("hold-for", 2, "hours"),
            number("after", 30, "minutes"),
            number("away", 2, "days", "clinical_duration"),
        ],
        population_extra=CLINICAL,
        per_day=24,
        seed=3,
        sink=sink,
        plugins=default_registry().resolve({}),
    )
    install_stop(w)
    run(w, 3 * HOUR)
    two = sorted(w.truth.query(Patient), key=lambda p: p.arrived)[:2]
    assert len(two) == 2
    for p in two:
        w.request_service("s3", "patient", p.id, from_unit="w1")
    run(w, w.clock.now + 2 * HOUR)
    attends = sorted(
        (s for s in w.truth.query(StepState, unit="rrt1")), key=lambda s: s.started or 0
    )
    assert len(attends) == 2 and all(s.started is not None for s in attends)
    first_done = (attends[0].started or 0) + 30 * 60
    assert (attends[1].started or 0) >= first_done - 1e-6
    # The log says so: the second attendance was ready when asked for, and began only when the
    # one responder was free; it was taken on by the same person.
    second = [
        e.payload["after"]
        for e in sink.entries
        if isinstance(e.payload, dict) and e.payload.get("entityId") == attends[1].id
    ]
    assert any(a.get("status") == "ready" for a in second)
    assert (attends[1].ready_since or 0) < (attends[1].started or 0) - 60
    assert attends[1].workers == attends[0].workers


def test_a_consequence_logs_the_events_it_also_is_at_the_same_moment(tmp_path: Path) -> None:
    """Decision 423: the harm assumed is logged beside the move, as its own event."""
    sink = ListSink()
    w = world(tmp_path, sink=sink)
    run(w, 1.5 * DAY)
    p = first(w)

    def at(kind: str) -> list[float]:
        return [
            e.sim_time
            for e in sink.entries
            if isinstance(e.payload, dict)
            and e.payload.get("event") == kind
            and e.payload.get("subject") == p.id
        ]

    assert at("moved") and at("moved") == at("harmed")


# ---------------------------------------------------- regressions from the second review of part 5


def begun(w: Any) -> Patient:
    """Run until the first patient's episode has begun, and return them."""
    while True:
        if w.truth.query(Patient) and first(w).clinical.get("episodes"):
            return first(w)
        run(w, w.clock.now + 10 * 60)


def test_an_effects_draws_are_named_by_the_kind_of_episode_not_its_place_in_the_list(
    tmp_path: Path,
) -> None:
    """With another episode before it in the list (one that began only in this arm), the same
    episode takes the same draws: luck is the patient's and the kind's, never the list's."""
    w = world(tmp_path)
    p = begun(w)
    (episode,) = p.clinical["episodes"]
    other = {**episode, "kind": "k0", "onset": episode["onset"] - 60}
    w.states.by_kind["k0"] = w.states.by_kind["k1"].model_copy(update={"episode": "k0"})
    w.states.kinds["k0"] = w.states.kinds["k1"]
    w.states._store(p, episodes=[other, episode])
    named: list[tuple[Any, ...]] = []
    duration = w.params.duration
    w.params.duration = lambda name, *key, **kw: named.append(key) or duration(name, *key, **kw)
    w.states.affected(p.id, ["e1"], "w1")
    assert (("state", p.id, "k1", "hold", "e1")) in named
    assert all(isinstance(part, str) for key in named for part in key)


def test_a_consequence_due_between_units_waits_for_a_unit_and_comes_there(tmp_path: Path) -> None:
    sink = ListSink()
    w = world(tmp_path, sink=sink)
    p = begun(w)
    onset = p.clinical["episodes"][0]["onset"]
    w._set(p, unit=None)  # being taken elsewhere when the consequence falls due
    run(w, onset + 5 * HOUR)
    names = [e.payload.get("event") for e in sink.entries if isinstance(e.payload, dict)]
    assert "consequence_waits" in names and "moved" not in names
    w._set(w.truth.require(Patient, p.id), unit="w1")
    w.states.arrived_in_unit(p.id)
    run(w, w.clock.now + HOUR)
    assert w.truth.require(Patient, p.id).unit == "a1"  # moved, from the ward it reached


def test_a_consequence_for_a_patient_already_where_it_would_send_them_asks_for_nothing(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    w = world(tmp_path, sink=sink)
    p = begun(w)
    onset = p.clinical["episodes"][0]["onset"]
    w._set(p, unit="a1")  # already in the unit that answers the move
    run(w, onset + 5 * HOUR)
    names = [e.payload.get("event") for e in sink.entries if isinstance(e.payload, dict)]
    assert "consequence_already_there" in names and "moved" not in names
