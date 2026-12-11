# SPDX-License-Identifier: Apache-2.0
"""Responsibility apart from location, and placement outside a patient's service (part 2.5, M3).

An invented hospital: a front door, two wards of one service that each take patients of one
level, two teams each responsible for one level, wherever its patients lie."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed
from wardsim_world.harness import RunLog, occurrences, trial

from wardsim_plugins import default_registry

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


def ward(level: str, *, rule: bool = False) -> dict[str, Any]:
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
) -> Any:
    teams = [
        {"team": "ta", "service": "s2", "only_if": {"level": "high"}, "acting_before": acting},
        {"team": "tb", "service": "s2", "only_if": {"level": "low"}, "acting_before": acting},
    ]
    if take_up:
        for team in teams:
            team["take_up"] = "take"
    ward_b_staff: dict[str, Any] = {"r2": {"always": 2}}
    if rule:
        ward_b_staff["r3"] = {"day": 1}
    return bench(
        root,
        {"door": DOOR, "ward-a": ward("high"), "ward-b": ward("low", rule=rule), "team": TEAM},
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
                "qualified": {"q1": {"r3": {"day": 1}}} if rule else {},
            },
            {"id": "ta", "definition": "team", "staff": {"r3": {"always": 1}}},
            {"id": "tb", "definition": "team", "staff": {"r3": {"always": 2}}},
        ],
        [
            fixed("t", 10),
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
        behaviour=[fixed("placement-outside-after", 60, "setting")],
        per_day=20,
        seed=seed,
        services=["s1", "s2"],
        hospital_extra={"teams": teams},
        plugins=default_registry().resolve({"placement": placement}),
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
