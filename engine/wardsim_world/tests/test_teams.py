# SPDX-License-Identifier: Apache-2.0
"""Responsibility apart from location, and placement outside a patient's service (part 2.5, M3).

An invented hospital: a front door, two wards of one service that each take patients of one
level, two teams each responsible for one level, wherever its patients lie."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.harness import RunLog, occurrences, trial

from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Patient

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0

DOOR = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "arrive"}],
    "chains": [
        {
            "chain": "arrive",
            "steps": [
                {
                    "step": "decide",
                    "who": ["r1"],
                    "how_long": "param:t",
                    "reserves": {"service": "s2", "kind": "bed"},
                }
            ],
        }
    ],
}


def ward(
    level: str, *, rule: bool = False, ordering: str = "first_come", hours: bool = False
) -> dict[str, Any]:
    steps: list[dict[str, Any]] = [
        {
            "step": "admit",
            "who": ["r2"],
            "where": "bed",
            "how_long": "param:t",
            "holds": {"acquire": ["place:bed"]},
            "point": "p1",
        },
        {"step": "review", "who": ["r3"], "who_from": {"r3": "team"}, "after": ["admit"]},
        {"step": "stay", "after": ["review"], "how_long": "param:stay"},
        {
            "step": "leave",
            "who": ["r3"],
            "who_from": {"r3": "team"},
            "after": ["stay"],
            "how_long": "param:t",
            "holds": {"release": ["place:bed"]},
        },
    ]
    roles = ["r2"]
    if hours:
        steps[-1]["when_allowed"] = "param:open"
    if rule:
        # This unit's own rule: a sign-off by someone holding q1, which a team may give if it
        # holds q1 — otherwise one of this unit's own.
        steps.insert(
            3,
            {
                "step": "sign",
                "who": ["r3"],
                "who_from": {"r3": "team_or_unit"},
                "requires": {"r3": ["q1"]},
                "after": ["stay"],
                "how_long": "param:t",
                "point": "p2",
            },
        )
        steps[-1]["after"] = ["sign"]
        roles.append("r3")
    return {
        "offers": ["s2"],
        "ordering": ordering,
        "roles": roles,
        "places": [{"kind": "bed"}],
        "demand": [
            {"source": "request", "service": "s2", "chain": "stay", "only_if": {"level": level}}
        ],
        "chains": [{"chain": "stay", "steps": steps}],
    }


TEAM = {
    "roles": ["r3"],
    "chains": [
        {
            "chain": "take",
            "steps": [{"step": "take-up", "who": ["r3"], "how_long": "param:takeup"}],
        }
    ],
}


def hospital(
    root: Path,
    seed: int = 1,
    *,
    placement: str = "default",
    acting: str = "team",
    take_up: bool = False,
    rule: bool = False,
    beds_a: int = 1,
    sink: ListSink | None = None,
    ordering: str = "first_come",
    deferral: str = "default",
    host_staff: int = 1,
    hours: bool = False,
    goes_only_to_begin: bool = False,
    behaviour: list[dict[str, Any]] | None = None,
) -> Any:
    teams: list[dict[str, Any]] = [
        {"team": "ta", "service": "s2", "only_if": {"level": "high"}, "acting_before": acting},
        {"team": "tb", "service": "s2", "only_if": {"level": "low"}, "acting_before": acting},
    ]
    for team in teams:
        team["goes_only_to_begin"] = goes_only_to_begin
    if take_up:
        for team in teams:
            team["take_up"] = "take"
    ward_b_staff: dict[str, Any] = {"r2": {"always": 2}}
    if rule:
        ward_b_staff["r3"] = {"day": host_staff}
    return bench(
        root,
        {
            "door": DOOR,
            "ward-a": ward("high", hours=hours),
            "ward-b": ward("low", rule=rule, ordering=ordering, hours=hours),
            "team": TEAM,
        },
        [
            {"id": "u0", "definition": "door", "staff": {"r1": {"always": 2}}},
            {
                "id": "wa",
                "definition": "ward-a",
                "places": {"bed": beds_a},
                "staff": {"r2": {"always": 1}},
            },
            {
                "id": "wb",
                "definition": "ward-b",
                "places": {"bed": 6},
                "staff": ward_b_staff,
                "qualified": {"q1": {"r3": {"day": host_staff}}} if rule else {},
            },
            {"id": "ta", "definition": "team", "staff": {"r3": {"always": 1}}},
            {"id": "tb", "definition": "team", "staff": {"r3": {"always": 2}}},
        ],
        [
            fixed("t", 10),
            {
                **fixed("open", 0, "hours"),
                "value": {"dist": "hours", "start": "12:00", "end": "13:00"},
            },
            fixed("stay", 8 * 60),
            fixed("takeup", 3 * 60),
            fixed("far", 30, "travel_time"),
            fixed("near", 1, "travel_time"),
        ],
        shifts={
            "always": {"start": "00:00", "end": "24:00"},
            "day": {"start": "09:00", "end": "13:00"},
        },
        travel={
            "default": "param:far",
            "between": {"ta|wa": "param:near", "tb|wb": "param:near", "u0|wa": "param:near"},
        },
        behaviour=[fixed("placement-outside-after", 60, "setting"), *(behaviour or [])],
        per_day=20,
        seed=seed,
        services=["s1", "s2"],
        hospital_extra={"teams": teams},
        plugins=default_registry().resolve({"placement": placement, "deferral": deferral}),
        sink=sink,
    )


def logs(tmp_path: Path, seeds: range = range(5), **kw: Any) -> list[RunLog]:
    def build(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        return hospital(root, seed, sink=sink, **kw), sink

    return trial(build, seeds=seeds, until=3 * DAY, root=tmp_path)


def review_delays(runs: list[RunLog]) -> tuple[list[float], list[float]]:
    """Minutes from the admitting step's end to the team's review starting, for patients placed
    outside their service and for the rest — read from the log alone."""
    outside, home = [], []
    for log in runs:
        placed = {e["subject"] for e in log.events("placed_outside_service")}
        admitted = {e["subject"]: e["at"] for e in log.events("point", point="p1")}
        for entry in log.entries:
            after = entry.get("after") if entry.get("entityKind") == "step" else None
            if not after or not after["id"].endswith("/review") or after["status"] != "in_progress":
                continue
            before = entry.get("before") or {}
            if before.get("status") == "in_progress":
                continue
            subject = after["case"].split("/")[1] + "/" + "/".join(after["case"].split("/")[2:4])
            if subject not in admitted:
                continue
            delay = (entry["at"] - admitted[subject]) / MIN
            (outside if subject in placed else home).append(delay)
    return outside, home


def test_with_placement_never_no_patient_lies_outside_their_service(tmp_path: Path) -> None:
    runs = logs(tmp_path, range(2))
    assert not occurrences(runs, "placed_outside_service").occurred
    # Every patient of the team for the first level took a place on that level's ward only.
    for log in runs:
        for entry in log.events("place_reserved"):
            assert entry["unit"] in ("wa", "wb")
        assigned = {e["subject"]: e["team"] for e in log.events("team_assigned")}
        for entry in log.events("place_reserved"):
            assert (assigned.get(entry["subject"]) == "ta") == (entry["unit"] == "wa") or (
                entry["subject"] not in assigned
            )


def test_after_a_wait_patients_are_placed_outside_and_their_team_comes_to_them_later(
    tmp_path: Path,
) -> None:
    runs = logs(tmp_path, placement="after_wait")
    placed = occurrences(runs, "placed_outside_service")
    assert placed.runs_with == 5, placed.per_run
    # Placed in the other level's ward, and still their own team's.
    assert all((e["unit"], e["team"]) in (("wb", "ta"), ("wa", "tb")) for e in placed.examples)
    assert "no place on a unit of its service after" in placed.examples[0]["cause"]
    # Their team travels to them, from the far ward.
    travel = occurrences(runs, "team_travel", to_unit="wb", person=lambda p: p.startswith("ta/"))
    assert travel.runs_with == 5
    # And their team's step starts later than for patients on their own ward.
    outside, home = review_delays(runs)
    assert outside and home
    mean_out, mean_home = sum(outside) / len(outside), sum(home) / len(home)
    assert mean_out > mean_home + 3, (mean_out, mean_home)


def test_a_host_unit_rule_the_team_cannot_meet_waits_for_the_host_unit_and_says_so(
    tmp_path: Path,
) -> None:
    with_rule = logs(tmp_path / "rule", range(3), placement="after_wait", rule=True)
    waits = occurrences(with_rule, "waiting_for", why="qualification_outside_team")
    assert waits.runs_with == 3
    example = waits.examples[0]
    # The team of whoever lies there, home or not: neither team holds q1.
    assert example["role"] == "r3" and example["needs"] == ["q1"]
    assert example["team"] in ("ta", "tb")
    # The sign-off is done by the host unit's own clinician, never by the team.
    for log in with_rule:
        for entry in log.entries:
            after = entry.get("after") if entry.get("entityKind") == "step" else None
            if after and after["id"].endswith("/sign") and after["status"] == "in_progress":
                assert all(w.startswith("wb/") for w in after["workers"])
    # Without the rule, nothing waits for it.
    without = logs(tmp_path / "plain", range(3), placement="after_wait")
    assert not occurrences(without, "waiting_for", why="qualification_outside_team").occurred


def test_with_nobody_acting_until_taken_up_the_teams_steps_wait_and_the_log_says_so(
    tmp_path: Path,
) -> None:
    nobody = logs(tmp_path / "nobody", range(2), take_up=True, acting="nobody")
    waits = occurrences(nobody, "waiting_for", why="no_acting_owner")
    assert waits.runs_with == 2 and waits.examples[0]["role"] == "r3"
    taken = occurrences(nobody, "taken_up")
    assert taken.occurred and all(e["waited"] >= 3 * HOUR - 1 for e in taken.examples)
    # Reviews start only once the patient has been taken up.
    for log in nobody:
        taken_at = {e["subject"]: e["at"] for e in log.events("taken_up")}
        for entry in log.entries:
            after = entry.get("after") if entry.get("entityKind") == "step" else None
            if after and after["id"].endswith("/review") and after["status"] == "in_progress":
                subject = "/".join(after["case"].split("/")[1:4])
                assert subject in taken_at and entry["at"] >= taken_at[subject]
    # With the team acting from the start, nothing waits for an owner.
    acting = logs(tmp_path / "team", range(2), take_up=True, acting="team")
    assert not occurrences(acting, "waiting_for", why="no_acting_owner").occurred


def test_the_placement_rules_answer_by_their_contract() -> None:
    from wardsim_plugins.interfaces import PlacementOption, PlacementView
    from wardsim_world.parameters import Parameters

    registry = default_registry()
    view = PlacementView(
        "x", "s2", 30 * MIN, ("wa",), (PlacementOption("wb", 2), PlacementOption("wc", 5))
    )
    assert registry.create("placement").place(view).unit is None
    after = registry.create("placement", "after_wait")
    from wardsim_content.schema import Parameter

    wait = Parameter.model_validate(fixed("placement-outside-after", 60, "setting"))
    order = Parameter.model_validate(
        {
            "name": "placement-outside-order",
            "kind": "setting",
            "keyed_by": "unit",
            "by_key": {"wb": {"value": 1}, "wc": {"value": 2}},
            "traces_to": [],
            "confidence": "Assumed",
        }
    )
    params = Parameters({p.name: p for p in (wait, order)}, None)  # type: ignore[arg-type]
    after.configure(params)
    early = after.place(view)
    assert early.unit is None and early.ask_again_in == 30 * MIN
    late = after.place(PlacementView("x", "s2", 61 * MIN, ("wa",), view.outside))
    assert late.unit == "wc" and late.cause  # most places free
    preference = registry.create("placement", "preference")
    preference.configure(params)
    assert preference.place(PlacementView("x", "s2", 61 * MIN, ("wa",), view.outside)).unit == "wb"


# ================================================================== whose work comes first (M4)


def step_runs(log: RunLog, name: str) -> dict[str, dict[str, Any]]:
    """For each subject, the step called ``name`` as it was when it started: from the log."""
    found: dict[str, dict[str, Any]] = {}
    for entry in log.entries:
        after = entry.get("after") if entry.get("entityKind") == "step" else None
        if not after or not after["id"].endswith(f"/{name}") or after["status"] != "in_progress":
            continue
        subject = "/".join(after["case"].split("/")[1:4])
        found.setdefault(subject, {**after, "at": entry["at"]})
    return found


def sign_waits(runs: list[RunLog]) -> tuple[list[float], list[float]]:
    """Hours from a patient's sign-off becoming ready to its start: outside, and at home."""
    outside, home = [], []
    for log in runs:
        placed = {e["subject"] for e in log.events("placed_outside_service")}
        for subject, step in step_runs(log, "sign").items():
            wait = (step["at"] - step["ready_since"]) / HOUR
            (outside if subject in placed else home).append(wait)
    return outside, home


