# SPDX-License-Identifier: Apache-2.0
"""The hospital's own practice, visible, and the agent's new request (part 5, H93, H94). An
invented ward: one hidden dimension read by one reading, a score of three bands, observations
that come sooner as the score rises, a review by the ward's own team at the middle band, a call
to a responder at the top, and a look at a patient asked for from outside."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Patient

from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0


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


def shares(name: str, **table: float) -> dict[str, Any]:
    return {**number(name, 0, "share"), "value": {"dist": "table", "table": table}}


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
            {"reading": "x1", "resting": "param:x1-rest", "per_dimension": {"d1": "param:x1-w"}}
        ],
    }
}
SCORE = {
    "score": "s1",
    "source": "invented for a test",
    "parts": [
        {
            "reading": "x1",
            "bands": [{"below": 3, "points": 0}, {"below": 6, "points": 5}, {"points": 7}],
        }
    ],
}


def ward(*, assess: bool = True) -> dict[str, Any]:
    unit: dict[str, Any] = {
        "offers": ["s1", "s4", *(["s5"] if assess else [])],
        "roles": ["r1"],
        "demand": [
            {"source": "arrival", "service": "s1", "chain": "c"},
            {"source": "request", "service": "s4", "chain": "review", "here_only": True},
        ],
        "chains": [
            {"chain": "c", "steps": [{"step": "stay", "how_long": "param:stay"}]},
            {
                "chain": "review",
                "patient_comes": False,
                "steps": [
                    {"step": "review", "who": ["r1"], "how_long": "param:five", "effects": ["e1"]}
                ],
            },
        ],
        "dues": [
            {
                "due": "observe",
                "who": "r1",
                "every": "param:slow",
                "how_long": "param:ten",
                "observes": True,
                "score": "s1",
                "documents_as": "panel",
                "every_by_score": [{"at_least": 5, "every": "param:fast"}],
            }
        ],
        "calls": {
            "level": 7,
            "score": "s1",
            "service": "s3",
            "documents_as": "call",
            "review": {"level": 5, "service": "s4"},
        },
        "templates": {
            "panel": [
                {
                    "resource": "Observation",
                    "id": "obs-{case}",
                    "body": {
                        "status": "final",
                        "subject": {"reference": "Patient/{subject}"},
                        "effectiveDateTime": "{now}",
                        "valueQuantity": {"value": "{reading:x1}"},
                    },
                },
                {
                    "resource": "Observation",
                    "id": "score-{case}",
                    "body": {
                        "status": "final",
                        "subject": {"reference": "Patient/{subject}"},
                        "valueInteger": "{score}",
                    },
                },
            ],
            "call": {
                "resource": "Task",
                "id": "call-{case}",
                "body": {
                    "status": "requested",
                    "intent": "order",
                    "for": {"reference": "Patient/{subject}"},
                },
            },
        },
    }
    if assess:
        unit["demand"].append(
            {"source": "request", "service": "s5", "chain": "assess", "here_only": True}
        )
        unit["chains"].append(
            {
                "chain": "assess",
                "patient_comes": False,
                "steps": [
                    {
                        "step": "assess",
                        "who": ["r1"],
                        "how_long": "param:ten",
                        "observes": True,
                        "documents_as": "panel",
                    }
                ],
            }
        )
    return unit


RESPONDER = {
    "offers": ["s3"],
    "roles": ["r5"],
    "demand": [{"source": "request", "service": "s3", "chain": "respond"}],
    "chains": [
        {
            "chain": "respond",
            "patient_comes": False,
            "steps": [
                {
                    "step": "attend",
                    "who": ["r5"],
                    "how_long": "param:five",
                    "effects": ["e1"],
                    "documents_as": "attended",
                }
            ],
        }
    ],
    "templates": {
        "attended": {
            "resource": "Encounter",
            "id": "attended-{case}",
            "body": {"status": "finished", "subject": {"reference": "Patient/{subject}"}},
        }
    },
}


def world(
    root: Path,
    *,
    nurses: int = 4,
    chance: float = 1.0,
    per_day: float = 6,
    review: bool = True,
    closes: bool = False,
    behaviour: list[dict[str, Any]] | None = None,
    binds: dict[str, str] | None = None,
    sink: ListSink | None = None,
) -> tuple[Any, RecordView]:
    units = {"w": ward(), "rrt": RESPONDER}
    if not review:
        units["w"]["calls"].pop("review")
    if closes:
        units["w"]["calls"]["closes_as"] = "call-over"
        units["w"]["templates"]["call-over"] = {
            "resource": "Task",
            "id": "call-{case}",
            "body": {"status": "{outcome}"},
        }
    w = bench(
        root,
        units,
        [
            {"id": "w1", "definition": "w", "staff": {"r1": {"always": nurses}}},
            {"id": "rrt1", "definition": "rrt", "staff": {"r5": {"always": 2}}},
        ],
        [
            fixed("stay", 2 * 24 * 60),
            fixed("five", 5),
            fixed("ten", 10),
            fixed("slow", 6 * 60),
            fixed("fast", 30),
        ],
        services=["s1"],
        shifts={"always": {"start": "00:00", "end": "24:00"}},
        behaviour=behaviour,
        population_parameters=[
            number("size", 1.0),
            number("pace", 4.0),
            number("chance", chance, "share"),
            number("onset", 3, "hours", "clinical_duration"),
            number("x1-rest", 1.0),
            number("x1-w", 8.0),
        ],
        population_extra=CLINICAL,
        hospital_extra={"scores": [SCORE]},
        per_day=per_day,
        seed=5,
        sink=sink or ListSink(),
        plugins=default_registry().resolve(binds or {}),
    )
    install_stop(w)
    view = RecordView()
    Documenter(
        w,
        view,
        lambda s: (
            __import__("datetime").datetime(2027, 3, 1)
            + __import__("datetime").timedelta(seconds=s)
        ),
    )
    return w, view


def on_the_ward(w: Any) -> Patient:
    """Run until someone is lying on the ward, and return them."""
    while True:
        here = [p for p in w.truth.query(Patient) if p.unit == "w1" and p.status == "in_care"]
        if here:
            return sorted(here, key=lambda p: p.arrived)[0]
        run(w, w.clock.now + 10 * MIN)


def events(sink: ListSink, name: str) -> list[tuple[float, dict[str, Any]]]:
    return [
        (e.sim_time, e.payload)
        for e in sink.entries
        if isinstance(e.payload, dict) and e.payload.get("event") == name
    ]


def test_an_agent_reading_only_the_record_can_tell_the_last_panel_the_score_and_any_call(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    w, view = world(tmp_path, review=False, sink=sink)
    run(w, 1.5 * DAY)
    scores = [r for r in view.all("Observation") if r["id"].startswith("score-")]
    assert scores and any(r.get("valueInteger") == 7 for r in scores)
    calls = view.all("Task")
    assert calls, "the call is in the record as it is made"
    attended = view.all("Encounter")
    assert attended, "and so is the team's attendance"
    made = events(sink, "call_made")
    assert made and len(calls) == len(made), "one Task for each call made"


def test_the_hospitals_own_call_is_completed_in_the_record_when_it_is_answered(
    tmp_path: Path,
) -> None:
    for closes in (False, True):
        sink = ListSink()
        w, view = world(tmp_path / str(closes), review=False, closes=closes, sink=sink)
        while not events(sink, "call_made"):
            run(w, w.clock.now + 10 * MIN)
        (_, made), *_ = events(sink, "call_made")
        run(w, w.clock.now + 2 * HOUR)  # the attendance takes five minutes
        call = next(
            t
            for t in view.all("Task")
            if made["subject"].replace("/", "-") in t["for"]["reference"]
        )
        assert call["status"] == ("completed" if closes else "requested")
        assert call["intent"] == "order", "the rest of the Task is as it was"


def test_observations_come_sooner_as_the_score_rises(tmp_path: Path) -> None:
    sink = ListSink()
    w, _ = world(tmp_path, review=False, sink=sink, per_day=2)
    run(w, 1.5 * DAY)
    for subject in {p["subject"] for _, p in events(sink, "measured")}:
        times = [(t, p) for t, p in events(sink, "measured") if p["subject"] == subject]
        for (t0, p0), (t1, _) in zip(times, times[1:], strict=False):
            if p0.get("score", 0) >= 5:
                assert t1 - t0 <= 30 * MIN + 10 * MIN + 1  # half-hourly, plus the measuring
    gaps = [
        b[0] - a[0]
        for a, b in zip(events(sink, "measured"), events(sink, "measured")[1:], strict=False)
    ]
    assert gaps


def test_asked_to_look_now_a_nurse_measures_the_patient_sooner_than_the_due_would_have(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    w, view = world(tmp_path, chance=0.0, per_day=2, sink=sink)
    patient = on_the_ward(w)
    asked_at = w.clock.now
    w.request_service("s5", "patient", patient.id)
    run(w, asked_at + HOUR)
    asked = [
        t for t, p in events(sink, "measured") if p["subject"] == patient.id and p["why"] == "asked"
    ]
    assert asked and asked[0] - asked_at <= 15 * MIN  # the due would have been six-hourly
    assert any(r["id"].startswith("obs-") for r in view.all("Observation"))


def test_a_look_asked_for_writes_its_panel_once_with_its_readings(tmp_path: Path) -> None:
    """Regression (review of part 5): the measuring step wrote the panel with its readings, and
    the step's ordinary finish wrote it again without them, which replaced the first."""
    sink = ListSink()
    w, view = world(tmp_path, chance=0.0, per_day=2, sink=sink)
    patient = on_the_ward(w)
    asked_at = w.clock.now
    w.request_service("s5", "patient", patient.id)
    run(w, asked_at + HOUR)
    (at,) = [
        t for t, p in events(sink, "measured") if p["subject"] == patient.id and p["why"] == "asked"
    ]
    written = [
        p
        for t, p in events(sink, "documents")
        if t == at and p["subject"] == patient.id and p["template"] == "panel"
    ]
    assert len(written) == 1
    assert any(k.startswith("reading:") for k in written[0]), "the one writing has the readings"


