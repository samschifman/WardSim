# SPDX-License-Identifier: Apache-2.0
"""The truth store: every entity in the world as it really is (ARCHITECTURE §5.3).

**Every change goes through one door.** A module never edits a stored object; it submits a
change — create, update or remove — to :meth:`TruthStore.submit`. That one door is where the
recorder logs it, where the documentation plug-in sees it and decides what is written to the
record, where the truth view follows it, and what snapshots and replay work from.

Stored objects are immutable, so editing one in place is an error rather than a silent bug. An
update replaces the stored object with a changed copy.

The store knows nothing about hospitals. Entity types are registered by the layers above.
"""

from __future__ import annotations

import dataclasses
import types
import typing
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, ClassVar, Self, TypeVar

#: The fields the store keeps an index on, when an entity type has them: which unit something
#: belongs to, its status, who owns it, and what case or subject it is about.
INDEXED_FIELDS = ("unit", "status", "owner", "case", "subject", "team")


@dataclass(frozen=True)
class Entity:
    """Base of everything held in the truth store.

    A subclass is a frozen dataclass with a class-level ``kind`` naming its type, and fields that
    are plain data: strings, numbers, booleans, ``None``, and tuples or dictionaries of those.
    """

    kind: ClassVar[str]
    id: str

    def to_dict(self) -> dict[str, Any]:
        """Explicit serialisation (Choice 2): plain data, stable across code changes.

        A field declared with :func:`quiet` is left out while it holds its default, so a field
        added later changes nothing that is written for an entity that never uses it."""
        out: dict[str, Any] = {}
        for f in dataclasses.fields(self):
            value = getattr(self, f.name)
            if f.metadata.get(QUIET) and value == _default_of(f):
                continue
            out[f.name] = _plain(value)
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        hints = typing.get_type_hints(cls)
        known = {f.name for f in dataclasses.fields(cls)}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"{cls.kind}: unknown fields {sorted(unknown)}")
        return cls(**{name: _restore(value, hints[name]) for name, value in data.items()})


E = TypeVar("E", bound=Entity)

#: The metadata key that marks a field as quiet: see :func:`quiet`.
QUIET = "wardsim.quiet"


def quiet(default: Any = None, *, factory: Callable[[], Any] | None = None) -> Any:
    """A field that is not written while it holds its default (part 2.5, rule 4).

    For a capability that is off until content turns it on: an entity that never uses the field
    serialises exactly as it did before the field existed, so logs, snapshots and their hashes
    of runs that do not use it are unchanged. Pass ``factory`` for a mutable default."""
    if factory is not None:
        return field(default_factory=factory, metadata={QUIET: True})
    return field(default=default, metadata={QUIET: True})


def _default_of(f: dataclasses.Field[Any]) -> Any:
    if f.default is not dataclasses.MISSING:
        return f.default
    if f.default_factory is not dataclasses.MISSING:
        return f.default_factory()
    return dataclasses.MISSING


