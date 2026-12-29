# SPDX-License-Identifier: Apache-2.0
"""When a patient is fit to go, who says so, and who comes back (part 6). An invented ward whose
patients have one reading: a stay that is the care they came for, a step that says they are fit,
and the way out. One hidden dimension moves the reading out of its limits."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Patient

from wardsim_record import Documenter, RecordView

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0


def number(name: str, value: Any, unit: str = "none", kind: str = "clinical_state") -> Any:
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": value, "unit": unit},
        "traces_to": [],
        "confidence": "Assumed",
    }


def shares(name: str, kind: str, **by_count: float) -> dict[str, Any]:
    table = {k.removeprefix("n"): v for k, v in by_count.items()}
    return {**number(name, 0, kind=kind), "value": {"dist": "table", "table": table}}


def world(
    root: Path,
    *,
    chance: float = 0.0,
    overlooked: float = 0.0,
    early: float = 0.0,
    early_asked: float = 0.0,
    by_signs: float = 0.0,
    per_day_left: float = 0.0,
) -> tuple[Any, ListSink, RecordView]:
    """A stay of two days; an episode, if any, puts the reading out from three hours on and
    settles by itself in a day."""
    sink = ListSink()
    ward = {
        "offers": ["s1", "s4"],
        "roles": ["r1"],
        "demand": [
            {"source": "arrival", "service": "s1", "chain": "c"},
            {"source": "request", "service": "s4", "chain": "see", "here_only": True},
        ],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "stay",
                        "how_long": "param:stay",
                        "judged": {
                            "hours": "param:morning",
                            "within": "param:day",
                            "share": "param:early",
                            "share_asked": "param:early-asked",
                        },
                    },
                    {
                        "step": "say",
                        "after": ["stay"],
                        "who": ["r1"],
                        "how_long": "param:ten",
                        "when_allowed": "param:rounds",
                        "when_fit": "param:overlooked",
                    },
                    {"step": "go", "after": ["say"], "who": ["r1"], "how_long": "param:ten"},
                ],
            },
            {
                "chain": "see",
                "patient_comes": False,
                "steps": [
                    {"step": "see", "who": ["r1"], "how_long": "param:ten", "opens": ["say"]}
                ],
            },
        ],
        "dues": [
            {
                "due": "observe",
                "who": "r1",
                "every": "param:hourly",
                "how_long": "param:one",
                "observes": True,
            }
        ],
    }

    def hours(name: str, start: str, end: str) -> dict[str, Any]:
        window = {"dist": "hours", "start": start, "end": end}
        return {**number(name, 0, kind="hours"), "value": window}

    clinical = {
        "dimensions": ["d1"],
        "shapes": [{"shape": "bump", "points": [[0, 0], [0.1, 1], [0.9, 1], [1, 0]]}],
        "episodes": [
            {
                "episode": "k1",
                "shape": "bump",
                "sizes": {"d1": "param:size"},
                "pace": "param:pace",
                "chance": "param:chance",
                "onset": "param:onset",
            }
        ],
        "readings": [
            {"reading": "x1", "resting": "param:x1-rest", "per_dimension": {"d1": "param:x1-w"}}
        ],
        "leaving": {
            "signs": [{"reading": "x1", "out_from": 5}],
            "window": "param:window",
            "returns": {
                "services": ["s1"],
                "by_signs": "param:by-signs",
                "after": "param:back-after",
                "per_day_of_care_left": "param:per-day-left",
                "after_care_left": "param:back-after",
                "at_level": 0.9,
            },
        },
    }
    w = bench(
        root,
        {"w": ward},
        [{"id": "w1", "definition": "w", "staff": {"r1": {"always": 3}}}],
        [
            fixed("stay", 2 * 24 * 60),
            fixed("ten", 10),
            fixed("one", 1),
            fixed("day", 24 * 60),
            fixed("hourly", 60),
            hours("morning", "09:00", "10:00"),
            hours("rounds", "14:00", "15:00"),
            number("early", early, "share", "event_rate"),
            number("early-asked", early_asked, "share", "event_rate"),
            shares("overlooked", "event_rate", n1=overlooked),
        ],
        services=["s1"],
        shifts={"always": {"start": "00:00", "end": "24:00"}},
        population_parameters=[
            number("size", 1.0),
            number("pace", 24, "hours", "clinical_duration"),
            number("chance", chance, "share"),
            number("onset", 30, "hours", "clinical_duration"),
            number("x1-rest", 1.0),
            number("x1-w", 8.0),
            number("window", 24, "hours", "clinical_duration"),
            number("back-after", 6, "hours", "clinical_duration"),
            shares("by-signs", "clinical_state", n0=0.0, n1=by_signs),
            number("per-day-left", per_day_left, "share"),
        ],
        population_extra={"clinical": clinical},
        per_day=3,
        seed=5,
        sink=sink,
    )
    install_stop(w)
    view = RecordView()
    Documenter(w, view, lambda s: datetime(2027, 3, 1) + timedelta(seconds=s))
    return w, sink, view


def story(sink: ListSink, name: str) -> dict[str, tuple[float, dict[str, Any]]]:
    """Each patient's first event of this name."""
    found: dict[str, tuple[float, dict[str, Any]]] = {}
    for e in sink.entries:
        if isinstance(e.payload, dict) and e.payload.get("event") == name:
            found.setdefault(str(e.payload["subject"]), (e.sim_time, e.payload))
    return found