def test_a_looks_set_is_reported_as_what_its_asker_produced_and_a_routine_set_is_not(
    tmp_path: Path,
) -> None:
    """WardLab request 3 (0.10.1; decision 454): a set measured because something in the record
    asked for it is reported, once in the record, as what that asker produced — the resources no
    other of the set references (the panel and the score) — for the Task to name in ``output``.
    A set nobody asked for is written as before and reported to nobody; no Observation carries
    ``basedOn`` (FHIR R4 lets it name no Task)."""
    sink = ListSink()
    w, view = world(tmp_path, chance=0.0, per_day=2, sink=sink)
    documenter = next(
        d.__self__
        for d in w.document_listeners
        if isinstance(getattr(d, "__self__", None), Documenter)
    )
    produced: list[tuple[str, list[str]]] = []
    documenter.produced_listeners.append(lambda origin, made: produced.append((origin, made)))
    patient = on_the_ward(w)
    asked_at = w.clock.now
    w.request_service("s5", "patient", patient.id, origin="Task/look-1")
    run(w, asked_at + 8 * HOUR)
    ((origin, made),) = produced
    assert origin == "Task/look-1"
    assert [m.split("/")[1].split("-")[0] for m in made] == ["obs", "score"]
    assert all(view.get(*m.split("/")) is not None for m in made), "in the record when reported"
    assert not any("basedOn" in r for r in view.all("Observation"))
    routine = [p for _, p in events(sink, "documents") if p["template"] == "panel"]
    assert len(routine) > 1, "routine sets were written too"
    assert sum("origin" in p for p in routine) == 1, "only the asked-for set carries an origin"


