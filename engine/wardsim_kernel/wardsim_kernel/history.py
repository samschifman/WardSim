# SPDX-License-Identifier: Apache-2.0
"""Everything that ever existed in a run, read back from its log (H27).

Finished things leave the truth store once they are in the log, so the store holds only what is
live. The log holds every version of everything: this reads it back. It is for tools and tests
that look at a whole run after the fact; the running world never needs it.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from wardsim_kernel.recorder import EntryKind, LogEntry
from wardsim_kernel.truth import E, Entity


class History:
    """The last version of every entity a run's log mentions, removed or not."""

    def __init__(self, entries: Iterable[LogEntry | dict[str, Any]]) -> None:
        #: kind -> id -> the entity's last version, as plain data.
        self.last: dict[str, dict[str, dict[str, Any]]] = {}
        #: kind -> ids removed from the store, and not created again since.
        self.removed: dict[str, set[str]] = {}
        for entry in entries:
            data = entry.to_dict() if isinstance(entry, LogEntry) else entry
            if data.get("kind") != EntryKind.TRUTH.value:
                continue
            payload = data["payload"]
            kind, entity_id = payload.get("entityKind"), payload.get("entityId")
            if not kind or not entity_id:
                continue  # a note, not a change to an entity
            after = payload.get("after")
            if after is None:
                self.removed.setdefault(kind, set()).add(entity_id)
            else:
                self.last.setdefault(kind, {})[entity_id] = after
                self.removed.get(kind, set()).discard(entity_id)

    def all(self, entity_type: type[E]) -> list[E]:
        """Every entity of a type that ever existed, as last seen, in a stable order (by id)."""
        rows = self.last.get(entity_type.kind, {})
        return [entity_type.from_dict(rows[k]) for k in sorted(rows)]

    def get(self, entity_type: type[E], entity_id: str) -> E | None:
        row = self.last.get(entity_type.kind, {}).get(entity_id)
        return entity_type.from_dict(row) if row is not None else None

    def was_removed(self, entity: Entity) -> bool:
        return entity.id in self.removed.get(entity.kind, set())


def rough_state_at(
    entries: Iterable[LogEntry | dict[str, Any]], seq: int
) -> tuple[dict[str, dict[str, dict[str, Any]]], dict[tuple[str, str], dict[str, Any]]]:
    """The truth and the record as they stood after entry ``seq``, from the log alone (H37).

    A rough reducer — it reads from the first entry every time — whose only job is to prove the
    log holds enough to rebuild both. The view index (H45) replaces it. Returns the truth as
    kind -> id -> entity, and the record as (resource type, id) -> resource.
    """
    truth: dict[str, dict[str, dict[str, Any]]] = {}
    record: dict[tuple[str, str], dict[str, Any]] = {}
    for entry in entries:
        data = entry.to_dict() if isinstance(entry, LogEntry) else entry
        if int(data["seq"]) > seq:
            break
        payload = data["payload"]
        if data.get("kind") == EntryKind.TRUTH.value and payload.get("entityKind"):
            kind, entity_id = str(payload["entityKind"]), str(payload["entityId"])
            after = payload.get("after")
            if after is None:
                truth.get(kind, {}).pop(entity_id, None)
            else:
                truth.setdefault(kind, {})[entity_id] = after
        elif data.get("kind") == EntryKind.RECORD.value and "resource" in payload:
            resource = payload["resource"]
            record[(str(resource["resourceType"]), str(resource["id"]))] = resource
    return truth, record
