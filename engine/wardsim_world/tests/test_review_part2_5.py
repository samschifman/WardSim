# SPDX-License-Identifier: Apache-2.0
"""The six defects found by the review of part 2.5 (CHANGES_NEEDED.md §17), each reproduced
before it was fixed."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_record.templates import render
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.entities import Booking
from wardsim_world.harness import RunLog

from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Case, Patient, Person, StepState

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0
START = datetime(2027, 3, 1, tzinfo=UTC)


def documented(world: Any) -> RecordView:
    view = RecordView()
    Documenter(world, view, lambda s: START + timedelta(seconds=s))
    return view


def setting(name: str, value: float, kind: str = "setting") -> dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": value},
        "traces_to": [],
        "confidence": "Assumed",
    }


# ----------------------------------------------- 1. what a template is given, and 5. long ids


def test_review_1_a_template_is_given_the_details_the_world_writes_it_with(tmp_path: Path) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "see",
                        "who": ["r1"],
                        "how_long": "param:t",
                        "intends": [{"intention": "later", "documents_as": "item"}],
                    }
                ],
            }
        ],
        "templates": {
            "item": {
                "resource": "Task",
                "id": "intention-{intention}",
                "body": {"status": "requested", "for": {"reference": "Patient/{subject}"}},
            }
        },
    }
    world = bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 2}}}],
        [fixed("t", 5)],
    )
    install_stop(world)
    view = documented(world)
    for n in range(3):
        world.admit("door", n)
    run(world, HOUR)
    tasks = view.all("Task")
    assert len(tasks) == 3  # one each, not one written over three times
    assert len({t["id"] for t in tasks}) == 3
    assert all(t["id"].startswith("intention-intention-p-door-") for t in tasks)


def test_review_5_a_filled_in_id_is_never_longer_than_fhir_allows() -> None:
    long_case = "case-" + "x" * 60
    [(resource, _)] = render(
        {"resource": "Encounter", "id": "response-{case}"}, {"case": long_case}
    )
    assert len(resource["id"]) <= 64
    # Two long ids stay apart.
    [(other, _)] = render(
        {"resource": "Encounter", "id": "response-{case}"}, {"case": long_case + "y"}
    )
    assert other["id"] != resource["id"] and len(other["id"]) <= 64


# ------------------------------------------------ 2. a crossing after a move between units

COURSE_POP = [
    setting("worsen", 1.0, "share"),
    {
        "name": "onset",
        "kind": "clinical_duration",
        "value": {"dist": "fixed", "value": 1, "unit": "hours"},
        "traces_to": [],
        "confidence": "Assumed",
    },
    setting("rate", 1.0, "share"),
]


def test_review_2_worsening_begun_in_a_unit_with_no_calling_rule_crosses_in_the_next(
    tmp_path: Path,
) -> None:
    front = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "wait", "how_long": "param:three"}]}],
    }
    ward = {
        "offers": ["s2"],
        "roles": ["r1"],
        "demand": [{"source": "request", "service": "s2", "chain": "stay"}],
        "chains": [{"chain": "stay", "steps": [{"step": "stay", "how_long": "param:day"}]}],
        "calls": {"level": 4.0, "service": "s3", "consequence": "param:harm"},
    }
    sink = ListSink()
    world = bench(
        tmp_path,
        {"f": front, "w": ward},
        [
            {"id": "f1", "definition": "f", "staff": {"r1": {"always": 1}}},
            {"id": "w1", "definition": "w", "staff": {"r1": {"always": 1}}},
        ],
        [
            fixed("three", 3 * 60),
            fixed("day", 24 * 60),
            fixed("respond", 30, "stand_in_time"),
            setting("harm", 0.0, "event_rate"),
        ],
        stand_ins=[{"service": "s3", "time": "param:respond"}],
        services=["s1", "s2"],
        population_parameters=COURSE_POP,
        journey_extra={
            "course": {"worsen": "param:worsen", "onset": "param:onset", "rate": "param:rate"}
        },
        sink=sink,
    )
    install_stop(world)
    subject = world.admit("door", 0)
    run(world, 8 * HOUR)
    log = RunLog.from_sink(0, sink)
    onset = log.first("worsening", subject=subject)
    assert onset is not None and onset["unit"] == "f1"  # began where no rule calls
    crossed = log.first("level_crossed", subject=subject)
    assert crossed is not None and crossed["unit"] == "w1"
    assert abs(crossed["at"] - 5 * HOUR) < 1  # onset at 1h, four levels at one an hour


# ------------------------------------------------- 3. cover passes each patient's facts once


def test_review_3_cover_passes_each_patients_facts_once_and_only_to_their_cover(
    tmp_path: Path,
) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r2"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "see", "who": ["r3"], "who_from": {"r3": "team"}, "point": "p1"},
                    {"step": "stay", "after": ["see"], "how_long": "param:day"},
                ],
            }
        ],
        "facts": [{"fact": "f", "becomes_true": "point:p1"}],
    }
    sink = ListSink()
    world = bench(
        tmp_path,
        {"u": unit, "team": {"roles": ["r3"]}},
        [
            {"id": "u1", "definition": "u", "staff": {"r2": {"always": 1}}},
            {"id": "t", "definition": "team", "staff": {"r3": {"day": 1, "night": 2}}},
        ],
        [fixed("day", 24 * 60)],
        shifts={
            "always": {"start": "00:00", "end": "24:00"},
            "day": {"start": "08:00", "end": "20:00"},
            "night": {"start": "20:00", "end": "08:00"},
        },
        hospital_extra={"teams": [{"team": "t", "service": "s1"}]},
        behaviour=[
            {
                "name": "handover-pass-share",
                "kind": "setting",
                "keyed_by": "how",
                "by_key": {"cover": {"value": 1.0}, "default": {"value": 1.0}},
                "traces_to": [],
                "confidence": "Assumed",
            }
        ],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
        sink=sink,
    )
    install_stop(world)
    run(world, 9 * HOUR)  # the day member is on
    for n in range(4):
        world.admit("door", n)
    run(world, 21 * HOUR)  # past the change to night
    log = RunLog.from_sink(0, sink)
    passed = log.events("passed_on", how="cover")
    # Four patients, one fact each: passed once each, to that patient's own cover.
    assert len(passed) == 4, [(e["subject"], e["person"]) for e in passed]
    for entry in passed:
        patient = world.truth.require(Patient, entry["subject"])
        assert entry["person"] == patient.team_member


# --------------------------------------------------- 4. the team's taking up reaches the record


def test_review_4_a_team_taking_a_patient_up_is_written_to_the_record(tmp_path: Path) -> None:
    ward = {
        "offers": ["s1"],
        "roles": ["r2"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "stay", "how_long": "param:day"}]}],
    }
    team = {
        "roles": ["r3"],
        "chains": [
            {
                "chain": "take",
                "patient_comes": False,
                "steps": [{"step": "take", "who": ["r3"], "how_long": "param:ten"}],
            }
        ],
        "templates": {
            "taken": {
                "resource": "CareTeam",
                "id": "team-{subject}",
                "body": {"status": "active", "name": "{team}"},
            }
        },
    }
    for take_up in (True, False):
        root = tmp_path / str(take_up)
        world = bench(
            root,
            {"u": ward, "team": team},
            [
                {"id": "u1", "definition": "u", "staff": {"r2": {"always": 1}}},
                {"id": "t", "definition": "team", "staff": {"r3": {"always": 1}}},
            ],
            [fixed("day", 24 * 60), fixed("ten", 10)],
            hospital_extra={
                "teams": [
                    {
                        "team": "t",
                        "service": "s1",
                        "documents_as": "taken",
                        **({"take_up": "take"} if take_up else {}),
                    }
                ]
            },
        )
        install_stop(world)
        view = documented(world)
        world.admit("door", 0)
        run(world, HOUR)
        teams = view.all("CareTeam")
        assert len(teams) == 1 and teams[0]["name"] == "t", (take_up, teams)


# ---------------------------------------------- 6. a rebooked patient's procedure, done once


def test_review_6_a_checked_in_patient_whose_slot_is_lost_is_operated_on_once(
    tmp_path: Path,
) -> None:
    theatre = {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "table", "bookable": True}],
        "demand": [
            {
                "source": "booking",
                "service": "s2",
                "chain": "op",
                "books": {
                    "place": "table",
                    "duration": "param:t",
                    "conditions": [{"fact": "ready"}],
                },
            }
        ],
        "chains": [
            {
                "chain": "op",
                "steps": [
                    {
                        "step": "operate",
                        "who": ["r2"],
                        "how_long": "param:t",
                        "not_before": "booked_start",
                    }
                ],
            }
        ],
    }
    world = bench(
        tmp_path,
        {"th": theatre},
        [{"id": "th", "definition": "th", "places": {"table": 1}, "staff": {"r2": {"always": 1}}}],
        [fixed("t", 10), fixed("front", 5, "stand_in_time")],
        services=["s2"],
        stand_ins=[{"service": "s1", "time": "param:front"}],
    )
    install_stop(world)
    booking = world.book("th", "s2", "p/door/0", 2 * HOUR)
    subject = world.admit("door", 0, booking=booking)  # checked in early, not yet prepared
    run(world, 3 * HOUR)  # the slot came at two and was lost
    patient = world.truth.require(Patient, subject)
    world._set(patient, facts={"ready": {"true": world.clock.now}})  # prepared, late
    run(world, DAY + 3 * HOUR)  # the replacement slot comes, and is kept
    operations = [c for c in world.truth.all(Case) if c.chain == "op"]
    assert len(operations) == 1, [(c.id, c.booking, c.status) for c in operations]
    assert operations[0].status == "done"
    assert [b.status for b in world.truth.all(Booking) if b.status == "lost"] == ["lost"]


# ================================ the second review of part 2.5 (CHANGES_NEEDED.md §17.7–17.10)


def caseload_ward(tmp_path: Path, sink: ListSink) -> Any:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "places": [{"kind": "nook"}],
        "caseload": [{"role": "r1", "limit": "param:limit", "places": ["nook"]}],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "admit",
                        "who": ["r1"],
                        "where": "nook",
                        "how_long": "param:t",
                        "holds": {"acquire": ["place:nook"]},
                    },
                    {"step": "stay", "after": ["admit"], "how_long": "param:hour", "point": "p1"},
                    {
                        "step": "leave",
                        "who": ["r1"],
                        "after": ["stay"],
                        "how_long": "param:t",
                        "needs_known": {"f": "r1"},
                        "holds": {"release": ["place:nook"]},
                    },
                ],
            }
        ],
        "facts": [{"fact": "f", "becomes_true": "point:p1", "known_by_present": False}],
    }
    return bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "places": {"nook": 2}, "staff": {"r1": {"always": 2}}}],
        [
            fixed("t", 5),
            fixed("hour", 60),
            {
                "name": "limit",
                "kind": "staffing_limit",
                "value": {"dist": "fixed", "value": 1},
                "traces_to": [],
                "confidence": "Assumed",
            },
        ],
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
        sink=sink,
    )


def test_review_7_a_recorded_fact_known_to_someone_who_may_not_act_is_read_by_who_may(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    world = caseload_ward(tmp_path, sink)
    install_stop(world)
    subject = world.admit("door", 0)
    run(world, 30 * MIN)
    case = world.truth.require(Case, f"case/{subject}/1")
    carer = case.carers["r1"]
    other = next(p for p in world.truth.all(Person) if p.id != carer)
    # The nurse who is not responsible for the patient knows already; the one who is does not.
    world._set(other, knows=(f"{subject}|f",))
    run(world, 3 * HOUR)
    leave = world.truth.require(StepState, f"case/{subject}/1/leave")
    # Recorded at once when it became true at 65 minutes; read by the patient's nurse in 15.
    assert leave.started is not None and abs(leave.started - (65 + 15) * MIN) < 1, leave.started
    assert carer in leave.workers


def test_review_8_taking_over_part_way_passes_only_that_patients_facts(tmp_path: Path) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "act", "who": ["r1"], "how_long": "param:hour"},
                    {"step": "stay", "after": ["act"], "how_long": "param:day"},
                ],
            }
        ],
        "facts": [{"fact": "f", "becomes_true": "point:p1"}],
    }
    world = bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 2}}}],
        [fixed("hour", 60), fixed("day", 24 * 60)],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
    )
    install_stop(world)
    first, second = world.admit("door", 0), world.admit("door", 1)
    run(world, 10 * MIN)
    act = world.truth.require(StepState, f"case/{first}/1/act")
    giver = act.workers[0]
    taker = next(p.id for p in world.truth.all(Person) if p.id != giver)
    world._set(world.truth.require(Person, giver), knows=(f"{first}|f", f"{second}|g"))
    world._set(act, declined_by=(giver,))
    assert world.interrupt(act.id)
    run(world, 3 * HOUR)
    knows = world.truth.require(Person, taker).knows
    assert f"{first}|f" in knows and f"{second}|g" not in knows, knows


def test_review_9_a_reference_to_a_shortened_id_is_shortened_the_same_way() -> None:
    long_case = "case-" + "x" * 70
    template = [
        {"resource": "Encounter", "id": "{case}", "body": {"status": "finished"}},
        {
            "resource": "Procedure",
            "id": "op-{case}",
            "body": {
                "encounter": {"reference": "Encounter/{case}"},
                "subject": {"reference": "Patient/short"},
            },
        },
    ]
    (encounter, _), (procedure, _) = render(template, {"case": long_case})
    assert len(encounter["id"]) <= 64 and len(procedure["id"]) <= 64
    assert procedure["encounter"]["reference"] == f"Encounter/{encounter['id']}"
    assert procedure["subject"]["reference"] == "Patient/short"


# ================================= the third review of part 2.5 (CHANGES_NEEDED.md §17.11–17.12)


def test_review_10_a_step_needing_two_facts_is_not_held_by_two_people_knowing_one_each(
    tmp_path: Path,
) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "find", "how_long": "param:five", "point": "p1"},
                    {
                        "step": "go",
                        "who": ["r1"],
                        "after": ["find"],
                        "how_long": "param:five",
                        "needs_known": {"a": "r1", "b": "r1"},
                    },
                ],
            }
        ],
        "facts": [
            {"fact": "a", "becomes_true": "point:p1", "known_by_present": False},
            {"fact": "b", "becomes_true": "point:p1", "known_by_present": False},
        ],
    }
    world = bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 2}}}],
        [fixed("five", 5)],
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
    )
    install_stop(world)
    subject = world.admit("door", 0)
    one, two = sorted(world.truth.all(Person), key=lambda p: p.id)
    world._set(one, knows=(f"{subject}|a",))
    world._set(two, knows=(f"{subject}|b",))
    run(world, DAY)
    go = world.truth.require(StepState, f"case/{subject}/1/go")
    # Recorded at once at five minutes; whoever does it reads what they lack, fifteen minutes on.
    assert go.started is not None and abs(go.started - 20 * MIN) < 1, go.started


def test_review_11_a_booked_clinician_must_know_what_the_step_needs(tmp_path: Path) -> None:
    clinic = {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "room", "bookable": True}],
        "demand": [
            {
                "source": "booking",
                "service": "s2",
                "chain": "see",
                "books": {"place": "room", "people": ["r2"], "duration": "param:five"},
            }
        ],
        "chains": [
            {
                "chain": "see",
                "steps": [
                    {"step": "check", "who": ["r2"], "how_long": "param:five", "point": "p1"},
                    {
                        "step": "treat",
                        "who": ["r2"],
                        "who_binding": {"r2": "booked"},
                        "after": ["check"],
                        "how_long": "param:five",
                        "needs_known": {"result": "r2"},
                    },
                ],
            }
        ],
        "facts": [{"fact": "result", "becomes_true": "point:p1"}],
    }
    world = bench(
        tmp_path,
        {"c": clinic},
        [{"id": "c1", "definition": "c", "places": {"room": 1}, "staff": {"r2": {"always": 2}}}],
        [fixed("five", 5), fixed("front", 5, "stand_in_time")],
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        services=["s2"],
        stand_ins=[{"service": "s1", "time": "param:front"}],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
    )
    install_stop(world)
    people = sorted(p.id for p in world.truth.all(Person))
    booked = people[1]  # not the one who checks: the first free by id does that
    booking = world.book("c1", "s2", "p/door/0", 0.0, people={"r2": booked})
    subject = world.admit("door", 0, booking=booking)
    run(world, 2 * HOUR)
    check = world.truth.require(StepState, f"case/{subject}/1/check")
    treat = world.truth.require(StepState, f"case/{subject}/1/treat")
    assert check.workers == (people[0],)
    assert treat.workers == (booked,)
    # The booked clinician learned the result by reading it before treating.
    assert f"{subject}|result" in world.truth.require(Person, booked).knows
    assert treat.started is not None and treat.started >= (check.finished or 0) + 15 * MIN - 1


# ================================= the fourth review of part 2.5 (CHANGES_NEEDED.md §17.13)


def test_review_12_a_booked_clinician_off_shift_neither_reads_nor_starts_until_back(
    tmp_path: Path,
) -> None:
    clinic = {
        "offers": ["s2"],
        "roles": ["r2"],
        "places": [{"kind": "room", "bookable": True}],
        "demand": [
            {
                "source": "booking",
                "service": "s2",
                "chain": "see",
                "books": {"place": "room", "people": ["r2"], "duration": "param:five"},
            }
        ],
        "chains": [
            {
                "chain": "see",
                "steps": [
                    # Checked by anyone of the role; treated by the one booked.
                    {"step": "check", "who": ["r2"], "how_long": "param:five", "point": "p1"},
                    {
                        "step": "treat",
                        "who": ["r2"],
                        "who_binding": {"r2": "booked"},
                        "after": ["check"],
                        "how_long": "param:five",
                        "needs_known": {"result": "r2"},
                    },
                ],
            }
        ],
        "facts": [{"fact": "result", "becomes_true": "point:p1", "known_by_present": False}],
    }
    sink = ListSink()
    world = bench(
        tmp_path,
        {"c": clinic},
        [
            {
                "id": "c1",
                "definition": "c",
                "places": {"room": 1},
                "staff": {"r2": {"day": 1, "always": 1}},
            }
        ],
        [fixed("five", 5), fixed("front", 5, "stand_in_time")],
        shifts={
            "always": {"start": "00:00", "end": "24:00"},
            "day": {"start": "08:00", "end": "20:00"},
        },
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        services=["s2"],
        stand_ins=[{"service": "s1", "time": "param:front"}],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
        sink=sink,
    )
    install_stop(world)
    booked = "c1/r2/day-1"
    start = 19 * HOUR + 58 * MIN  # two minutes before the booked clinician's shift ends
    booking = world.book("c1", "s2", "p/door/0", start, people={"r2": booked})
    run(world, start - MIN)
    subject = world.admit("door", 0, booking=booking)
    run(world, 2 * DAY)
    check = world.truth.require(StepState, f"case/{subject}/1/check")
    treat = world.truth.require(StepState, f"case/{subject}/1/treat")
    assert check.finished is not None and check.finished > 20 * HOUR  # after their shift
    # Back at eight the next morning; they read the result (fifteen minutes), then treat.
    assert treat.workers == (booked,)
    assert treat.started is not None and abs(treat.started - (DAY + 8 * HOUR + 15 * MIN)) < 1, (
        treat.started
    )
    log = RunLog.from_sink(0, sink)
    read = log.first("came_to_know", person=booked, subject=subject)
    assert read is not None and read["at"] >= DAY + 8 * HOUR, read  # not read from home
    assert log.first("waiting_for", why="booked_off_shift", subject=subject) is not None


# ------------------- 14. the record's team follows cover and ends with the team (§17.14)


def test_review_14_the_recorded_team_names_who_covers_and_ends_when_released(
    tmp_path: Path,
) -> None:
    ward = {
        "offers": ["s1"],
        "roles": ["r2"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": [{"step": "stay", "how_long": "param:day"}]}],
    }
    templates = {
        "taken": {
            "resource": "CareTeam",
            "id": "team-{subject}",
            "replace": True,
            "body": {
                "status": "active",
                "period": {"start": "{now}"},
                "participant": [{"member": {"reference": "Practitioner/{author}"}}],
            },
        },
        "covered": {
            "resource": "CareTeam",
            "id": "team-{subject}",
            "body": {"participant": [{"member": {"reference": "Practitioner/{author}"}}]},
        },
        "released": {
            "resource": "CareTeam",
            "id": "team-{subject}",
            "body": {"status": "inactive", "period": {"end": "{now}"}},
        },
    }
    world = bench(
        tmp_path,
        {"u": ward, "team": {"roles": ["r3"], "templates": templates}},
        [
            {"id": "u1", "definition": "u", "staff": {"r2": {"always": 1}}},
            {"id": "t", "definition": "team", "staff": {"r3": {"day": 1, "night": 1}}},
        ],
        [fixed("day", 20 * 60)],
        shifts={
            "always": {"start": "00:00", "end": "24:00"},
            "day": {"start": "08:00", "end": "20:00"},
            "night": {"start": "20:00", "end": "08:00"},
        },
        hospital_extra={
            "teams": [
                {
                    "team": "t",
                    "service": "s1",
                    "documents_as": "taken",
                    "documents_cover_as": "covered",
                    "documents_release_as": "released",
                }
            ]
        },
    )
    install_stop(world)
    view = documented(world)
    run(world, 9 * HOUR)  # the day member is on
    world.admit("door", 0)
    run(world, 11 * HOUR)
    patient = world.truth.require(Patient, next(iter(p.id for p in world.truth.query(Patient))))
    day_member = patient.team_member
    (team,) = view.all("CareTeam")
    assert team["participant"][0]["member"]["reference"].endswith(str(day_member).split("/")[-1])
    run(world, 21 * HOUR)  # past the change to night: cover has them
    patient = world.truth.require(Patient, patient.id)
    assert patient.team_member != day_member
    (team,) = view.all("CareTeam")
    member = team["participant"][0]["member"]["reference"]
    assert member.endswith(str(patient.team_member).split("/")[-1]), member
    assert team["status"] == "active"
    run(world, 33 * HOUR)  # the stay ends and the patient leaves: the team lets them go
    (team,) = view.all("CareTeam")
    assert team["status"] == "inactive", team
    assert team["period"]["start"] < team["period"]["end"]