def test_a_look_left_undone_when_the_patient_goes_is_ended_and_says_why(tmp_path: Path) -> None:
    """WardLab request 3 (0.10.1): a look asked from the record that nobody came to before the
    patient left is ended, its request closed with the reason, so its Task can say so. Before, it
    stayed open for ever and kept the departed patient in memory."""
    from wardsim_world.entities import Case, Request

    sink = ListSink()
    w, _ = world(tmp_path, nurses=0, chance=0.0, per_day=2, sink=sink)
    patient = on_the_ward(w)
    closed: list[Request] = []
    w.request_listeners.append(closed.append)
    asked = w.request_service("s5", "patient", patient.id, origin="Task/look-2")
    run(w, w.clock.now + 4 * DAY)  # nobody to look; the patient goes home after two days
    (done,) = [r for r in closed if r.id == asked]
    assert done.outcome == "cancelled:The patient left the hospital before it was done."
    assert all(c.status == "done" for c in w.truth.query(Case, request=asked))
    assert [p["request"] for _, p in events(sink, "asked_left_behind")] == [asked]


def test_a_here_only_look_is_ended_when_the_patient_leaves_the_unit_for_another(
    tmp_path: Path,
) -> None:
    """Review of 0.10.1: work tied to where the patient lay (a ``here_only`` demand), not begun
    when they leave that unit, is ended with the reason, though they are still in hospital."""
    from wardsim_world.entities import Request

    w, _ = world(tmp_path, nurses=0, chance=0.0, per_day=2)
    patient = on_the_ward(w)
    closed: list[Request] = []
    w.request_listeners.append(closed.append)
    asked = w.request_service("s5", "patient", patient.id, origin="Task/look-3")
    run(w, w.clock.now + 1)  # the case is begun, and nobody comes
    w._set(
        w.truth.require(Patient, patient.id), unit=None
    )  # on their way to another unit, as a move sets them
    w._end_asked_left_behind(patient.id)  # what every arrival and departure calls
    (done,) = [r for r in closed if r.id == asked]
    assert done.outcome == "cancelled:The patient left the unit before it was done."


