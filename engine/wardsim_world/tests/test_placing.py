# SPDX-License-Identifier: Apache-2.0
"""Finding someone a place, keeping it, and moving them to it (part 6, stage C). Two invented
units give the same stay, a third gives another; an office finds the places; a fourth sees people
for a while and sends them back."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed, install_stop
from wardsim_world.bench import run as run_until
from wardsim_world.entities import Case, Patient, Person, Place, Request
from wardsim_world.world import World

from wardsim_plugins import default_registry

MIN, HOUR = 60.0, 3600.0
STAY, FIND, FRONT, NAME, KEEP, FIRST, MOVE, AWAY = (f"s{n}" for n in range(1, 9))

ASKED = "asked_first_then_source"


def office(moves: dict[str, Any] | None = None, **reserves: Any) -> dict[str, Any]:
    def act(chain: str, **placing: Any) -> dict[str, Any]:
        step = {"step": chain, "who": ["r2"], "how_long": "param:two", "placing": placing}
        return {"chain": chain, "patient_comes": False, "steps": [step]}

    wanted = {"service": STAY, "kind": "slot", "state": "clean", **reserves}
    find = {"step": "find", "who": ["r2"], "how_long": "param:ten", "reserves": wanted}
    again = {"step": "find", "who": ["r2"], "how_long": "param:ten", "reserves": wanted}
    go = {
        "step": "go",
        "after": ["find"],
        "who": ["r2"],
        "how_long": "param:ten",
        "moves": moves or {"leaves": "dirty"},
    }
    return {
        "offers": [FIND, NAME, KEEP, FIRST, MOVE],
        "roles": ["r2"],
        "ordering": ASKED,
        "demand": [
            {"source": "request", "service": service, "chain": chain}
            for service, chain in (
                (FIND, "find"),
                (NAME, "name"),
                (KEEP, "keep"),
                (FIRST, "first"),
                (MOVE, "move"),
            )
        ],
        "chains": [
            {"chain": "find", "patient_comes": False, "steps": [find]},
            {"chain": "move", "patient_comes": False, "steps": [again, go]},
            act("name", act="names", services=[FIND, MOVE], longest="param:hours-4"),
            act("keep", act="keeps", services=[FIND, MOVE], longest="param:hours-4"),
            act("first", act="first", services=[FIND, MOVE]),
        ],
    }


def stay(service: str = STAY, minutes: str = "param:long", **demand: Any) -> dict[str, Any]:
    return {
        "offers": [service],
        "roles": ["r1"],
        "places": [{"kind": "slot", "states": ["clean", "dirty"]}],
        "demand": [{"source": "request", "service": service, "chain": "live", **demand}],
        "chains": [
            {
                "chain": "live",
                "steps": [
                    {
                        "step": "in",
                        "who": ["r1"],
                        "where": {"kind": "slot", "state": "clean"},
                        "how_long": "param:ten",
                        "holds": {"acquire": ["place:slot"]},
                    },
                    {"step": "rest", "after": ["in"], "how_long": minutes},
                    {
                        "step": "out",
                        "after": ["rest"],
                        "who": ["r1"],
                        "how_long": "param:ten",
                        "sets": [{"place": "slot", "state": "dirty"}],
                        "holds": {"release": ["place:slot"]},
                    },
                ],
            }
        ],
    }


FRONT_DOOR = {
    "offers": [FRONT],
    "roles": ["r3"],
    "demand": [{"source": "arrival", "service": FRONT, "chain": "wait"}],
    "chains": [{"chain": "wait", "steps": [{"step": "wait", "how_long": "param:long"}]}],
}


def world(
    root: Path,
    *,
    slots: int = 1,
    office_extra: dict[str, Any] | None = None,
    office_moves: dict[str, Any] | None = None,
    a: dict[str, Any] | None = None,
    away: dict[str, Any] | None = None,
    plugins: dict[str, str] | None = None,
    parameters: list[dict[str, Any]] | None = None,
) -> tuple[World, ListSink]:
    sink = ListSink()
    units: dict[str, Any] = {
        "front": FRONT_DOOR,
        "office": office(office_moves, **(office_extra or {})),
        "home": a or stay(),
        "away": away or stay(AWAY, "param:hour", returns=True),
    }
    always = {"always": 2}
    w = bench(
        root,
        units,
        [
            {"id": "door", "definition": "front", "staff": {"r3": always}},
            {"id": "office", "definition": "office", "staff": {"r2": {"always": 1}}},
            {"id": "a", "definition": "home", "places": {"slot": slots}, "staff": {"r1": always}},
            {"id": "b", "definition": "home", "places": {"slot": slots}, "staff": {"r1": always}},
            {"id": "c", "definition": "away", "places": {"slot": 1}, "staff": {"r1": always}},
        ],
        [
            fixed("ten", 10),
            fixed("two", 2),
            fixed("hour", 60),
            fixed("long", 48 * 60),
            fixed("hours-4", 240),
            *(parameters or []),
        ],
        services=[FRONT],
        sources=[],
        sink=sink,
        plugins=default_registry().resolve(plugins or {}),
    )
    install_stop(w)
    return w, sink


def run(w: World, until: float) -> None:
    run_until(w, until)
    assert w.clock.now >= until, "a run that fails stops short, and says so only in its log"


def someone(w: World, name: str, unit: str = "door") -> str:
    w._create(Patient(name, status="in_care", unit=unit))
    return name


def events(sink: ListSink, kind: str) -> list[dict[str, Any]]:
    return [e.payload for e in sink.entries if e.payload.get("event") == kind]


def reserved(w: World, patient: str) -> str | None:
    return w.truth.require(Patient, patient).reserved


def ask(w: World, service: str, patient: str, **kw: Any) -> Request:
    return w.truth.require(Request, w.request_service(service, "patient", patient, **kw))


def dirty(w: World, place: str) -> None:
    w._set(w.truth.require(Place, place), state="dirty")


def test_with_nothing_asked_the_emptiest_unit_is_chosen(tmp_path: Path) -> None:
    w, _ = world(tmp_path, slots=2)
    for n, expected in enumerate(("a", "b", "a", "b")):
        someone(w, f"p{n}")
        ask(w, FIND, f"p{n}")
        run(w, (n + 1) * HOUR)
        assert w.truth.require(Place, reserved(w, f"p{n}") or "").unit == expected


def test_a_unit_or_a_place_may_be_named(tmp_path: Path) -> None:
    w, sink = world(tmp_path, slots=2)
    # Nothing can be found until something is clean, so there is time to say where.
    for place in w.truth.all(Place):
        dirty(w, place.id)
    for name, where in (("p1", "b"), ("p2", "b/slot-2")):
        someone(w, name)
        ask(w, FIND, name)
        ask(w, NAME, name, location=where)
    run(w, HOUR)
    refused = events(sink, "placing_refused")
    assert [r["subject"] for r in refused] == ["p2"] and "is not clean" in refused[0]["why"]
    for place in w.truth.all(Place):
        w._set(place, state="clean")
    w._dispatch("office")
    run(w, 2 * HOUR)
    assert w.truth.require(Place, reserved(w, "p1") or "").unit == "b"


def test_a_place_in_use_is_kept_for_someone_until_it_is_left(tmp_path: Path) -> None:
    w, sink = world(tmp_path)
    for name in ("p1", "p2"):
        someone(w, name)
        w._set(w.truth.require(Place, f"{'a' if name == 'p1' else 'b'}/slot-1"), status="held")
    for name in ("p3", "p4"):
        someone(w, name)
        ask(w, FIND, name)
    ask(w, KEEP, "p4", location="b/slot-1")
    run(w, HOUR)
    # It comes free: the one who asked first is not given it, nor told it is theirs.
    w._free("b/slot-1")
    w._dispatch("office")
    run(w, 2 * HOUR)
    assert (reserved(w, "p3"), reserved(w, "p4")) == (None, "b/slot-1")
    assert events(sink, "placing_done")[0]["location"] == "b/slot-1"


def test_what_was_asked_ends_and_any_place_will_do_again(tmp_path: Path) -> None:
    w, sink = world(tmp_path)
    w._set(w.truth.require(Place, "b/slot-1"), status="held")
    someone(w, "p1")
    dirty(w, "a/slot-1")
    ask(w, FIND, "p1")
    ask(w, KEEP, "p1", location="b/slot-1", until=HOUR)
    run(w, HOUR / 2)
    w._set(w.truth.require(Place, "a/slot-1"), state="clean")
    w._dispatch("office")
    run(w, 0.9 * HOUR)
    assert reserved(w, "p1") is None, "it is still wanted there"
    run(w, 1.5 * HOUR)
    assert reserved(w, "p1") == "a/slot-1"
    assert len(events(sink, "search_terms_ended")) == 1


def test_a_place_kept_for_one_is_not_kept_for_another(tmp_path: Path) -> None:
    w, sink = world(tmp_path)
    for place in ("a/slot-1", "b/slot-1"):
        w._set(w.truth.require(Place, place), status="held")
    for name in ("p1", "p2"):
        someone(w, name)
        ask(w, FIND, name)
        ask(w, KEEP, name, location="b/slot-1")
    run(w, HOUR)
    refused = events(sink, "placing_refused")
    assert [(r["subject"], r["why"]) for r in refused] == [
        ("p2", "That place is being kept for another patient.")
    ]


def lies(w: World, name: str, place: str) -> None:
    """Someone in a place, by a stay of theirs."""
    someone(w, name)
    w._create(Case(f"case/{name}/9", unit=place[0], chain="live", subject=name, service=STAY))
    w._set(w.truth.require(Place, place), status="held", owner=f"case/{name}/9")


@pytest.mark.parametrize("since", ["the same", "left", "someone new", "kept for someone new"])
def test_a_hold_is_refused_once_its_place_has_been_given_to_someone_else(
    tmp_path: Path, since: str
) -> None:
    w, sink = world(tmp_path)
    lies(w, "p1", "a/slot-1")
    lies(w, "p2", "b/slot-1")
    someone(w, "p3")
    ask(w, FIND, "p3")
    asked = ask(w, KEEP, "p3", location="b/slot-1")
    assert asked.lying == "p2"
    # All of it before anybody looks at what was asked.
    if since != "the same":
        w._free("b/slot-1")
    if since == "someone new":
        lies(w, "p4", "b/slot-1")
    if since == "kept for someone new":
        w._set(w.truth.require(Place, "b/slot-1"), status="held", owner="reserved:p4")
    if since == "left":
        dirty(w, "b/slot-1")
    run(w, HOUR)
    refused = [r["why"] for r in events(sink, "placing_refused")]
    assert (
        refused
        == {
            "the same": [],
            "left": [],
            "someone new": ["That place has been given to another patient since it was asked for."],
            "kept for someone new": ["That place is kept for another patient."],
        }[since]
    )


@pytest.mark.parametrize("how", ["taken", "closed"])
def test_a_hold_in_force_falls_when_its_place_can_no_longer_come_to_them(
    tmp_path: Path, how: str
) -> None:
    w, sink = world(tmp_path)
    lies(w, "p1", "a/slot-1")
    lies(w, "p2", "b/slot-1")
    someone(w, "p3")
    search = ask(w, FIND, "p3")
    ask(w, KEEP, "p3", location="b/slot-1")
    run(w, HOUR)
    assert w.truth.require(Request, search.id).terms["place"] == "b/slot-1"
    w._free("a/slot-1")
    w._dispatch("office")
    run(w, 1.5 * HOUR)
    assert reserved(w, "p3") is None, "it is the place held that they wait for"
    if how == "taken":
        w._free("b/slot-1")
        lies(w, "p4", "b/slot-1")
        w.placing.passes("b")
    else:
        w.apply_change({"change": "close_unit", "unit": "b"})
    run(w, 2 * HOUR)
    [ended] = events(sink, "search_terms_ended")
    assert ("another patient" if how == "taken" else "closed") in ended["why"]
    assert reserved(w, "p3") == "a/slot-1", "at once, and not when the hold's time is up"


@pytest.mark.parametrize("first", [True, False])
def test_someone_may_be_put_first(tmp_path: Path, first: bool) -> None:
    w, _ = world(tmp_path)
    for place in ("a/slot-1", "b/slot-1"):
        dirty(w, place)
    for name in ("p1", "p2"):
        someone(w, name)
        ask(w, FIND, name)
        run(w, w.clock.now + MIN)
    if first:
        ask(w, FIRST, "p2")
    run(w, HOUR)
    w._set(w.truth.require(Place, "a/slot-1"), state="clean")
    w._dispatch("office")
    run(w, 2 * HOUR)
    assert (reserved(w, "p2") is not None) is first
    assert (reserved(w, "p1") is not None) is not first


def test_an_ask_with_no_search_open_is_refused_and_says_why(tmp_path: Path) -> None:
    w, _ = world(tmp_path)
    someone(w, "p1")
    asked = ask(w, FIRST, "p1")
    run(w, HOUR)
    outcome = w.truth.require(Request, asked.id).outcome or ""
    assert outcome == "refused:No request for a place is open for this patient."


def test_one_place_each_where_content_says_so(tmp_path: Path) -> None:
    w, _ = world(tmp_path, office_extra={"one_each": True})
    someone(w, "p1")
    assert w.placing.refuses(FIND, "p1") is None
    ask(w, FIND, "p1")
    run(w, MIN)
    assert "open for this patient already" in (w.placing.refuses(FIND, "p1") or "")
    run(w, HOUR)
    assert "has a place already" in (w.placing.refuses(FIND, "p1") or "")
    ask(w, STAY, "p1", from_unit="door")
    run(w, 2 * HOUR)
    assert "has a place already" in (w.placing.refuses(FIND, "p1") or "")


def test_a_place_nobody_came_to_is_let_go_and_another_looked_for(tmp_path: Path) -> None:
    w, sink = world(tmp_path, office_extra={"kept_for": "param:hour"})
    someone(w, "p1")
    ask(w, FIND, "p1")
    run(w, HOUR / 2)
    assert reserved(w, "p1") == "a/slot-1"
    run(w, 1.05 * HOUR)
    ended = events(sink, "reservation_ended")
    assert [e["place"] for e in ended] == ["a/slot-1"]
    assert [r.service for r in w.truth.query(Request, subject="p1")] == [FIND, FIND]
    run(w, 1.3 * HOUR)
    assert reserved(w, "p1") is not None, "and one was found again"
    ask(w, STAY, "p1", from_unit="door")
    run(w, 3 * HOUR)
    assert [e["how"] for e in events(sink, "place_kept")] == ["ended", "taken"]


def test_a_stay_by_way_of_a_search_waits_where_they_are(tmp_path: Path) -> None:
    w, sink = world(tmp_path, a=stay(placed_by=FIND))
    for place in ("a/slot-1", "b/slot-1"):
        dirty(w, place)
    someone(w, "p1")
    wanted = ask(w, STAY, "p1", from_unit="door")
    run(w, HOUR)
    assert w.truth.require(Request, wanted.id).status == "awaiting_placement"
    assert w.truth.require(Patient, "p1").unit == "door"
    w._set(w.truth.require(Place, "b/slot-1"), state="clean")
    w._dispatch("office")
    run(w, 2 * HOUR)
    assert w.truth.require(Patient, "p1").unit == "b"
    assert w.truth.require(Place, "b/slot-1").owner is not None
    assert len(events(sink, "reservation_taken")) == 1


def test_someone_with_a_place_kept_sets_off_for_it_without_another_search(tmp_path: Path) -> None:
    w, _ = world(tmp_path, a=stay(placed_by=FIND))
    someone(w, "p1")
    ask(w, FIND, "p1")
    run(w, HOUR)
    ask(w, STAY, "p1", from_unit="door")
    run(w, 2 * HOUR)
    assert [r.service for r in w.truth.query(Request, subject="p1")] == [FIND, STAY]
    assert w.truth.require(Patient, "p1").unit == "a"


def test_the_search_ends_when_the_patient_leaves(tmp_path: Path) -> None:
    w, _ = world(tmp_path, a=stay(placed_by=FIND))
    for place in ("a/slot-1", "b/slot-1"):
        dirty(w, place)
    someone(w, "p1")
    ask(w, STAY, "p1", from_unit="door")
    run(w, HOUR)
    w._next_service("p1", None)
    run(w, 2 * HOUR)
    assert {r.status for r in w.truth.query(Request, subject="p1")} == {"done"}
    assert not w.placing.searches()


def test_a_move_takes_the_stay_with_it(tmp_path: Path) -> None:
    w, sink = world(tmp_path)
    someone(w, "p1")
    ask(w, FIND, "p1")
    run(w, HOUR)
    ask(w, STAY, "p1", from_unit="door")
    run(w, 3 * HOUR)
    [live] = [c for c in w.truth.query(Case, subject="p1", status="active") if c.unit == "a"]
    asked = ask(w, MOVE, "p1")
    run(w, 5 * HOUR)
    moved = w.truth.require(Case, live.id)
    assert (moved.unit, moved.held) == ("b", ("b/slot-1",))
    assert w.truth.require(Patient, "p1").unit == "b"
    left = w.truth.require(Place, "a/slot-1")
    assert (left.status, left.state) == ("free", "dirty")
    assert w.truth.require(Request, asked.id).status == "done"
    [note] = events(sink, "moved")
    assert (note["from_unit"], note["to_unit"], note["from_place"]) == ("a", "b", "a/slot-1")
    # Their stay is not begun again, and ends when it would have, from where they now lie.
    run(w, 60 * HOUR)
    assert w.truth.require(Case, live.id).status == "done"
    assert w.truth.require(Place, "b/slot-1").state == "dirty"


@pytest.mark.parametrize("given_up", [True, False])
def test_someone_seen_elsewhere_may_give_up_their_place(tmp_path: Path, given_up: bool) -> None:
    extra = {"gives_up": {"after": "param:two", "move": {"leaves": "dirty"}}} if given_up else {}
    away = stay(AWAY, "param:hour", returns=True, **extra)
    away["chains"][0]["steps"][2:2] = [
        {
            "step": "ask",
            "after": ["rest"],
            "asks_for": [{"service": FIND, "unless_placed": True}],
        },
        {"step": "await", "after": ["ask"], "waits_for": FIND},
    ]
    away["chains"][0]["steps"][-1]["after"] = ["await"]
    w, sink = world(tmp_path, away=away)
    someone(w, "p1")
    ask(w, FIND, "p1")
    run(w, HOUR)
    ask(w, STAY, "p1", from_unit="door")
    run(w, 2 * HOUR)
    ask(w, AWAY, "p1", from_unit="a")
    run(w, 3 * HOUR)
    assert w.truth.require(Place, "a/slot-1").status == ("free" if given_up else "held")
    run(w, 8 * HOUR)
    back = w.truth.require(Patient, "p1").unit
    assert back == ("b" if given_up else "a"), "theirs was not clean, so another was found"
    assert len(events(sink, "place_given_up")) == int(given_up)
    searches = [r for r in w.truth.query(Request, subject="p1") if r.service == FIND]
    assert len(searches) == 1 + int(given_up)


def test_a_place_kept_may_not_count_against_the_room_there_is(tmp_path: Path) -> None:
    for counts, expected in ((True, 1), (False, 2)):
        a = stay()
        limit = {"role": "r1", "limit": "param:one", "places": ["slot"], "counts_kept": counts}
        a["caseload"] = [limit]
        one = {
            "name": "one",
            "kind": "staffing_limit",
            "value": {"dist": "fixed", "value": 1},
            "traces_to": [],
            "confidence": "Assumed",
        }
        w, _ = world(tmp_path / str(counts), slots=2, a=a, parameters=[one])
        for person in w.truth.query(Person, unit="a")[1:]:
            w._set(person, status="absent")
        for place in ("b/slot-1", "b/slot-2"):
            dirty(w, place)
        for name in ("p1", "p2"):
            someone(w, name)
            ask(w, FIND, name)
        run(w, HOUR)
        assert sum(reserved(w, p) is not None for p in ("p1", "p2")) == expected


def test_outside_only_when_there_is_none_or_none_soon() -> None:
    from wardsim_content.schema import Parameter
    from wardsim_plugins.interfaces import PlacementOption, PlacementView
    from wardsim_world.parameters import Parameters

    rule = default_registry().create("placement", "when_none")
    wait = Parameter.model_validate(fixed("placement-outside-after", 60, "setting"))
    rule.configure(Parameters({wait.name: wait}, None))  # type: ignore[arg-type]
    offered = (PlacementOption("z", 1),)
    none = PlacementView("x", "s", 0.0, ("a",), offered)
    soon = PlacementView("x", "s", 0.0, ("a",), offered, coming=1)
    assert rule.place(none).unit == "z"
    waits = rule.place(soon)
    assert waits.unit is None and waits.ask_again_in
    later = PlacementView("x", "s", waits.ask_again_in, ("a",), offered, coming=1)
    assert rule.place(later).unit == "z"


def moving(
    tmp_path: Path, slots: int = 1, moves: dict[str, Any] | None = None
) -> tuple[World, ListSink]:
    """p1 lies in unit a, and an office that moves people is open."""
    how = moves or {"longest": "param:hours-4", "leaves": "dirty"}
    w, sink = world(tmp_path, slots=slots, office_moves=how)
    someone(w, "p1")
    ask(w, FIND, "p1")
    ask(w, NAME, "p1", location="a")
    run(w, HOUR)
    ask(w, STAY, "p1", from_unit="door")
    run(w, 2 * HOUR)
    assert w.truth.require(Patient, "p1").unit == "a"
    return w, sink


def test_a_move_goes_to_the_unit_it_names_and_never_to_the_one_they_are_in(tmp_path: Path) -> None:
    w, _ = moving(tmp_path, slots=2)
    assert w.placing.refuses(MOVE, "p1", "a") == "They are there already."
    assert "not a place" in (w.placing.refuses(MOVE, "p1", "c") or "")
    assert w.placing.refuses(MOVE, "p1") is None
    # The unit they are in has a place free too; with none named it is still another unit's.
    ask(w, MOVE, "p1")
    run(w, 4 * HOUR)
    assert w.truth.require(Patient, "p1").unit == "b"
    ask(w, MOVE, "p1", location="a")
    run(w, 6 * HOUR)
    assert w.truth.require(Patient, "p1").unit == "a"


def test_a_move_with_nowhere_to_go_is_refused_when_its_time_is_up(tmp_path: Path) -> None:
    w, _ = moving(tmp_path)
    w._set(w.truth.require(Place, "b/slot-1"), status="held")
    asked = ask(w, MOVE, "p1", location="b")
    again = w.placing.refuses(MOVE, "p1", "b")
    run(w, 5 * HOUR)
    assert w.truth.require(Request, asked.id).status != "done"
    run(w, 6.5 * HOUR)
    outcome = w.truth.require(Request, asked.id).outcome or ""
    assert outcome == "refused:No such place came free in the time given."
    assert "already being arranged" in (again or "")
    assert w.truth.require(Patient, "p1").unit == "a", "and they stayed where they were"
    assert w.placing.refuses(MOVE, "p1", "b") is None, "so it may be asked again"


def test_nobody_is_moved_who_has_no_place_to_be_moved_from(tmp_path: Path) -> None:
    w, _ = world(tmp_path)
    someone(w, "p1")
    assert w.placing.refuses(MOVE, "p1") == "This patient has no place here to be moved from."


def test_what_a_move_sets_off_is_part_of_it(tmp_path: Path) -> None:
    w, _ = moving(tmp_path, moves={"leaves": "dirty", "asks_for_patient": FRONT})
    asked = ask(w, MOVE, "p1")
    run(w, 4 * HOUR)
    move = w.truth.require(Request, asked.id)
    set_off = [r for r in w.truth.query(Request, subject="p1") if r.service == FRONT]
    assert [r.part_of for r in set_off] == [move.case]


def test_an_ask_or_a_move_nobody_began_is_ended_and_costs_the_office_nothing(
    tmp_path: Path,
) -> None:
    w, _ = moving(tmp_path, moves={"leaves": "dirty"})
    w._set(w.truth.require(Place, "b/slot-1"), status="held")
    someone(w, "p2")
    ask(w, FIND, "p2")
    move = ask(w, MOVE, "p1", location="b")
    first = ask(w, FIRST, "p2")
    run(w, w.clock.now + 60)
    assert not w.end_unstarted(first.id, "cancelled:Too late."), "someone is looking at it"
    second = ask(w, NAME, "p2", location="b")
    assert w.end_unstarted(second.id, "cancelled:No longer wanted.")
    assert w.end_unstarted(move.id, "cancelled:No longer wanted."), "it waits for a place"
    w._set(w.truth.require(Place, "b/slot-1"), status="free")
    w._dispatch("office")
    run(w, w.clock.now + 2 * HOUR)
    assert w.truth.require(Patient, "p1").unit == "a", "nobody moved them"
    for ended in (move, second):
        case = w.truth.require(Request, ended.id).case
        assert case is None or all(s.started is None for s in w.steps_of(case))
    assert w.placing.refuses(MOVE, "p1", "b") is None, "so it may be asked again"


def test_what_else_was_said_with_a_request_does_not_name_a_place(tmp_path: Path) -> None:
    """How pressing a move is, or who asked for it, said with no place named: any will do."""
    w, _ = moving(tmp_path)
    asked = ask(w, MOVE, "p1")
    w.set_terms(asked.id, {"pressing": "urgent", "asker": "someone"})
    run(w, 4 * HOUR)
    assert w.truth.require(Patient, "p1").unit == "b"
    assert w.truth.require(Request, asked.id).terms["asker"] == "someone"