def first(w: Any) -> str:
    while not (here := w.truth.query(Patient)):
        run(w, w.clock.now + 10 * MIN)
    return str(min(here, key=lambda p: p.arrived).id)


def test_a_patient_is_fit_when_their_care_is_done_and_someone_says_so_later(
    tmp_path: Path,
) -> None:
    w, sink, _ = world(tmp_path)
    who = first(w)
    run(w, 4 * DAY)
    fit, said, left = (story(sink, n)[who] for n in ("fit_to_go", "said_fit", "left_hospital"))
    assert fit[0] == story(sink, "care_done")[who][0], "no sign was out, so at once"
    assert said[0] >= fit[0] and said[0] % DAY >= 14 * HOUR, "said on the round"
    assert left[1]["fit"] is True and left[1]["signs"] == [] and left[1]["care_left"] == 0


def test_a_sign_out_of_its_limits_holds_them_until_it_has_been_in_for_the_window(
    tmp_path: Path,
) -> None:
    w, sink, _ = world(tmp_path, chance=1.0)
    who = first(w)
    run(w, 6 * DAY)
    fit = story(sink, "fit_to_go")[who][0]
    last_out = max(
        e.sim_time
        for e in sink.entries
        if isinstance(e.payload, dict)
        and e.payload.get("event") == "measured"
        and e.payload["subject"] == who
        and float(e.payload["readings"]["x1"]) >= 5
        and e.sim_time < fit
    )
    assert fit > story(sink, "care_done")[who][0]
    assert abs(fit - (last_out + DAY)) <= 1.0
    assert story(sink, "said_fit")[who][0] >= fit


def test_signs_overlooked_let_a_patient_go_unfit_and_the_log_says_which(tmp_path: Path) -> None:
    w, sink, _ = world(tmp_path, chance=1.0, overlooked=1.0)
    who = first(w)
    run(w, 5 * DAY)
    left = story(sink, "left_hospital")[who][1]
    assert left["signs"] == ["x1"] and left["fit"] is False


def test_asking_whether_they_can_go_brings_the_round_forward_and_can_call_care_done_early(
    tmp_path: Path,
) -> None:
    w, sink, _ = world(tmp_path, early_asked=1.0)
    who = first(w)
    run(w, w.clock.now + 30 * HOUR)
    assert who not in story(sink, "judged_ready_early"), "never by itself, its share being none"
    asked = w.clock.now
    w.request_service("s4", "patient", who)
    run(w, asked + 2 * HOUR)
    early = story(sink, "judged_ready_early")[who][1]
    assert 0 < early["care_left"] <= DAY
    assert story(sink, "left_hospital")[who][1]["care_left"] > 0


def test_asking_long_before_their_care_is_near_its_end_changes_nothing(tmp_path: Path) -> None:
    w, sink, _ = world(tmp_path, early=1.0, early_asked=1.0)
    who = first(w)
    run(w, w.clock.now + HOUR)
    w.request_service("s4", "patient", who)
    run(w, w.clock.now + 4 * HOUR)
    assert who not in story(sink, "judged_ready_early")


def test_who_comes_back_is_the_same_person_in_the_record_and_a_new_patient_of_the_run(
    tmp_path: Path,
) -> None:
    w, sink, view = world(tmp_path, early=1.0, per_day_left=100.0)
    run(w, 5 * DAY)
    again, (back, said) = min(story(sink, "came_back").items(), key=lambda kv: kv[1][0])
    who = said["was"]
    assert again == f"{who}/back-1" and said["why"] == "care"
    assert abs(back - story(sink, "left_hospital")[who][0] - 6 * HOUR) < 1.0
    people = {r["id"]: r for r in view.all("Patient")}
    was = people[who.replace("/", "-")]
    now = people[f"{who}/back-1".replace("/", "-")]
    for same in ("name", "birthDate", "identifier", "gender"):
        assert now.get(same) == was.get(same)
    assert now["link"] == [
        {"other": {"reference": f"Patient/{who.replace('/', '-')}"}, "type": "seealso"}
    ]


def test_leaving_fit_brings_nobody_back(tmp_path: Path) -> None:
    w, sink, _ = world(tmp_path, by_signs=1.0, per_day_left=100.0)
    run(w, 6 * DAY)
    assert len(story(sink, "left_hospital")) > 3 and not story(sink, "came_back")