def test_a_call_for_a_team_that_comes_to_the_patient_survives_their_moving(
    tmp_path: Path,
) -> None:
    """Regression (review of 0.10.1): the left-behind rule ended every record-asked case on a
    unit other than the patient's, so a call for a team that comes to the patient (answered on
    its own unit, ``patient_comes: false``, not ``here_only``) was cancelled by any arrival of
    the patient anywhere, and they were never attended. It must stay open, and be done."""
    from wardsim_world.entities import Request

    sink = ListSink()
    w, _ = world(tmp_path, chance=0.0, per_day=2, sink=sink)
    patient = on_the_ward(w)
    w.apply_change({"change": "staff_absent", "unit": "rrt1", "role": "r5", "count": 2})
    closed: list[Request] = []
    w.request_listeners.append(closed.append)
    asked = w.request_service("s3", "patient", patient.id, origin="Task/call-1")
    run(w, w.clock.now + 1)  # the team's case is begun on its own unit, and nobody is free
    w._end_asked_left_behind(patient.id)  # what the patient's arriving in any unit calls
    assert w.truth.require(Request, asked).status != "done" and not closed
    assert not events(sink, "asked_left_behind")
    w.apply_change({"change": "staff_return", "unit": "rrt1", "role": "r5"})
    run(w, w.clock.now + HOUR)
    (done,) = [r for r in closed if r.id == asked]
    assert done.status == "done" and done.outcome is None


def mean_wait_for_dues(sink: ListSink) -> float:
    """From each observation falling due to the patient being measured for it, on average."""
    measured = [(t, p["subject"]) for t, p in events(sink, "measured") if p["why"] == "due"]
    waits = []
    for t, p in events(sink, "due"):
        later = [m for m, who in measured if who == p["subject"] and m >= t]
        if later:
            waits.append(min(later) - t)
    return sum(waits) / max(1, len(waits))


def test_asked_for_everyone_every_hour_the_ward_does_its_own_work_later(tmp_path: Path) -> None:
    quiet, quiet_sink = None, ListSink()
    quiet, _ = world(tmp_path / "q", chance=0.0, nurses=1, per_day=12, sink=quiet_sink)
    busy_sink = ListSink()
    busy, _ = world(tmp_path / "b", chance=0.0, nurses=1, per_day=12, sink=busy_sink)
    for hour in range(1, 30):
        run(quiet, hour * HOUR)
        run(busy, hour * HOUR)
        for p in busy.truth.query(Patient):
            if p.status == "in_care" and p.unit == "w1":
                busy.request_service("s5", "patient", p.id)
    # Its own observations go first (they are the more urgent), so the cost is modest, and real.
    assert mean_wait_for_dues(busy_sink) > mean_wait_for_dues(quiet_sink) + MIN


