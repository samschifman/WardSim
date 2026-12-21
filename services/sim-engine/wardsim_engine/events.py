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

import weakref
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Protocol

from wardsim_contracts.cloud_events import (
    CloudEvent,
    CloudEventType,
    record_subject,
    timer_subject,
)
from wardsim_record.view import RecordView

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
            forget_deleted(self._host.record, kind, rid)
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
            unit = record_unit(self._host.record, resource)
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
        kind, rid = str(entry.payload["resourceType"]), str(entry.payload["id"])
        forget_deleted(host.record, kind, rid)
        return record_subject(kind, False, None, deleted=True)
    if entry.kind is EntryKind.RECORD:
        resource = entry.payload["resource"]
        created = int(entry.payload.get("version", 1)) == 1
        unit = record_unit(host.record, resource)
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


# ------------------------------------------------- a resource filed by its patient's unit


def _reference_id(reference: Any, kind: str) -> str | None:
    """The id a reference names, when it names a resource of ``kind``."""
    if isinstance(reference, list):  # DocumentReference.context.encounter repeats
        reference = reference[0] if reference else None
    ref = reference.get("reference") if isinstance(reference, dict) else None
    prefix = f"{kind}/"
    return ref[len(prefix) :] if isinstance(ref, str) and ref.startswith(prefix) else None


class PatientUnits:
    """Where the record says each patient lies: their encounters in progress that name a place,
    by unit, kept as Encounter writes pass (WardLab request 6, 0.10.1). Read from the record
    only, never the truth: if the record is behind, so is this. Seeded once from the record, so a
    publisher that starts mid-run knows what was written before it."""

    def __init__(self, record: RecordView) -> None:
        #: patient -> encounter id -> (period start, order seen, unit)
        self._open: dict[str, dict[str, tuple[str, int, str]]] = {}
        self._seen = 0
        for encounter in record.all("Encounter"):
            self.note(encounter, record.get)

    def note(self, encounter: dict[str, Any], lookup: Lookup) -> None:
        """Take in an Encounter as the record now has it."""
        patient = _reference_id(encounter.get("subject"), "Patient")
        if patient is None:
            return
        rid = str(encounter.get("id"))
        held = self._open.setdefault(patient, {})
        unit = unit_of(encounter, lookup) if encounter.get("status") == "in-progress" else None
        if unit is None:
            held.pop(rid, None)
        else:
            self._seen += 1
            start = str((encounter.get("period") or {}).get("start") or "")
            held[rid] = (start, self._seen, unit)
        if not held:
            self._open.pop(patient, None)

    def forget(self, encounter_id: str) -> None:
        """An Encounter deleted from the record."""
        for patient, held in list(self._open.items()):
            if held.pop(encounter_id, None) is not None and not held:
                self._open.pop(patient, None)

    def unit(self, patient: str) -> str | None:
        """The unit of the patient's newest encounter in progress that names a place."""
        held = self._open.get(patient)
        return max(held.values())[2] if held else None


_UNITS: weakref.WeakKeyDictionary[RecordView, PatientUnits] = weakref.WeakKeyDictionary()


def _patient_units(record: RecordView) -> PatientUnits:
    found = _UNITS.get(record)
    if found is None:
        found = _UNITS[record] = PatientUnits(record)
    return found


def forget_deleted(record: RecordView | None, kind: str, rid: str) -> None:
    if record is not None and kind == "Encounter" and record in _UNITS:
        _UNITS[record].forget(rid)


def record_unit(record: RecordView | None, resource: dict[str, Any]) -> str | None:
    """The unit an event about ``resource`` is filed under, as the record says (0.10.1).

    A resource that names a place of its own is filed by it, as before (:func:`unit_of`). One
    that names none is filed by its encounter (``encounter``, or ``context.encounter``) if that
    names a place, else by its patient (``subject`` or ``for``): the unit of the patient's newest
    encounter in progress that names a place. With none of these, by no unit (``_``).
    """
    lookup = record.get if record is not None else None
    unit = unit_of(resource, lookup)
    if record is None:
        return unit
    units = _patient_units(record)
    if resource.get("resourceType") == "Encounter":
        units.note(resource, record.get)
        return unit
    if unit is not None or "location" in resource:
        return unit
    context = resource.get("context")
    encounter_id = _reference_id(resource.get("encounter"), "Encounter") or (
        _reference_id(context.get("encounter"), "Encounter") if isinstance(context, dict) else None
    )
    if encounter_id is not None:
        encounter = record.get("Encounter", encounter_id)
        found = unit_of(encounter, record.get) if encounter is not None else None
        if found is not None:
            return found
    patient = _reference_id(resource.get("subject"), "Patient") or _reference_id(
        resource.get("for"), "Patient"
    )
    return units.unit(patient) if patient is not None else None
