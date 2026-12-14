# SPDX-License-Identifier: Apache-2.0
"""The truth store: one door, immutable objects, indexes, serialisation (phase H5)."""

from __future__ import annotations

import dataclasses
import json
from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar

import pytest
from wardsim_kernel.truth import (
    Applied,
    ChangeKind,
    Entity,
    TruthError,
    TruthStore,
    create,
    remove,
    update,
)


class Mood(StrEnum):
    CALM = "calm"
    BUSY = "busy"


@dataclass(frozen=True)
class Thing(Entity):
    """A made-up entity type: the kernel knows no real ones."""

    kind: ClassVar[str] = "thing"
    unit: str = ""
    status: str = "new"
    owner: str | None = None
    weight: float = 0.0
    tags: tuple[str, ...] = ()
    notes: dict[str, int] = dataclasses.field(default_factory=dict)
    mood: Mood = Mood.CALM


@dataclass(frozen=True)
class Marker(Entity):
    kind: ClassVar[str] = "marker"
    label: str = ""


@pytest.fixture()
def store() -> TruthStore:
    clock = {"now": 0.0}
    s = TruthStore(now=lambda: clock["now"])
    s.register(Thing)
    s.register(Marker)
    s.clock = clock  # type: ignore[attr-defined]
    return s


def test_create_update_and_remove_go_through_the_door(store: TruthStore) -> None:
    seen: list[Applied] = []
    store.subscribe(seen.append)
    store.submit(create(Thing("t1", unit="east", weight=2.0), actor="nurse-1"))
    store.clock["now"] = 30.0  # type: ignore[attr-defined]
    store.submit(update("thing", "t1", status="done", actor="nurse-1", cause=1))
    assert store.require(Thing, "t1").status == "done"
    store.submit(remove("thing", "t1"))
    assert store.get(Thing, "t1") is None and len(store) == 0

    assert [a.change.kind for a in seen] == [
        ChangeKind.CREATE,
        ChangeKind.UPDATE,
        ChangeKind.REMOVE,
    ]
    assert [a.seq for a in seen] == [1, 2, 3]
    assert [a.sim_time for a in seen] == [0.0, 30.0, 30.0]
    assert seen[0].before is None and seen[0].after is not None
    assert seen[1].before.status == "new" and seen[1].after.status == "done"  # type: ignore[union-attr]
    assert seen[1].change.actor == "nurse-1" and seen[1].change.cause == 1
    assert seen[2].after is None