def test_a_look_refused_is_logged_and_the_record_shows_no_panel_for_it(tmp_path: Path) -> None:
    sink = ListSink()
    refuse = {
        "name": "decline-share",
        "kind": "setting",
        "keyed_by": "relation",
        "by_key": {"default": {"value": 1.0}},
        "traces_to": [],
        "confidence": "Assumed",
    }
    w, _ = world(
        tmp_path,
        chance=0.0,
        per_day=2,
        sink=sink,
        behaviour=[refuse],
        binds={"deferral": "by_rate"},
    )
    patient = on_the_ward(w)
    w.request_service("s5", "patient", patient.id)
    run(w, w.clock.now + HOUR)
    assert not [p for _, p in events(sink, "measured") if p["why"] == "asked"]
    refused = [p for _, p in events(sink, "declined") if patient.id in str(p.get("step"))]
    assert refused, [p.get("event") for _, p in events(sink, "declined")]


def test_a_look_is_offered_for_a_patient_only_by_the_unit_they_lie_in(tmp_path: Path) -> None:
    """Regression (H97): an agent's Task is answered only if some unit answers it for that
    patient; asked without the patient, a look answered only where the patient lies has no unit."""
    w, _ = world(tmp_path, chance=0.0, per_day=2)
    patient = on_the_ward(w)
    assert [u for u, _ in w._units_offering("s5", patient.id)] == ["w1"]
    assert w._units_offering("s5") == []


# ---------------------------------------------------- regressions from the second review of part 5


def test_a_review_answers_the_review_and_leaves_a_call_on_its_way() -> None:
    """Only the service called for answers a call: the ward's own review finishing does not
    clear the team's call, and the team does not clear a review."""
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as root:
        w, _ = world(Path(root), chance=0.0)
        patient = on_the_ward(w)
        w.states._store(patient, calling={"since": 0.0, "unit": "w1"}, reviewing={"unit": "w1"})
        w.practice.attended(patient.id, "s4")  # the ward's review
        clinical = w.truth.require(Patient, patient.id).clinical
        assert clinical.get("calling") and not clinical.get("reviewing")
        w.practice.attended(patient.id, "s3")  # the team
        assert not w.truth.require(Patient, patient.id).clinical.get("calling")


def test_a_score_is_written_to_the_record_as_a_whole_number(tmp_path: Path) -> None:
    w, view = world(tmp_path, chance=0.0, per_day=2)
    patient = on_the_ward(w)
    w.request_service("s5", "patient", patient.id)
    run(w, w.clock.now + HOUR)
    scores = [r["valueInteger"] for r in view.all("Observation") if "valueInteger" in r]
    assert scores and all(type(v) is int for v in scores)


# ------------------------------------------------- a concern that belongs to the shift (part 6)

NOTE = {
    "resource": "DocumentReference",
    "id": "concern-{case}",
    "body": {
        "status": "current",
        "subject": {"reference": "Patient/{subject}"},
        "description": "{phrase}",
    },
}


