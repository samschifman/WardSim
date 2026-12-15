# SPDX-License-Identifier: Apache-2.0
"""The event stream: every observable change reaches agents, and nothing internal ever does.

The publisher listens to the run log. An entry marked **observable** becomes a CloudEvent on the
bus; an entry marked **internal** is never published — that one test is the whole of the wall
between truth and record on this side (ARCHITECTURE §5.4, §10.2).

Events are published in the order they were recorded, and the publish is awaited, so an agent
never receives two events out of order and never sees an event before the record that carries it
is on the FHIR server (the record writer records an entry only once its batch is written).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Protocol

from wardsim_contracts.cloud_events import (
    CloudEvent,
    CloudEventType,
    record_subject,
    timer_subject,
)

from wardsim_kernel import EntryKind, LogEntry, Visibility

from .host import EngineHost


class Bus(Protocol):
    def publish_sync(self, subject: str, data: bytes) -> None: ...


class EventPublisher:
    """Turns observable log entries into CloudEvents on the bus."""

    def __init__(self, bus: Bus, host: EngineHost) -> None:
        self._bus = bus
        self._host = host
        self.published = 0
        #: Events the bus would not take (A6): counted, and said in the run log.
        self.dropped = 0
        #: Each agent write's log entry -> the gateway's id for it, and when (H37). What a write
        #: causes is written in the moment it is applied, so earlier moments are let go (A12).
        self._writes: dict[int, tuple[str, float]] = {}
        host.add_entry_listener(self.on_entry)

    def on_entry(self, entry: LogEntry) -> None:
        if self._writes and min(t for _, t in self._writes.values()) < entry.sim_time:
            self._writes = {k: v for k, v in self._writes.items() if v[1] >= entry.sim_time}
        if entry.kind is EntryKind.AGENT_REQUEST and entry.payload.get("requestId"):
            self._writes[entry.seq] = (str(entry.payload["requestId"]), entry.sim_time)
        if entry.visibility is not Visibility.OBSERVABLE:
            return  # the wall: internal entries stay inside
        built = self.envelope(entry)
        if built is None:
            return
        subject, event = built
        try:
            self._bus.publish_sync(subject, event.model_dump_json(exclude_none=True).encode())
        except Exception as exc:
            # The run does not stop for its bus (A6); that agents missed this is in the log.
            self.dropped += 1
            kernel = self._host.kernel
            if kernel is not None and self.dropped == 1:
                kernel.record_run_event("events_not_published", seq=entry.seq, reason=str(exc))
            return
        self.published += 1

    def envelope(self, entry: LogEntry) -> tuple[str, CloudEvent] | None:
        """The bus subject and the CloudEvent for an observable entry."""
        run_id = self._host.run_id or ""
        common: dict[str, Any] = {
            "id": f"evt-{run_id}-{entry.seq}",
            "source": f"wardsim/run/{run_id}",
            "time": self._host.sim_datetime(entry.sim_time).isoformat(),
            "walltime": datetime.fromtimestamp(entry.wall_time, tz=UTC).isoformat(),
            "runid": run_id,
            "sequence": str(entry.seq),
        }
        if entry.cause is not None and entry.cause in self._writes:
            common["causedby"] = self._writes[entry.cause][0]
        if entry.kind is EntryKind.RECORD and entry.payload.get("deleted"):
            kind, rid = str(entry.payload["resourceType"]), str(entry.payload["id"])
            event = CloudEvent(
                type=CloudEventType.RECORD_DELETED,
                subject=f"{kind}/{rid}",
                data={"resourceType": kind, "id": rid},
                **common,
            )
            return record_subject(kind, False, None, deleted=True), event
        if entry.kind is EntryKind.RECORD:
            resource = entry.payload["resource"]
            created = int(entry.payload.get("version", 1)) == 1
            event = CloudEvent(
                type=CloudEventType.RECORD_CREATED if created else CloudEventType.RECORD_UPDATED,
                subject=f"{resource['resourceType']}/{resource['id']}",
                data=resource,
                **common,
            )
            record = self._host.record
            unit = unit_of(resource, record.get if record is not None else None)
            return record_subject(resource["resourceType"], created, unit), event
        if entry.kind is EntryKind.TIMER:
            event = CloudEvent(
                type=CloudEventType.TIMER_FIRED,
                subject=str(entry.payload["topic"]),
                datacontenttype="application/json",
                data=dict(entry.payload),
                **common,
            )
            return timer_subject(str(entry.payload["topic"])), event
        return None


Lookup = Callable[[str, str], dict[str, Any] | None]


def subject_of(host: EngineHost, entry: LogEntry) -> str | None:
    """The bus subject an observable entry is published on, or None (part 4, H79: what the
    clock compares with what is followed)."""
    if entry.kind is EntryKind.RECORD and entry.payload.get("deleted"):
        return record_subject(str(entry.payload["resourceType"]), False, None, deleted=True)
    if entry.kind is EntryKind.RECORD:
        resource = entry.payload["resource"]
        created = int(entry.payload.get("version", 1)) == 1
        record = host.record
        unit = unit_of(resource, record.get if record is not None else None)
        return record_subject(resource["resourceType"], created, unit)
    if entry.kind is EntryKind.TIMER:
        return timer_subject(str(entry.payload["topic"]))
    return None


def unit_of(resource: dict[str, Any], lookup: Lookup | None = None) -> str | None:
    """The unit a record resource belongs to, where the record says so.

    A resource may point at a unit or at a place within one; with ``lookup`` (the record), a
    place is followed up to its unit.
    """

    def target(reference: Any) -> str | None:
        ref = reference.get("reference") if isinstance(reference, dict) else None
        return (
            ref.split("/", 1)[1] if isinstance(ref, str) and ref.startswith("Location/") else None
        )

    def unit_for(location_id: str | None) -> str | None:
        if location_id is None or location_id.startswith("site-"):
            return None
        found = lookup("Location", location_id) if lookup else None
        parent = target(found.get("partOf")) if found else None
        if parent is not None and not parent.startswith("site-"):
            return parent  # it was a place; this is its unit
        return location_id

    kind = resource.get("resourceType")
    if kind == "Location":
        parent = target(resource.get("partOf"))
        if parent is None or parent.startswith("site-"):
            return None if str(resource.get("id", "")).startswith("site-") else resource.get("id")
        return parent
    location = resource.get("location")
    if isinstance(location, list) and location:
        first = location[0]
        return unit_for(target(first.get("location", first) if isinstance(first, dict) else first))
    return unit_for(target(location))
