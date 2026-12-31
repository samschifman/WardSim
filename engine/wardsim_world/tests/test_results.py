# SPDX-License-Identifier: Apache-2.0
"""Tests whose results are readings of the patient, and who hears of them (part 6, stage D). An
invented ward: one hidden trouble that only a test shows, someone (``r1``) who looks after each
patient, and someone (``r2``) who is responsible for them and decides."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Case, Patient, Request, Result
from wardsim_world.world import World

from wardsim_plugins import default_registry

HOUR, DAY = 3600.0, 86400.0
STAY, EXAMINE, TAKE, LOOK, GIVE, COME, SPEAK, TELL = (f"s{n}" for n in range(1, 9))


def number(name: str, value: float, unit: str = "none", kind: str = "clinical_state") -> Any:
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
                "responds": {"e1": {"how": "end"}},
            }
        ],
        "readings": [
            {
                "reading": "x1",
                "by_test": True,
                "resting": "param:x1-rest",
                "noise": "param:x1-noise",
                "per_dimension": {"d1": "param:x1-w"},
            }
        ],
    }
}


def alone(chain: str, who: str, **step: Any) -> dict[str, Any]:
    steps = [{"step": chain, "who": [who], "how_long": "param:five", **step}]
    return {"chain": chain, "patient_comes": False, "steps": steps}


def ward(tests: bool = True) -> dict[str, Any]:
    extra: dict[str, Any] = {"once": True, "withdrawable": True}
    unit: dict[str, Any] = {
        "offers": [STAY, TAKE, LOOK, GIVE, COME, SPEAK],
        "roles": ["r1", "r2"],
        "places": [{"kind": "slot"}],
        "caseload": [
            {"role": "r1", "limit": "param:most", "places": ["slot"]},
            {"role": "r2", "limit": "param:most", "places": ["slot"]},
        ],
        "demand": [
            {"source": "arrival", "service": STAY, "chain": "c"},
            *(
                {
                    "source": "request",
                    "service": service,
                    "chain": chain,
                    "here_only": True,
                    **(extra if service == COME else {}),
                }
                for service, chain in (
                    (TAKE, "take"),
                    (LOOK, "look"),
                    (GIVE, "give"),
                    (COME, "come"),
                    (SPEAK, "speak"),
                )
            ),
        ],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "in",
                        "who": ["r1"],
                        "where": {"kind": "slot"},
                        "how_long": "param:five",
                        "holds": {"acquire": ["place:slot"]},
                        "asks_tests": "first",
                    },
                    {"step": "stay", "after": ["in"], "how_long": "param:stay"},
                ],
            },
            alone("take", "r1", collects=True),
            alone("look", "r2", sees_results=True),
            alone("give", "r1", treats_result=True, effects=["e1"]),
            alone("come", "r2", sees_results=True, effects=["e1"]),
            alone("speak", "r1", speaks=True),
        ],
        "tests": {
            "occasions": [
                {"occasion": "first", "readings": ["x1"], "share": "param:all"},
                {"occasion": "daily", "readings": ["x1"], "share": "param:all", "at": "param:dawn"},
                {
                    "occasion": "again",
                    "readings": ["x1"],
                    "share": "param:all",
                    "after": "param:later",
                    "remembered": True,
                },
            ],
            "limits": [{"reading": "x1", "high": 5, "critical_high": 8}],
            "taken_by": TAKE,
            "examined_by": EXAMINE,
            "told": "r1",
            "acts": "r2",
            "seen_by": LOOK,
            "given_by": GIVE,
            "looks": "param:day",
            "tell_service": TELL,
            "review_service": COME,
            "again": "again",
        },
    }
    if not tests:
        unit.pop("tests")
        for chain in unit["chains"]:
            for step in chain["steps"]:
                for key in ("asks_tests", "collects", "sees_results", "treats_result", "speaks"):
                    step.pop(key, None)
    return unit


BENCH = {
    "offers": [EXAMINE],
    "roles": ["r3"],
    "demand": [{"source": "request", "service": EXAMINE, "chain": "examine"}],
    "chains": [alone("examine", "r3")],
}


def hours(name: str, start: str, end: str) -> dict[str, Any]:
    value = {"dist": "hours", "start": start, "end": end}
    return {**number(name, 0, kind="hours"), "value": value}


def world(
    root: Path,
    *,
    deciders: int = 2,
    seed: int = 3,
    chance: float = 0.5,
    tests: bool = True,
    noise: float = 0.2,
    per_day: float = 8,
    **settings: Any,
) -> tuple[World, ListSink]:
    sink = ListSink()
    limit = number("most", 30, kind="staffing_limit")
    behaviour = [number(k.replace("_", "-"), v, "share", "setting") for k, v in settings.items()]
    w = bench(
        root,
        {"w": ward(tests), "lab": BENCH},
        [
            {
                "id": "w1",
                "definition": "w",
                "places": {"slot": 40},
                "staff": {"r1": {"always": 4}, "r2": {"always": deciders}},
            },
            {"id": "lab1", "definition": "lab", "staff": {"r3": {"always": 2}}},
        ],
        [
            fixed("five", 5),
            fixed("stay", 3 * 24 * 60),
            fixed("later", 4 * 60),
            number("all", 1.0, "share", "event_rate"),
            hours("dawn", "05:00", "06:00"),
            hours("day", "10:00", "18:00"),
            limit,
        ],
        services=[STAY],
        shifts={"always": {"start": "00:00", "end": "24:00"}},
        behaviour=behaviour,
        population_parameters=[
            number("size", 1.0),
            number("pace", 20.0),
            number("chance", chance, "share"),
            number("onset", 3, "hours", "clinical_duration"),
            number("x1-rest", 3.0),
            number("x1-noise", noise),
            number("x1-w", 10.0),
        ],
        population_extra=CLINICAL,
        per_day=per_day,
        seed=seed,
        sink=sink,
        plugins=default_registry().resolve({"following_up": "by_rate"} if settings else {}),
    )
    install_stop(w)
    return w, sink


def events(sink: ListSink, name: str) -> list[tuple[float, dict[str, Any]]]:
    return [
        (e.sim_time, e.payload)
        for e in sink.entries
        if isinstance(e.payload, dict) and e.payload.get("event") == name
    ]


def test_a_result_follows_the_patient_and_is_flagged_by_contents_limits(tmp_path: Path) -> None:
    w, sink = world(tmp_path)
    run(w, 3 * DAY)
    back = [p for _, p in events(sink, "result_back")]
    assert len(back) > 20
    shown = [p for p in back if p["shows"]]
    assert shown and all(p["values"]["x1"] > 3.4 for p in shown)
    for p in back:
        value = p["values"]["x1"]
        assert p["flags"].get("x1", "") == ("HH" if value > 8 else "H" if value > 5 else "")
        assert p["critical"] == (value > 8)
    ill = {p["subject"] for _, p in events(sink, "episode_began")}
    assert {p["subject"] for p in shown} <= ill


def test_a_critical_one_is_told_seen_and_treated_and_only_that_ends_the_trouble(
    tmp_path: Path,
) -> None:
    # Left alone: nobody orders anything, so the trouble goes on, whoever saw the result.
    w, sink = world(tmp_path / "left", result_act_share=0.0, chance=1.0)
    run(w, 3 * DAY)
    assert events(sink, "result_seen")
    assert not events(sink, "effect") and not events(sink, "result_acted_on")
    w, sink = world(tmp_path / "acted", chance=1.0)
    run(w, 3 * DAY)
    order = ("result_back", "result_telephoned", "result_told", "result_seen", "result_acted_on")
    critical = {p["result"] for _, p in events(sink, "result_back") if p["critical"]}
    whole = 0
    for result in critical:
        at = [
            next((t for t, p in events(sink, name) if p["result"] == result), None)
            for name in order
        ]
        if None not in at:
            whole += 1
            assert at == sorted(at)  # type: ignore[type-var]
    assert whole
    treated = {p["subject"] for _, p in events(sink, "result_acted_on")}
    ended = {p["subject"] for _, p in events(sink, "effect")}
    assert ended and ended <= treated
    assert events(sink, "test_meant"), "whoever orders something means to test again"


def test_a_value_depends_on_the_patient_and_the_moment_and_not_on_who_is_busy(
    tmp_path: Path,
) -> None:
    """The same luck in every arm: with a value drawn at one moment, two worlds that differ in
    who does the work and in what is asked for from outside read the same."""
    few, _ = world(tmp_path / "few", deciders=1, chance=0.0)
    many, _ = world(tmp_path / "many", deciders=4, chance=0.0)
    run(few, 6 * HOUR)
    run(many, 6 * HOUR)
    for patient in many.truth.all(Patient):
        many.request_service(COME, "patient", patient.id)
        many.request_service(SPEAK, "patient", patient.id)
    run(few, 2 * DAY)
    run(many, 2 * DAY)
    first, second = (
        {(r.subject, r.occasion, r.which): (r.values, r.flags) for r in w.truth.all(Result)
         if r.values}
        for w in (few, many)
    )  # fmt: skip
    shared = set(first) & set(second)
    assert len(shared) > 10
    assert all(first[k] == second[k] for k in shared)


def test_what_is_lost_as_a_patient_passes_on_is_found_only_by_looking(tmp_path: Path) -> None:
    w, sink = world(tmp_path, chance=1.0, result_look_delay=0.0)
    while not (meant := [r for r in w.truth.all(Result) if r.status == "meant"]):
        run(w, w.clock.now + HOUR)
        assert w.clock.now < 3 * DAY
    [result, *_] = meant
    w.plugins.knowing.passes = lambda *a: False  # type: ignore[method-assign]
    giver = result.holder
    w.results.passed(result.subject, giver, "someone-else")
    lost = events(sink, "result_lost")
    assert lost and lost[-1][1]["what"] == "to do"
    assert w.truth.require(Result, result.id).status == "lost"
    run(w, w.clock.now + 5 * HOUR)
    asked = [p for _, p in events(sink, "test_asked") if p["result"] == result.id]
    assert not asked, "nobody had it in mind, so it was never taken"


def test_what_was_asked_from_outside_is_ended_only_before_it_begins(tmp_path: Path) -> None:
    w, _ = world(tmp_path, per_day=20)
    run(w, 12 * HOUR)
    patients = sorted(w.truth.all(Patient), key=lambda p: p.id)
    asked = [w.request_service(COME, "patient", p.id, origin=f"Task/{p.id}") for p in patients]
    assert len(asked) > 3 and all(w.may_withdraw(r) for r in asked)
    assert w.end_unstarted(asked[-1], "cancelled:No longer wanted.")
    assert w.truth.require(Request, asked[-1]).outcome == "cancelled:No longer wanted."
    run(w, w.clock.now + 120)
    begun = [
        r
        for r in asked
        if (case := w.truth.require(Request, r).case)
        and any(s.status == "in_progress" for s in w.steps_of(w.truth.require(Case, case).id))
    ]
    assert begun and not w.end_unstarted(begun[0], "cancelled:Too late.")


@pytest.mark.parametrize("told", ["nobody", "someone"])
def test_someone_named_is_told_or_the_asker_hears_why_not(tmp_path: Path, told: str) -> None:
    w, sink = world(tmp_path, chance=0.0)
    run(w, 6 * HOUR)
    patient = w.truth.all(Patient)[0]
    heard: list[tuple[str, str, str | None]] = []
    w.results.told_listeners.append(lambda *a: heard.append(a))
    if told == "nobody":
        assert w.results.tell(None, patient.id, "Task/1") == "It names nobody to tell."
        return
    person = w.results._responsible(patient.id, "w1", w.results.units["w1"])
    assert w.results.tell(person, patient.id, "Task/1") is None
    run(w, w.clock.now + HOUR)
    assert heard == [("Task/1", "completed", None)]
    [(_, p)] = events(sink, "told_of_patient")
    assert p["outside"] and p["responsible"] and p["person"] == person


def test_a_unit_without_tests_has_none_of_it(tmp_path: Path) -> None:
    w, sink = world(tmp_path, tests=False)
    run(w, DAY)
    assert "results" not in w.mechanisms()
    assert not w.truth.all(Result) and not events(sink, "test_asked")