def concerned_ward(
    root: Path, sink: ListSink, *, otherwise: float = 1.0, **concern: Any
) -> tuple[Any, RecordView]:
    """The ward with a concern drawn once a shift, of two twelve-hour shifts."""
    unit = ward()
    unit["templates"]["concern"] = NOTE
    unit["calls"]["concern"] = {
        "per": "shift",
        "level": 0.5,
        "share": "param:worse-share",
        "otherwise": "param:other-share",
        "phrases": ["not themselves"],
        "documents_as": "concern",
        **concern,
    }
    w = bench(
        root,
        {"w": unit, "rrt": RESPONDER},
        [
            {"id": "w1", "definition": "w", "staff": {"r1": {"early": 4, "late": 4}}},
            {"id": "rrt1", "definition": "rrt", "staff": {"r5": {"always": 2}}},
        ],
        [
            fixed("stay", 3 * 24 * 60),
            fixed("five", 5),
            fixed("ten", 10),
            fixed("slow", 6 * 60),
            fixed("fast", 30),
            number("worse-share", 1.0, "share", "event_rate"),
            number("other-share", otherwise, "share", "event_rate"),
            number("none", 0.0, "share", "event_rate"),
            number("all", 1.0, "share", "event_rate"),
        ],
        services=["s1"],
        shifts={
            "early": {"start": "07:00", "end": "19:00"},
            "late": {"start": "19:00", "end": "07:00"},
            "always": {"start": "00:00", "end": "24:00"},
        },
        population_parameters=[
            number("size", 1.0),
            number("pace", 4.0),
            number("chance", 0.0, "share"),
            number("onset", 3, "hours", "clinical_duration"),
            number("x1-rest", 1.0),
            number("x1-w", 8.0),
            shares("everyone", a1=1.0),
            shares("none-of-them", b1=0.0),
        ],
        # A condition of the population's that no patient here has: the source draws none.
        population_extra={
            "clinical": {
                **CLINICAL["clinical"],
                "backgrounds": {
                    "conditions": ["b1"],
                    "age_mix": "param:everyone",
                    "class_shares": "param:everyone",
                    "within": "param:none-of-them",
                },
            }
        },
        hospital_extra={"scores": [SCORE]},
        per_day=1,
        seed=5,
        sink=sink,
        plugins=default_registry().resolve({}),
    )
    install_stop(w)
    view = RecordView()
    start = datetime(2027, 3, 1)
    Documenter(w, view, lambda s: start + timedelta(seconds=s))
    return w, view


def test_ten_looks_in_a_shift_give_no_more_concern_than_one(tmp_path: Path) -> None:
    sink = ListSink()
    w, view = concerned_ward(tmp_path, sink)
    patient = on_the_ward(w)
    for _ in range(10):
        w.request_service("s5", "patient", patient.id)
        run(w, w.clock.now + 20 * MIN)
    looks = [t for t, p in events(sink, "measured") if p["subject"] == patient.id]
    assert len(looks) >= 10
    felt = [t for t, p in events(sink, "concern") if p["subject"] == patient.id]
    shifts = {(t - 7 * HOUR) // (12 * HOUR) for t in looks}
    assert felt and len(felt) <= len(shifts), "one judgement a shift, however often looked at"
    assert len(view.all("DocumentReference")) == len(events(sink, "concern"))


def test_a_nurse_not_concerned_is_not_made_so_by_looking_again(tmp_path: Path) -> None:
    sink = ListSink()
    w, _ = concerned_ward(tmp_path, sink, otherwise=0.0)
    patient = on_the_ward(w)
    for _ in range(10):
        w.request_service("s5", "patient", patient.id)
        run(w, w.clock.now + 20 * MIN)
    assert not events(sink, "concern")


def test_a_concern_not_written_is_felt_and_leaves_nothing_in_the_record(tmp_path: Path) -> None:
    sink = ListSink()
    w, view = concerned_ward(tmp_path, sink, written="param:none")
    on_the_ward(w)
    run(w, w.clock.now + DAY)
    assert events(sink, "concern")
    assert not view.all("DocumentReference")


def test_a_concern_may_ask_for_the_wards_own_review(tmp_path: Path) -> None:
    sink = ListSink()
    w, _ = concerned_ward(tmp_path, sink, asks_review="param:all")
    on_the_ward(w)
    run(w, w.clock.now + DAY)
    assert [p for _, p in events(sink, "review_asked") if p.get("why") == "concern"]


def test_the_words_of_a_concern_need_the_background_they_speak_of(tmp_path: Path) -> None:
    sink = ListSink()
    w, view = concerned_ward(
        tmp_path,
        sink,
        about=[
            {"phrases": ["off their food"]},
            {"phrases": ["worse than their usual"], "weight": 1000, "needs_background": "b1"},
        ],
    )
    on_the_ward(w)
    run(w, w.clock.now + DAY)
    assert {r["description"] for r in view.all("DocumentReference")} == {"off their food"}