def test_direct_mutation_of_a_stored_object_is_an_error(store: TruthStore) -> None:
    store.submit(create(Thing("t1")))
    thing = store.require(Thing, "t1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        thing.status = "hacked"  # type: ignore[misc]
    assert store.require(Thing, "t1").status == "new"


def test_an_entity_type_cannot_be_made_mutable() -> None:
    # Python itself refuses a mutable dataclass built on the frozen base.
    with pytest.raises(TypeError, match="non-frozen"):

        @dataclass
        class Loose(Entity):
            kind: ClassVar[str] = "loose"

    class NoKind(Entity):
        pass

    with pytest.raises(TruthError, match="no kind"):
        TruthStore().register(NoKind)


def test_the_same_changes_give_the_same_sequence(store: TruthStore) -> None:
    def run() -> list[tuple[int, str, str]]:
        s = TruthStore()
        s.register(Thing)
        log: list[tuple[int, str, str]] = []
        s.subscribe(lambda a: log.append((a.seq, a.change.kind.value, a.change.entity_id)))
        for i in range(5):
            s.submit(create(Thing(f"t{i}", unit="east")))
        s.submit(update("thing", "t3", status="done"))
        s.submit(remove("thing", "t0"))
        return log

    assert run() == run()


def test_changes_the_store_cannot_apply_are_refused(store: TruthStore) -> None:
    store.submit(create(Thing("t1")))
    with pytest.raises(TruthError, match="already exists"):
        store.submit(create(Thing("t1")))
    with pytest.raises(TruthError, match="does not exist"):
        store.submit(update("thing", "nope", status="x"))
    with pytest.raises(TruthError, match="does not exist"):
        store.submit(remove("thing", "nope"))
    with pytest.raises(TruthError, match="unknown kind"):
        store.submit(update("ghost", "g1", status="x"))
    with pytest.raises(TruthError, match="id cannot be changed"):
        store.submit(update("thing", "t1", id="t2"))
    with pytest.raises(TruthError):
        store.submit(update("thing", "t1", no_such_field=1))


def test_indexes_by_unit_status_and_owner_follow_every_change(store: TruthStore) -> None:
    store.submit(create(Thing("a", unit="east", status="new", owner="n1")))
    store.submit(create(Thing("b", unit="east", status="done", owner="n2")))
    store.submit(create(Thing("c", unit="west", status="new", owner="n1")))
    assert [t.id for t in store.query(Thing, unit="east")] == ["a", "b"]
    assert [t.id for t in store.query(Thing, status="new")] == ["a", "c"]
    assert [t.id for t in store.query(Thing, owner="n1", unit="east")] == ["a"]
    assert [t.id for t in store.query(Thing, unit="east", weight=0.0)] == ["a", "b"]
    assert store.query(Thing, unit="north") == []

    store.submit(update("thing", "a", unit="west", owner=None))
    assert [t.id for t in store.query(Thing, unit="east")] == ["b"]
    assert [t.id for t in store.query(Thing, unit="west")] == ["a", "c"]
    assert [t.id for t in store.query(Thing, owner=None)] == ["a"]
    store.submit(remove("thing", "c"))
    assert [t.id for t in store.query(Thing, unit="west")] == ["a"]
    assert [t.id for t in store.all(Thing)] == ["a", "b"]


@pytest.mark.parametrize(
    "entity",
    [
        Thing("t1"),
        Thing("t2", unit="east", status="done", owner="n1", weight=3.5, mood=Mood.BUSY),
        Thing("t3", tags=("a", "b"), notes={"x": 1, "y": 2}, weight=4),
        Marker("m1", label="here"),
    ],
)
def test_every_entity_type_round_trips_through_serialisation(entity: Entity) -> None:
    data = json.loads(json.dumps(entity.to_dict()))  # it really is plain data
    assert type(entity).from_dict(data) == entity


def test_serialisation_refuses_what_is_not_plain_data() -> None:
    with pytest.raises(TypeError, match="plain data"):
        Thing("t1", notes={"x": object()}).to_dict()  # type: ignore[dict-item]
    with pytest.raises(ValueError, match="unknown fields"):
        Thing.from_dict({"id": "t1", "colour": "red"})


def test_the_whole_store_dumps_and_loads_unchanged(store: TruthStore) -> None:
    store.submit(create(Thing("a", unit="east", tags=("x",), mood=Mood.BUSY)))
    store.submit(create(Thing("b", unit="west", owner="n1")))
    store.submit(create(Marker("m", label="here")))
    store.submit(update("thing", "a", status="done"))
    dumped = json.loads(json.dumps(store.dump()))

    fresh = TruthStore()
    fresh.register(Thing)
    fresh.register(Marker)
    told: list[Applied] = []
    fresh.subscribe(told.append)
    fresh.load(dumped)
    assert list(fresh) == list(store)
    assert fresh.dump() == store.dump()
    assert [t.id for t in fresh.query(Thing, unit="east", status="done")] == ["a"]
    assert not told  # loading is not something that happened in the world
    assert fresh.submit(create(Thing("c"))).seq == store.submit(create(Thing("c"))).seq


def test_loading_a_snapshot_with_an_unknown_kind_is_refused() -> None:
    s = TruthStore()
    s.register(Thing)
    with pytest.raises(TruthError, match="unknown kind"):
        s.load({"entities": {"marker": [{"id": "m", "label": "x"}]}})


# ------------------------------------------------------------- quiet fields (part 2.5)


def test_a_quiet_field_is_not_written_while_it_holds_its_default() -> None:
    from dataclasses import dataclass
    from typing import ClassVar

    from wardsim_kernel.truth import Entity, quiet

    @dataclass(frozen=True)
    class Thing(Entity):
        kind: ClassVar[str] = "thing"
        size: int = 0
        later: str | None = quiet()
        marks: tuple[str, ...] = quiet(factory=tuple)

    plain = Thing("t1", size=2)
    assert plain.to_dict() == {"id": "t1", "size": 2}
    assert Thing.from_dict(plain.to_dict()) == plain
    used = Thing("t2", later="x", marks=("a",))
    assert used.to_dict() == {"id": "t2", "size": 0, "later": "x", "marks": ["a"]}
    assert Thing.from_dict(used.to_dict()) == used
