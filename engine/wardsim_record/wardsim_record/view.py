# SPDX-License-Identifier: Apache-2.0
"""The record view: the engine's own copy of the record.

Staff rules consult it without asking the FHIR server, and agent writes are folded into it. It
holds, for every resource, its latest content and its **version**, which is what lets the gateway
tell "nothing changed" from a change (findings, H1 check 2).

It also remembers which resources changed since the last batch was sent. Several changes to one
resource within an instant are **one write**: the server refuses a transaction that names a
resource twice (findings, H1 check 1).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Written:
    """One resource as it is about to be written, with who wrote it."""

    resource: dict[str, Any]
    version: int
    author: str
    #: The log entry this write follows from, if it was made while one was being applied (H37).
    cause: int | None = None


class RecordView:
    def __init__(self) -> None:
        self._resources: dict[tuple[str, str], dict[str, Any]] = {}
        self._versions: dict[tuple[str, str], int] = {}
        #: The version the server last acknowledged for each resource (E14): not the same as the
        #: count of changes here, because several changes in an instant are one write.
        self._server: dict[tuple[str, str], int] = {}
        self._changed: dict[tuple[str, str], str] = {}
        self._causes: dict[tuple[str, str], int] = {}
        #: While an agent's write is applied, its log entry: what is written meanwhile follows
        #: from it (H37).
        self.cause: int | None = None

    # ------------------------------------------------------------------ reading

    def get(self, resource_type: str, resource_id: str) -> dict[str, Any] | None:
        """The resource as the record has it, or ``None``. A copy: the record is not edited."""
        found = self._resources.get((resource_type, resource_id))
        return copy.deepcopy(found) if found is not None else None

    def version(self, resource_type: str, resource_id: str) -> int:
        """The version the record holds; zero if it has never been written."""
        return self._versions.get((resource_type, resource_id), 0)

    def server_version(self, resource_type: str, resource_id: str) -> int:
        """The version the server holds, as last acknowledged; zero if never written there."""
        return self._server.get((resource_type, resource_id), 0)

    def acknowledge(self, resource_type: str, resource_id: str, version: int) -> None:
        """The server has a write of this resource, as this version (E14)."""
        self._server[(resource_type, resource_id)] = version

    def all(self, resource_type: str | None = None) -> list[dict[str, Any]]:
        return [
            copy.deepcopy(r)
            for (kind, _), r in sorted(self._resources.items())
            if resource_type is None or kind == resource_type
        ]

    def __len__(self) -> int:
        return len(self._resources)

    # ------------------------------------------------------------------ writing

    def put(self, resource: dict[str, Any], author: str = "") -> bool:
        """Write a resource into the record, replacing what is there. False if nothing changed."""
        key = (str(resource["resourceType"]), str(resource["id"]))
        clean = {k: v for k, v in resource.items() if k != "meta"}
        if self._resources.get(key) == clean:
            return False
        self._resources[key] = copy.deepcopy(clean)
        self._versions[key] = self._versions.get(key, 0) + 1
        self._changed[key] = author
        if self.cause is not None:
            self._causes[key] = self.cause
        return True

    def merge(self, resource: dict[str, Any], author: str = "") -> bool:
        """Lay fields over what the record holds for this resource, keeping the rest."""
        key = (str(resource["resourceType"]), str(resource["id"]))
        merged = _deep_merge(self._resources.get(key, {}), resource)
        return self.put(merged, author)

    def fold_in(self, resource: dict[str, Any], version: int) -> bool:
        """Take in a resource that is already on the server — an agent's write.

        It is not queued for sending. False if the server's version is one already taken in,
        which means the write changed nothing, or reached here twice (E14, A14).
        """
        key = (str(resource["resourceType"]), str(resource["id"]))
        if version <= self._server.get(key, 0):
            return False
        self._resources[key] = {k: v for k, v in copy.deepcopy(resource).items() if k != "meta"}
        self._versions[key] = self._versions.get(key, 0) + 1
        self._server[key] = version
        self._changed.pop(key, None)
        return True

    def forget(self, resource_type: str, resource_id: str) -> None:
        """A resource deleted on the server by an agent."""
        key = (resource_type, resource_id)
        self._resources.pop(key, None)
        self._versions[key] = self._versions.get(key, 0) + 1
        self._server[key] = self._server.get(key, 0) + 1  # a delete is a version on the server
        self._changed.pop(key, None)

    # --------------------------------------------------------------- the batch

    def take_changes(self) -> list[Written]:
        """Every resource changed since the last call, once each, as it now is."""
        changed, self._changed = self._changed, {}
        causes, self._causes = self._causes, {}
        written = []
        for key, author in sorted(changed.items()):
            if key not in self._resources:
                continue
            # The version the server will give it: one more than it holds, since every write
            # here changes the resource (E14). Known without asking, so a replay with no server
            # logs the same; the server's answer corrects it if ever it differs.
            planned = self._server.get(key, 0) + 1
            self._server[key] = planned
            written.append(
                Written(copy.deepcopy(self._resources[key]), planned, author, causes.get(key))
            )
        return written

    def requeue(self, written: list[Written]) -> None:
        """Changes the server did not take: to be sent again (E16), unless changed since."""
        for w in written:
            key = (str(w.resource["resourceType"]), str(w.resource["id"]))
            if self._server.get(key) == w.version:
                self._server[key] = w.version - 1  # it never got there
            self._changed.setdefault(key, w.author)
            if w.cause is not None:
                self._causes.setdefault(key, w.cause)

    def pending(self) -> int:
        return len(self._changed)

    def mark_all_changed(self) -> None:
        """Have the whole record sent again: a run that starts from a snapshot begins with a
        record server that holds none of it."""
        self._server.clear()  # its versions start again
        for key in self._resources:
            self._changed.setdefault(key, "")

    # ---------------------------------------------------------------- snapshots

    def dump(self) -> dict[str, Any]:
        return {
            "resources": [
                {
                    "resource": self._resources[key],
                    "version": self._versions[key],
                    "server": self._server.get(key, 0),
                }
                for key in sorted(self._resources)
            ]
        }

    def load(self, data: dict[str, Any]) -> None:
        self._resources.clear()
        self._versions.clear()
        self._server.clear()
        self._changed.clear()
        for row in data.get("resources", []):
            resource = row["resource"]
            key = (str(resource["resourceType"]), str(resource["id"]))
            self._resources[key] = resource
            self._versions[key] = int(row["version"])
            self._server[key] = int(row.get("server", row["version"]))


def _deep_merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out