def test_own_patients_first_puts_the_outside_patients_sign_off_after_the_hosts_own(
    tmp_path: Path,
) -> None:
    kw: dict[str, Any] = {"placement": "after_wait", "rule": True}
    plain = logs(tmp_path / "first", range(5), **kw)
    own = logs(tmp_path / "own", range(5), ordering="own_first", **kw)
    out_plain, home_plain = sign_waits(plain)
    out_own, home_own = sign_waits(own)
    gap_plain = sum(out_plain) / len(out_plain) - sum(home_plain) / len(home_plain)
    gap_own = sum(out_own) / len(out_own) - sum(home_own) / len(home_own)
    # With own patients first the outside patients wait longer, relative to the host's own, than
    # first come first served makes them.
    assert gap_own > gap_plain + 0.25, (gap_own, gap_plain)


def test_declined_work_is_logged_with_who_and_why_and_goes_to_someone_else_or_waits(
    tmp_path: Path,
) -> None:
    decline = {
        "name": "decline-share",
        "kind": "setting",
        "keyed_by": "relation",
        "by_key": {"other": {"value": 0.5}, "default": {"value": 0.0}},
        "traces_to": [],
        "confidence": "Assumed",
    }
    runs = logs(
        tmp_path,
        range(3),
        placement="after_wait",
        rule=True,
        deferral="by_rate",
        host_staff=2,
        behaviour=[decline],
    )
    declined = occurrences(runs, "declined")
    assert declined.runs_with == 3
    example = declined.examples[0]
    assert example["person"].startswith("wb/") and example["reason"] == "declined: other"
    assert example["asker"] is None or isinstance(example["asker"], str)
    # Declined by one, then done by the other host clinician or still waiting at the end.
    taken_by_another = 0
    for log in runs:
        started = {s["id"]: s for s in step_runs(log, "sign").values()}
        for entry in log.events("declined"):
            done = started.get(entry["step"])
            if done is not None:
                assert entry["person"] not in done["workers"]
                taken_by_another += 1
    assert taken_by_another > 0


