# SPDX-License-Identifier: Apache-2.0
"""The record writer: one batch per simulated instant (ARCHITECTURE §9).

After all the events at one simulated time have run, every resource that changed goes to the
FHIR server. The clock waits for it — the writer is a settle hook, and it returns only when the
server has the batch — and only then are the changes recorded as observable, which is what lets
the event stream publish them. So an agent never sees a record that lags the world for a
technical reason.

Three things come from measuring the server (findings, H1 check 1):

* a batch names each resource **once**, as it now is — the record view sees to that;
* a bundle is capped at about fifty entries, because beyond that each resource costs more;
* an instant that needs several bundles sends them **side by side**.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Protocol

from wardsim_kernel import EntryKind, Recorder, Visibility
from wardsim_record.view import RecordView, Written

BUNDLE_SIZE = 50
CONNECTIONS = 8


class RecordBackend(Protocol):
    """Where the record is sent."""

    def write(self, bundles: list[list[dict[str, Any]]]) -> dict[tuple[str, str], int]:
        """Write every bundle. Returns when the server has them all, with the version it gave
        each resource where it says (E14); raises if it refuses."""

    def clear(self) -> None:
        """Hold nothing: a new run begins with an empty record, so no agent sees the last
        run's (A13). Raises if it cannot be emptied."""


class MemoryBackend:
    """Keeps what was sent, for tests and for running the whole engine without a FHIR server."""

    def __init__(self) -> None:
        self.batches: list[list[list[dict[str, Any]]]] = []
        self.store: dict[tuple[str, str], dict[str, Any]] = {}
        #: How many times each resource was written here. Not given back as versions: agents'
        #: writes never reach this store, so its counts are not a server's (E14).
        self.versions: dict[tuple[str, str], int] = {}

    def clear(self) -> None:
        self.store.clear()
        self.versions.clear()

    def write(self, bundles: list[list[dict[str, Any]]]) -> dict[tuple[str, str], int]:
        self.batches.append(bundles)
        for bundle in bundles:
            keys = [(r["resourceType"], r["id"]) for r in bundle]
            if len(keys) != len(set(keys)):
                raise ValueError("a transaction may name a resource once")
            for resource in bundle:
                key = (resource["resourceType"], resource["id"])
                self.store[key] = resource
                self.versions[key] = self.versions.get(key, 0) + 1
        return {}


class NoServerBackend:
    """Sends nothing. For a run with no agents and nobody reading FHIR.

    The record still exists in full: in the record view, and in the run log. It can be loaded
    into a server later, when something needs to read it.
    """

    def write(self, bundles: list[list[dict[str, Any]]]) -> dict[tuple[str, str], int]:
        return {}

    def clear(self) -> None:
        return None


class FhirServerBackend:
    """Writes to a FHIR server as transactions of PUTs with engine-assigned ids."""

    def __init__(
        self,
        upsert: Callable[[list[dict[str, Any]]], dict[tuple[str, str], int] | None],
        empty: Callable[[], Any] | None = None,
    ) -> None:
        #: ``FHIRClient.upsert``, or anything with the same shape.
        self._upsert = upsert
        #: Empties the server and checks it is empty (``wardsim_fhir.wipe.empty_the_server``).
        self._empty = empty

    def clear(self) -> None:
        if self._empty is not None:
            self._empty()

    def write(self, bundles: list[list[dict[str, Any]]]) -> dict[tuple[str, str], int]:
        given: dict[tuple[str, str], int] = {}
        if len(bundles) == 1:
            given.update(self._upsert(bundles[0]) or {})  # one transaction: references resolve
            return given
        # More than one transaction. A server that checks references refuses a resource whose
        # target is in a transaction it has not committed yet, so what is referred to goes
        # first: layer by layer in sequence, and side by side within a layer.
        for layer in in_reference_order([r for bundle in bundles for r in bundle]):
            size = max(len(b) for b in bundles)
            chunks = [layer[i : i + size] for i in range(0, len(layer), size)]
            if len(chunks) == 1:
                given.update(self._upsert(chunks[0]) or {})
                continue
            with ThreadPoolExecutor(max_workers=min(CONNECTIONS, len(chunks))) as pool:
                # list() so that an exception from any bundle is raised here.
                for answer in pool.map(self._upsert, chunks):
                    given.update(answer or {})
        return given


def _references(value: Any) -> list[str]:
    """Every ``Type/id`` a resource refers to."""
    found: list[str] = []
    if isinstance(value, dict):
        reference = value.get("reference")
        if isinstance(reference, str):
            found.append(reference)
        for inner in value.values():
            found.extend(_references(inner))
    elif isinstance(value, list):
        for inner in value:
            found.extend(_references(inner))
    return found


def in_reference_order(resources: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Resources in layers: each layer refers only to earlier layers, or to nothing written now.

    A resource that refers to itself, or two that refer to each other, go in one layer together.
    """
    by_key = {f"{r['resourceType']}/{r['id']}": r for r in resources}
    needs = {
        key: {ref for ref in _references(r) if ref in by_key and ref != key}
        for key, r in by_key.items()
    }
    level: dict[str, int] = {}

    def depth(key: str, seen: tuple[str, ...]) -> int:
        if key in level:
            return level[key]
        if key in seen:
            return 0  # a cycle: break it here
        level[key] = 1 + max((depth(n, (*seen, key)) for n in needs[key]), default=-1)
        return level[key]

    for key in by_key:
        depth(key, ())
    layers: list[list[dict[str, Any]]] = [[] for _ in range(max(level.values(), default=-1) + 1)]
    for key, r in by_key.items():
        layers[level[key]].append(r)
    return [layer for layer in layers if layer]


class RecordWriter:
    """Sends what changed in an instant, then records it as observable."""

    def __init__(
        self,
        view: RecordView,
        backend: RecordBackend,
        recorder: Recorder,
        *,
        bundle_size: int = BUNDLE_SIZE,
    ) -> None:
        self.view = view
        self.backend = backend
        self.recorder = recorder
        self.bundle_size = bundle_size
        self.batches_sent = 0
        self.resources_sent = 0

    def flush(self, sim_time: float) -> bool:
        """The settle hook. True if anything was written that agents can observe."""
        changes = self.view.take_changes()
        if not changes:
            return False
        bundles = [
            [w.resource for w in changes[i : i + self.bundle_size]]
            for i in range(0, len(changes), self.bundle_size)
        ]
        try:
            given = self.backend.write(bundles) or {}  # the clock waits here
        except Exception:
            # Not written: kept, to be sent with the next batch or after a resume (E16). A
            # server that took some bundles of it takes them again unchanged.
            self.view.requeue(changes)
            raise
        self.batches_sent += 1
        self.resources_sent += len(changes)
        for written in changes:
            key = (str(written.resource["resourceType"]), str(written.resource["id"]))
            server = given.get(key)
            version = written.version
            if server is not None and server != written.version:
                self.view.acknowledge(key[0], key[1], server)  # the server counted otherwise
                version = server  # and the event says what the server gave (R1-7)
            self._record(written, version)
        return True

    def _record(self, written: Written, version: int) -> None:
        resource = written.resource
        self.recorder.record(
            EntryKind.RECORD,
            {
                "resourceType": resource["resourceType"],
                "id": resource["id"],
                # The server's version, so an agent can match it to what it reads (E14).
                "version": version,
                "resource": resource,
            },
            visibility=Visibility.OBSERVABLE,
            actor=written.author,
            cause=written.cause,
        )
