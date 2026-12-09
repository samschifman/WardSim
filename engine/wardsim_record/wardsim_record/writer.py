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

    def write(self, bundles: list[list[dict[str, Any]]]) -> None:
        """Write every bundle. Returns when the server has them all; raises if it refuses."""


class MemoryBackend:
    """Keeps what was sent, for tests and for running the whole engine without a FHIR server."""

    def __init__(self) -> None:
        self.batches: list[list[list[dict[str, Any]]]] = []
        self.store: dict[tuple[str, str], dict[str, Any]] = {}

    def write(self, bundles: list[list[dict[str, Any]]]) -> None:
        self.batches.append(bundles)
        for bundle in bundles:
            keys = [(r["resourceType"], r["id"]) for r in bundle]
            if len(keys) != len(set(keys)):
                raise ValueError("a transaction may name a resource once")
            for resource in bundle:
                self.store[(resource["resourceType"], resource["id"])] = resource


class NoServerBackend:
    """Sends nothing. For a run with no agents and nobody reading FHIR.

    The record still exists in full: in the record view, and in the run log. It can be loaded
    into a server later, when something needs to read it.
    """

    def write(self, bundles: list[list[dict[str, Any]]]) -> None:
        return None


class FhirServerBackend:
    """Writes to a FHIR server as transactions of PUTs with engine-assigned ids."""

    def __init__(self, upsert: Callable[[list[dict[str, Any]]], None]) -> None:
        #: ``FHIRClient.upsert``, or anything with the same shape.
        self._upsert = upsert

    def write(self, bundles: list[list[dict[str, Any]]]) -> None:
        if len(bundles) == 1:
            self._upsert(bundles[0])
            return
        with ThreadPoolExecutor(max_workers=min(CONNECTIONS, len(bundles))) as pool:
            # list() so that an exception from any bundle is raised here.
            list(pool.map(self._upsert, bundles))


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
        self.backend.write(bundles)  # the clock waits here
        self.batches_sent += 1
        self.resources_sent += len(changes)
        for written in changes:
            self._record(written)
        return True

    def _record(self, written: Written) -> None:
        resource = written.resource
        self.recorder.record(
            EntryKind.RECORD,
            {
                "resourceType": resource["resourceType"],
                "id": resource["id"],
                "version": written.version,
                "resource": resource,
            },
            visibility=Visibility.OBSERVABLE,
            actor=written.author,
        )