class ChangeKind(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    REMOVE = "remove"


@dataclass(frozen=True)
class Change:
    """A request to change the truth.

    Build one with :func:`create`, :func:`update` or :func:`remove`.
    """

    kind: ChangeKind
    entity_kind: str
    entity_id: str
    #: For a create: the new entity. Otherwise ``None``.
    entity: Entity | None = None
    #: For an update: the fields to change.
    fields: dict[str, Any] = field(default_factory=dict)
    #: Which person, service or agent caller is behind the change.
    actor: str = ""
    #: The sequence number of the log entry that led to this one, if known.
    cause: int | None = None


def create(entity: Entity, *, actor: str = "", cause: int | None = None) -> Change:
    return Change(
        ChangeKind.CREATE, entity.kind, entity.id, entity=entity, actor=actor, cause=cause
    )


def update(
    entity_kind: str, entity_id: str, *, actor: str = "", cause: int | None = None, **fields: Any
) -> Change:
    return Change(
        ChangeKind.UPDATE, entity_kind, entity_id, fields=fields, actor=actor, cause=cause
    )


def remove(
    entity_kind: str, entity_id: str, *, actor: str = "", cause: int | None = None
) -> Change:
    return Change(ChangeKind.REMOVE, entity_kind, entity_id, actor=actor, cause=cause)


@dataclass(frozen=True)
class Applied:
    """A change as it was applied: what listeners at the door receive."""

    seq: int
    sim_time: float
    change: Change
    before: Entity | None
    after: Entity | None


class TruthError(Exception):
    """A change the store cannot apply."""


Listener = Callable[[Applied], None]


class TruthStore:
    """Typed objects in dictionaries by ID, a few indexes, and one door."""

    def __init__(self, now: Callable[[], float] | None = None) -> None:
        self._now = now or (lambda: 0.0)
        self._types: dict[str, type[Entity]] = {}
        self._objects: dict[str, dict[str, Entity]] = {}
        self._index: dict[tuple[str, str, Any], set[str]] = {}
        self._listeners: list[Listener] = []
        self._seq = 0

    # ------------------------------------------------------------- registration

    def register(self, entity_type: type[Entity]) -> None:
        """Make an entity type known to the store."""
        kind = getattr(entity_type, "kind", None)
        if not isinstance(kind, str) or not kind:
            raise TruthError(f"{entity_type.__name__} has no kind")
        params = getattr(entity_type, "__dataclass_params__", None)
        if params is None or not params.frozen:
            raise TruthError(f"{entity_type.__name__} must be a frozen dataclass")
        existing = self._types.get(kind)
        if existing is not None and existing is not entity_type:
            raise TruthError(f"kind '{kind}' is already registered")
        self._types[kind] = entity_type
        self._objects.setdefault(kind, {})

    def subscribe(self, listener: Listener) -> None:
        """Be told of every change, after it is applied, in order."""
        self._listeners.append(listener)

    # ----------------------------------------------------------------- the door

    def submit(self, change: Change) -> Applied:
        """Apply a change to the truth. The only way anything in the store changes."""
        objects = self._objects.get(change.entity_kind)
        if objects is None:
            raise TruthError(f"unknown kind '{change.entity_kind}'")
        before = objects.get(change.entity_id)
        after: Entity | None
        if change.kind is ChangeKind.CREATE:
            if before is not None:
                raise TruthError(f"{change.entity_kind} '{change.entity_id}' already exists")
            if change.entity is None or change.entity.kind != change.entity_kind:
                raise TruthError("a create carries the entity it creates")
            after = change.entity
        elif change.kind is ChangeKind.UPDATE:
            if before is None:
                raise TruthError(f"{change.entity_kind} '{change.entity_id}' does not exist")
            if "id" in change.fields:
                raise TruthError("an entity's id cannot be changed")
            try:
                after = dataclasses.replace(before, **change.fields)
            except TypeError as exc:
                raise TruthError(str(exc)) from exc
        else:
            if before is None:
                raise TruthError(f"{change.entity_kind} '{change.entity_id}' does not exist")
            after = None

        if before is not None:
            self._unindex(before)
        if after is None:
            del objects[change.entity_id]
        else:
            objects[change.entity_id] = after
            self._do_index(after)

        self._seq += 1
        applied = Applied(self._seq, self._now(), change, before, after)
        for listener in self._listeners:
            listener(applied)
        return applied

    # ------------------------------------------------------------------ reading

    def get(self, entity_type: type[E], entity_id: str) -> E | None:
        found = self._objects.get(entity_type.kind, {}).get(entity_id)
        return typing.cast("E | None", found)

    def require(self, entity_type: type[E], entity_id: str) -> E:
        found = self.get(entity_type, entity_id)
        if found is None:
            raise TruthError(f"{entity_type.kind} '{entity_id}' does not exist")
        return found

    def all(self, entity_type: type[E]) -> list[E]:
        """Every entity of a type, in a stable order (by id)."""
        objects = self._objects.get(entity_type.kind, {})
        return [typing.cast("E", objects[k]) for k in sorted(objects)]

    def query(self, entity_type: type[E], **where: Any) -> list[E]:
        """Entities of a type matching every given field. Indexed on unit, status and owner."""
        kind = entity_type.kind
        objects = self._objects.get(kind, {})
        hits: list[set[str]] = []
        rest: dict[str, Any] = {}
        for name, value in where.items():
            if name in INDEXED_FIELDS:
                hits.append(self._index.get((kind, name, value), set()))
            else:
                rest[name] = value
        if hits:
            # Walk the smallest index and test the others: the cost is that of the rarest
            # condition (the few steps that are ready), not of everything a unit has ever held.
            hits.sort(key=len)
            smallest, others = hits[0], hits[1:]
            candidates = sorted(i for i in smallest if all(i in other for other in others))
        else:
            candidates = sorted(objects)
        out = []
        for entity_id in candidates:
            entity = objects[entity_id]
            if all(getattr(entity, name) == value for name, value in rest.items()):
                out.append(typing.cast("E", entity))
        return out

    def __iter__(self) -> Iterator[Entity]:
        for kind in sorted(self._objects):
            for entity_id in sorted(self._objects[kind]):
                yield self._objects[kind][entity_id]

    def __len__(self) -> int:
        return sum(len(objects) for objects in self._objects.values())

    # ---------------------------------------------------------------- snapshots

    def dump(self) -> dict[str, Any]:
        """The whole store as plain data."""
        return {
            "seq": self._seq,
            "entities": {
                kind: [objects[k].to_dict() for k in sorted(objects)]
                for kind, objects in sorted(self._objects.items())
                if objects
            },
        }

    def load(self, data: dict[str, Any]) -> None:
        """Replace the store's contents with a dump. Listeners are not told: nothing happened."""
        for objects in self._objects.values():
            objects.clear()
        self._index.clear()
        for kind, rows in data.get("entities", {}).items():
            entity_type = self._types.get(kind)
            if entity_type is None:
                raise TruthError(f"the snapshot holds unknown kind '{kind}'")
            for row in rows:
                entity = entity_type.from_dict(row)
                self._objects[kind][entity.id] = entity
                self._do_index(entity)
        self._seq = int(data.get("seq", 0))

    # ---------------------------------------------------------------- internals

    def _do_index(self, entity: Entity) -> None:
        for name in INDEXED_FIELDS:
            if hasattr(entity, name):
                key = (entity.kind, name, getattr(entity, name))
                self._index.setdefault(key, set()).add(entity.id)

    def _unindex(self, entity: Entity) -> None:
        for name in INDEXED_FIELDS:
            if hasattr(entity, name):
                self._index.get((entity.kind, name, getattr(entity, name)), set()).discard(
                    entity.id
                )


def _plain(value: Any) -> Any:
    """An entity field as JSON-native data."""
    if isinstance(value, StrEnum):
        return value.value
    if isinstance(value, tuple | list):
        return [_plain(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if value is None or isinstance(value, str | int | float | bool):
        return value
    raise TypeError(f"an entity field must be plain data, not {type(value).__name__}")


def _restore(value: Any, hint: Any) -> Any:
    """Undo :func:`_plain` for a field of the declared type."""
    origin = typing.get_origin(hint)
    if origin in (typing.Union, types.UnionType):
        options = [a for a in typing.get_args(hint) if a is not type(None)]
        if value is None or not options:
            return value
        return _restore(value, options[0])
    if origin is tuple:
        args = typing.get_args(hint)
        inner = args[0] if args else Any
        return tuple(_restore(v, inner) for v in value)
    if origin is dict:
        args = typing.get_args(hint)
        inner = args[1] if len(args) == 2 else Any
        return {k: _restore(v, inner) for k, v in value.items()}
    if isinstance(hint, type) and issubclass(hint, StrEnum):
        return hint(value)
    if hint is float and isinstance(value, int) and not isinstance(value, bool):
        return float(value)
    return value