FRONT = {
    "offers": ["s1"],
    "roles": ["r1"],
    "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
    "chains": [
        {
            "chain": "c",
            "steps": [
                {"step": "ask", "asks_for": [{"service": "s3"}]},
                {"step": "wait", "after": ["ask"], "waits_for": "s3"},
            ],
        }
    ],
}
LAB = {
    "offers": ["s3"],
    "roles": ["r5"],
    "ordering": "source_order",
    "demand": [{"source": "request", "service": "s3", "chain": "test"}],
    "chains": [
        {
            "chain": "test",
            "patient_comes": False,
            "steps": [{"step": "run", "who": ["r5"], "how_long": "param:t"}],
        }
    ],
}
ORDER = {
    "name": "source-order",
    "kind": "setting",
    "keyed_by": "unit",
    "by_key": {"fa": {"value": 1}, "fb": {"value": 2}},
    "traces_to": [],
    "confidence": "Assumed",
}


def lab_waits(tmp_path: Path, per_day: float) -> dict[str, float]:
    def build(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        world = bench(
            root,
            {"front": FRONT, "lab": LAB},
            [
                {"id": "fa", "definition": "front", "staff": {"r1": {"always": 1}}},
                {"id": "fb", "definition": "front", "staff": {"r1": {"always": 1}}},
                {"id": "lab", "definition": "lab", "staff": {"r5": {"always": 1}}},
            ],
            [fixed("t", 10)],
            behaviour=[ORDER],
            per_day=per_day,
            seed=seed,
            sink=sink,
        )
        return world, sink

    runs = trial(build, seeds=range(3), until=2 * DAY, root=tmp_path)
    waits: dict[str, list[float]] = {"fa": [], "fb": []}
    for log in runs:
        asked_by: dict[str, str] = {}
        for entry in log.entries:
            after = entry.get("after") if entry.get("entityKind") == "request" else None
            if after and after.get("case") and after.get("from_unit"):
                asked_by[after["case"]] = after["from_unit"]
        for step in step_runs(log, "run").values():
            unit = asked_by.get(step["case"])
            if unit in waits:
                waits[unit].append((step["at"] - step["ready_since"]) / MIN)
    return {u: sum(w) / len(w) for u, w in waits.items() if w}


def test_a_service_unit_preferring_one_source_lets_the_others_waits_grow_under_load(
    tmp_path: Path,
) -> None:
    busy = lab_waits(tmp_path / "busy", per_day=130)
    idle = lab_waits(tmp_path / "idle", per_day=10)
    assert busy["fb"] > busy["fa"] * 2 and busy["fb"] > 30, busy
    assert idle["fb"] < 10 and idle["fa"] < 10, idle


def test_a_look_asked_for_now_or_earlier_is_made_just_after_now(tmp_path: Path) -> None:
    """CHANGES_NEEDED 18.9: a placement rule's "ask again in" smaller than the clock's resolution
    at that hour (day 24: 2.1 million seconds) gave a look at the very moment it was asked from,
    which found the same and asked again, forever. A look is always strictly after now."""
    import math

    from wardsim_world.bench import install_stop, run
    from wardsim_world.world import E_LOOK

    world = hospital(tmp_path, 0, placement="after_wait")
    install_stop(world)
    run(world, 2 * 3600.0)
    now = world.clock.now
    tiny = now + math.ulp(now) / 4  # absorbed: the same float as now
    assert tiny == now
    for at in (tiny, now - 5.0):
        world._look_at("wa", at)
    looks = [e for e in world.clock.pending_events() if e.kind == E_LOOK]
    assert looks and all(e.time > now for e in looks)
    run(world, now + 60.0)  # and time moves on
    assert world.clock.now > now


START = datetime(2027, 3, 1, tzinfo=UTC)


def documented(world: Any) -> RecordView:
    view = RecordView()
    Documenter(world, view, lambda s: START + timedelta(seconds=s))
    return view


def test_a_team_that_goes_only_to_work_it_can_begin_does_not_walk_to_a_step_whose_hours_are_shut(
    tmp_path: Path,
) -> None:
    """Regression (part 6): a team's doctors walked back and forth between units all night to
    steps that could not begin before morning, and what could begin waited for them."""
    set_off = {}
    for only in (False, True):
        (log,) = logs(
            tmp_path / str(only),
            range(1),
            hours=True,
            goes_only_to_begin=only,
            placement="after_wait",
        )
        assert log.events("departed"), "the step begins once its hours open"
        set_off[only] = [
            12 * HOUR <= e["at"] % DAY < 13 * HOUR
            for e in log.events("team_travel")
            if e["step"].endswith("/leave")
        ]
    assert not all(set_off[False])  # without it they set off with the hours shut
    assert set_off[True] and all(set_off[True])


def test_a_team_taking_a_patient_up_is_written_to_the_record(tmp_path: Path) -> None:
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


def test_the_recorded_team_names_who_covers_and_ends_when_released(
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
