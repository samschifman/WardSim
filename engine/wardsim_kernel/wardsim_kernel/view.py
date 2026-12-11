# SPDX-License-Identifier: Apache-2.0
"""The view index of a run bundle (H45; ``VIEWER_DESIGN.md`` §7.2; ``ARCHITECTURE.md`` §11).

A ``view/`` folder beside the log, built from the log alone by a pure function, so a finished run
can be opened at any moment without replaying it from the start. Deleting it loses nothing:
``wardsim run index <bundle>`` builds it again, byte for byte.

Format version :data:`VIEW_FORMAT`::

    view/
      index.json              the format, the run, its span, which hour holds which entries,
                              which hours have a keyframe, and the units
      chunks/<h>.json         the log entries of simulated hour ``h``, in order; a record write
                              keeps its resource type, id and version and points at its body
      keys/<h>.json           the state at the start of hour ``h``, every ``keyEveryHours``
                              hours: the live truth, kind -> id -> entity, and the record as
                              "Type/id" -> [hour, seq] of the write that holds its body
      record/<h>.json         the body of every record write made in hour ``h``, by seq —
                              each version stored once; keys and chunks only point at it
      series.json             places held, by unit and kind, every five minutes
      catalogue.json          what exists in the run and does not move: units, places, people,
                              devices, each with the reference of its FHIR resource
      layout.json             how the hospital is drawn, as it was for the run (H48), if the
                              bundle kept it
      measures.json           the run's measures as the engine wrote them (H52), if it did
      disruptions.json        every disruption entry of the run, whole (H52)
      subjects/<shard>.json   for each patient (or other subject), the hours with an entry
      people/<shard>.json     about it; ``shard`` is the first two hex digits of the SHA-256 of
      devices/<shard>.json    the id. A whole history is read from the one shard and the
      units/<shard>.json      chunks it names

Only the truth that is live goes in a key: the world retires what is finished (H27), so a key
stays the size of the hospital, not of the run. Logs older than format 2 (H37) lack what the
index needs, and are refused.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from wardsim_kernel.bundle import LOG, BundleError, Provenance, canonical_json

#: The view index's own format. Change it whenever a file's shape changes.
VIEW_FORMAT = 2
#: The oldest log format the index can be built from: ``involves`` arrived in format 2 (H37).
MIN_LOG_FORMAT = 2
VIEW = "view"
HOUR = 3600.0
#: Simulated hours between keyframes.
KEY_EVERY_HOURS = 6
#: Resolution of the overview series, in simulated seconds.
SERIES_STEP = 300.0
LOOKUPS = {"subject": "subjects", "people": "people", "devices": "devices", "units": "units"}

# Reading a view index's files is the contract between the engine and the API (A7).
from wardsim_contracts.view_index import OPEN  # noqa: E402

OPEN_FLUSH_SECONDS = 1.0

_UNSAFE = re.compile(r"[^A-Za-z0-9\-.]")


def record_id(entity_id: str) -> str:
    """The record's id for an entity: the same rule the documenter uses (``wardsim_record.ids``)."""
    safe = _UNSAFE.sub("-", entity_id)
    if len(safe) <= 64:
        return safe
    return f"{safe[:53]}-{hashlib.sha256(entity_id.encode()).hexdigest()[:10]}"


def _bed_status(place: dict[str, Any]) -> str:
    """What a place's Location should say of it: held O, free and staffed U, free and not C."""
    if place.get("status") == "held":
        return "O"
    return "U" if place.get("staffed", True) is not False else "C"


def shard(identifier: str) -> str:
    return hashlib.sha256(identifier.encode()).hexdigest()[:2]


def hour_of(sim_time: float) -> int:
    return int(sim_time // HOUR)


def _write(path: Path, data: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = canonical_json(data)
    path.write_text(text, encoding="utf-8")
    return len(text)


def _entries(bundle: Path, torn: list[int] | None = None) -> Iterator[dict[str, Any]]:
    """Every entry of a bundle's log. A last line cut short — the usual state of a log after a
    crash — is left out, and its line number put in ``torn``; one cut short anywhere else is an
    error, because what follows it would be read wrongly (A4)."""
    with (bundle / LOG).open(encoding="utf-8") as fh:
        pending: tuple[int, str] | None = None
        for number, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            if pending is not None:
                yield _parse(*pending)
            pending = (number, line)
        if pending is not None:
            try:
                yield json.loads(pending[1])
            except ValueError:
                if torn is None:
                    raise BundleError(f"the log's last line ({pending[0]}) is cut short") from None
                torn.append(pending[0])


def _parse(number: int, line: str) -> dict[str, Any]:
    try:
        entry: dict[str, Any] = json.loads(line)
    except ValueError:
        raise BundleError(f"line {number} of the log is not whole; the log is damaged") from None
    return entry


class LiveBuilder:
    """The view index of a run still being written (H47), fed one entry at a time as the log is
    made. Chunks, keys and record bodies go to disk as each hour closes, with a partial
    ``index.json``; :meth:`now` is the state as of the last entry. When the run closes,
    :func:`build` writes the finished index from the log, replacing this one."""

    def __init__(self, bundle: Path, run_id: str, *, key_every_hours: int = KEY_EVERY_HOURS):
        target = Path(bundle) / VIEW
        if target.exists():
            shutil.rmtree(target)
        self._builder = _Builder(target, key_every_hours, run_id=run_id, live=True)
        if (Path(bundle) / "layout.json").is_file():
            # How to draw the hospital is known before the first entry (H56).
            shutil.copyfile(Path(bundle) / "layout.json", target / "layout.json")
        provenance_path = Path(bundle) / "manifest.json"
        if provenance_path.is_file():
            provenance = Provenance.from_dict(json.loads(provenance_path.read_text()))
            _begin(self._builder, Path(bundle), provenance)
        # On disk before the first hour closes, so a watcher can open the run at once (H56).
        _write(target / "index.json", {**self._builder._index(run_id), "live": True})

    def take(self, entry: dict[str, Any]) -> dict[str, Any]:
        return self._builder.take(entry)

    def now(self) -> dict[str, Any]:
        return self._builder.now()

    def flush(self) -> None:
        self._builder.flush_open()


def _begin(builder: _Builder, bundle: Path, provenance: Provenance) -> None:
    """What a builder needs before the first entry: the seed, the calendar moment simulated
    time 0 stands for, and — for a run from a snapshot — the truth it started with (A2)."""
    builder.seed = provenance.seed
    start = (provenance.manifest or {}).get("start")
    origin = float((provenance.started_from or {}).get("simTime") or 0.0)
    if start is not None and origin:
        # The manifest's start is when the run begins, which is the snapshot's moment, not
        # simulated time 0: the warm-up's time is not counted twice (A21).
        from datetime import datetime, timedelta

        start = (datetime.fromisoformat(str(start)) - timedelta(seconds=origin)).isoformat()
    builder.start = str(start) if start is not None else None
    snapshot = bundle / "snapshots" / "start.json"
    if provenance.started_from and snapshot.is_file():
        builder.seed_from(json.loads(snapshot.read_text()))


def build(bundle: Path, *, key_every_hours: int = KEY_EVERY_HOURS) -> dict[str, Any]:
    """Build ``view/`` for a bundle from its log, replacing any there. Returns what was written:
    file counts and sizes, for the record. Refuses a log older than format 2."""
    bundle = Path(bundle)
    provenance = Provenance.from_dict(json.loads((bundle / "manifest.json").read_text()))
    if provenance.log_format < MIN_LOG_FORMAT:
        raise BundleError(
            f"this run's log is format {provenance.log_format}; the view index needs format "
            f"{MIN_LOG_FORMAT} or later (H37), which records what each entry involves. "
            "It is not guessed: run the scenario again to get a bundle that can be indexed."
        )
    # Built beside the old index and put in its place only once whole: a build that fails
    # leaves the index that was there (A4).
    final = bundle / VIEW
    target = bundle / f"{VIEW}.building"
    if target.exists():
        shutil.rmtree(target)
    builder = _Builder(target, key_every_hours)
    if (bundle / "strips.json").is_file():
        builder.use_strips(json.loads((bundle / "strips.json").read_text()))
    _begin(builder, bundle, provenance)
    torn: list[int] = []
    try:
        for entry in _entries(bundle, torn):
            builder.take(entry)
        summary = builder.finish(provenance.run_id)
        if (bundle / "layout.json").is_file():
            # The layout as it was for the run (H48), as the engine kept it in the bundle.
            shutil.copyfile(bundle / "layout.json", target / "layout.json")
        if (bundle / "measures.json").is_file():
            # The run's own measures (H52), for a unit's record and the measures panel.
            shutil.copyfile(bundle / "measures.json", target / "measures.json")
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    old = bundle / f"{VIEW}.old"
    if old.exists():
        shutil.rmtree(old)
    if final.exists():
        final.rename(old)
    target.rename(final)
    shutil.rmtree(old, ignore_errors=True)
    if torn:
        summary["tornLastLine"] = torn[0]
    return summary


class _Builder:
    def __init__(
        self, target: Path, key_every_hours: int, *, run_id: str = "", live: bool = False
    ) -> None:
        self.target = target
        #: Live (H47): a run still being written. Each closed hour also rewrites a partial
        #: ``index.json`` marked ``"live": true``, so what is on disk can be opened already.
        self.live = live
        self.run_id = run_id
        #: What the header needs to name the run and tell the time (H48): its seed, and the
        #: calendar moment simulated time 0 stands for.
        self.seed: int | None = None
        self.start: str | None = None
        self.key_every = key_every_hours
        self.truth: dict[str, dict[str, dict[str, Any]]] = {}
        self.record: dict[str, list[Any]] = {}
        self.hour = 0
        self.chunk: list[dict[str, Any]] = []
        self.bodies: dict[str, Any] = {}
        self.hours: list[list[int]] = []
        self.keys: list[int] = []
        self.lookups: dict[str, dict[str, set[int]]] = {
            name: defaultdict(set) for name in LOOKUPS.values()
        }
        self.catalogue: dict[str, dict[str, dict[str, Any]]] = {
            "places": {},
            "people": {},
            "devices": {},
        }
        self.units: set[str] = set()
        #: Every disruption entry (H52): few, and wanted whole by a unit's record and the timeline.
        self.disruptions: list[dict[str, Any]] = []
        #: A patient's record id -> their id in the truth, so a record write can be found by the
        #: patient it is about (H52): the log does not say, the resource does.
        self.patients: dict[str, str] = {}
        #: Record ids of staff, devices and places -> their ids in the truth (A8): a record
        #: write about one is found by its lookup.
        self.people_ids: dict[str, str] = {}
        self.device_ids: dict[str, str] = {}
        self.place_ids: dict[str, tuple[str, str]] = {}
        self.held: dict[str, tuple[str, str]] = {}
        self.level: dict[tuple[str, str], int] = defaultdict(int)
        self.series: dict[tuple[str, str], list[int]] = {}
        self.series_upto = 0.0
        #: Record behind (H53): what each place's Location last said of it (O, U or C), to count
        #: every five minutes the places whose record says other than the truth.
        self.location_says: dict[str, str] = {}
        self.behind: list[int] = []
        #: The overview strips (H54), as the engine resolved them in the bundle's strips.json:
        #: occupancy, queue and count, every five minutes; and activity, agents' writes and shift
        #: changes, counted over each five minutes.
        self.strips: list[dict[str, Any]] = []
        self.strip_values: list[list[int]] = []
        self.case_chain: dict[str, str] = {}
        self.waiting_steps: dict[str, tuple[str, str, str]] = {}
        self.counted: dict[int, int] = defaultdict(int)
        self.activity: list[int] = []
        self.agents: list[int] = []
        self.shifts: list[int] = []
        self._activity = 0
        self._agents = 0
        self._shifts = 0
        self.end = 0.0
        #: Where the run's simulated time begins: 0, or the moment of the snapshot it started
        #: from (A2, A21).
        self.origin = 0.0
        self.first_seq: int | None = None
        self.last_seq = 0
        self.sizes: dict[str, int] = defaultdict(int)
        self.largest = 0
        #: Live: the hour still open, appended to ``open/<hour>.ndjson`` as it is made and
        #: flushed every second, so a watcher joins from files and the observer stream can be
        #: resumed from them (A1, A7). Removed once the hour is closed into its chunk.
        self._open: Any = None
        self._open_hour = -1
        self._flushed = 0.0
        self._key(0)
        if self.live:
            _write(self.target / "index.json", {**self._index(self.run_id), "live": True})

    # --------------------------------------------------------------------- taking

    def take(self, entry: dict[str, Any]) -> dict[str, Any]:
        """Take the next log entry. Returns it as a chunk holds it."""
        sim, seq = float(entry["simTime"]), int(entry["seq"])
        resource_body: dict[str, Any] | None = None
        while hour_of(sim) > self.hour:
            self._close_hour()
            self.hour += 1
            if self.hour % self.key_every == 0:
                self._key(self.hour)
        self._sample(sim)
        self.end = max(self.end, sim)
        self._activity += 1
        if str(entry.get("kind", "")).startswith("agent"):
            self._agents += 1
        self.first_seq = seq if self.first_seq is None else self.first_seq
        self.last_seq = seq
        payload = entry.get("payload") or {}
        kind = entry.get("kind")
        if kind == "truth" and payload.get("entityKind"):
            self._truth(payload)
        elif kind == "record" and "resource" in payload:
            resource = payload["resource"]
            resource_body = resource
            address = f"{resource['resourceType']}/{resource['id']}"
            self.bodies[str(seq)] = resource
            subject_of = self._patient_of(resource)
            self.record[address] = [self.hour, seq, subject_of]
            if resource.get("resourceType") == "Location" and resource.get("operationalStatus"):
                code = str((resource.get("operationalStatus") or {}).get("code") or "")
                self.location_says[str(resource.get("id"))] = code
            entry = {**entry, "payload": {k: v for k, v in payload.items() if k != "resource"}}
            entry["payload"]["address"] = address
            if subject_of:
                # The patient it is about, for the reducers (format 2).
                entry["payload"]["about"] = subject_of
            found = self._involves_of([resource])
            if found:
                entry["payload"]["involves"] = {**found, **(payload.get("involves") or {})}
            payload = entry["payload"]
        elif str(kind or "").startswith("agent") and payload.get("changes"):
            # What an agent's write was about, so it is in each thing's history (A8).
            touched = [
                r
                for change in payload["changes"]
                for r in (change.get("after"), change.get("before"))
                if isinstance(r, dict)
            ]
            found = self._involves_of(touched)
            if found:
                payload = {**payload, "involves": {**found, **(payload.get("involves") or {})}}
                entry = {**entry, "payload": payload}
        elif kind == "record" and payload.get("deleted"):
            # Deleted by an agent (A17): gone from the record from here on.
            address = f"{payload['resourceType']}/{payload['id']}"
            self.record.pop(address, None)
            entry = {**entry, "payload": {**payload, "address": address}}
            payload = entry["payload"]
        if kind == "disruption":
            self.disruptions.append(entry)
        if kind == "truth" and payload.get("event") == "point":
            for i, strip in enumerate(self.strips):
                if (
                    strip.get("form") == "count"
                    and strip.get("point") == payload.get("point")
                    and strip.get("unit") == payload.get("unit")
                ):
                    self.counted[i] += 1
        involves = payload.get("involves") or {}
        for key, name in LOOKUPS.items():
            value = involves.get(key)
            for identifier in [value] if isinstance(value, str) else value or []:
                self.lookups[name][str(identifier)].add(self.hour)
        self.chunk.append(entry)
        if self.live:
            self._append_open(entry, resource_body)
        return entry

    def _append_open(self, entry: dict[str, Any], body: dict[str, Any] | None) -> None:
        import time

        if self._open is None or self._open_hour != self.hour:
            if self._open is not None:
                self._open.close()
            path = self.target / OPEN / f"{self.hour}.ndjson"
            path.parent.mkdir(parents=True, exist_ok=True)
            self._open = path.open("a", encoding="utf-8")
            self._open_hour = self.hour
        line: dict[str, Any] = {"entry": entry}
        if body is not None:
            line["body"] = body
        self._open.write(json.dumps(line, separators=(",", ":")) + "\n")
        now = time.monotonic()
        if now - self._flushed >= OPEN_FLUSH_SECONDS:
            self._open.flush()
            self._flushed = now

    def flush_open(self) -> None:
        """Push what the open hour holds to disk now."""
        if self._open is not None:
            self._open.flush()

    def seed_from(self, snapshot: dict[str, Any]) -> None:
        """Begin from the truth a run started with (A2): a run from a snapshot loads it without
        a log entry for each thing, so the index takes it from the snapshot the bundle keeps.
        Its first keyframe is the snapshot's moment; the record is re-sent, and so logged, as
        the run begins."""
        origin = float(snapshot.get("simTime", 0.0))
        for kind, rows in sorted((snapshot.get("truth") or {}).get("entities", {}).items()):
            for data in rows:
                self._truth({"entityKind": kind, "entityId": str(data["id"]), "after": data})
        (self.target / "keys" / "0.json").unlink(missing_ok=True)
        self.keys = []
        self.hour = hour_of(origin)
        self.origin = origin
        self._sample(origin)
        self._key(self.hour)

    def use_strips(self, strips: list[dict[str, Any]]) -> None:
        self.strips = strips
        self.strip_values = [[] for _ in strips]

    def now(self) -> dict[str, Any]:
        """Where the run is (H47; A1): the hour still open, the last entry and its time. A
        watcher reads the rest from files — the partial index for closed hours, and the
        observer stream from where they stop, which the API fills from ``open/<hour>.ndjson``
        — so nothing the size of the hospital goes over the bus."""
        self.flush_open()
        return {"hour": self.hour, "seq": self.last_seq, "simTime": self.end}

    def _involves_of(self, resources: list[dict[str, Any]]) -> dict[str, Any]:
        """Who and what record resources are about, as lookups name them (A8): the patient,
        and staff, devices and places — the resource itself, an appointment's participants, and
        the people a resource names as its owner, performer or requester."""
        subject: str | None = None
        people: set[str] = set()
        devices: set[str] = set()
        units: set[str] = set()

        def reference(value: Any) -> None:
            nonlocal subject
            ref = value.get("reference") if isinstance(value, dict) else None
            if not isinstance(ref, str) or "/" not in ref:
                return
            kind, _, rid = ref.partition("/")
            if kind == "Patient" and subject is None:
                subject = self.patients.get(rid)
            elif kind in ("Practitioner", "PractitionerRole") and rid in self.people_ids:
                people.add(self.people_ids[rid])
            elif kind == "Device" and rid in self.device_ids:
                devices.add(self.device_ids[rid])

        for resource in resources:
            kind, rid = str(resource.get("resourceType")), str(resource.get("id"))
            subject = subject or self._patient_of(resource)
            if kind in ("Practitioner", "PractitionerRole") and rid in self.people_ids:
                people.add(self.people_ids[rid])
            elif kind == "Device" and rid in self.device_ids:
                devices.add(self.device_ids[rid])
            elif kind == "Location":
                if rid in self.place_ids:
                    place, unit = self.place_ids[rid]
                    subject = subject or place
                    if unit:
                        units.add(unit)
                elif rid in {record_id(u) for u in self.units}:
                    units.add(next(u for u in self.units if record_id(u) == rid))
            for each in resource.get("participant") or []:
                if isinstance(each, dict):
                    reference(each.get("actor"))
            for field in ("owner", "requester", "performer", "author", "sender", "recipient"):
                value = resource.get(field)
                for each in value if isinstance(value, list) else [value]:
                    reference(each)
        found: dict[str, Any] = {}
        if subject:
            found["subject"] = subject
        if people:
            found["people"] = sorted(people)
        if devices:
            found["devices"] = sorted(devices)
        if units:
            found["units"] = sorted(units)
        return found

    def _patient_of(self, resource: dict[str, Any]) -> str | None:
        from wardsim_kernel.history import patient_of

        return patient_of(resource, self.patients)

    def _truth(self, payload: dict[str, Any]) -> None:
        kind, entity_id = str(payload["entityKind"]), str(payload["entityId"])
        after_data = payload.get("after")
        if kind == "case" and after_data:
            self.case_chain[entity_id] = str(after_data.get("chain", ""))
        elif kind == "step":
            self.waiting_steps.pop(entity_id, None)
            if after_data and after_data.get("status") in ("ready", "queued"):
                chain = self.case_chain.get(str(after_data.get("case")), "")
                where = str(after_data.get("unit"))
                self.waiting_steps[entity_id] = (where, chain, str(after_data.get("name")))
        elif kind == "person" and after_data:
            before = payload.get("before") or {}
            if before and bool(before.get("on_shift")) != bool(after_data.get("on_shift")):
                self._shifts += 1
        if kind == "patient":
            self.patients.setdefault(record_id(entity_id), entity_id)
        elif kind == "person":
            self.people_ids.setdefault(record_id(entity_id), entity_id)
            self.people_ids.setdefault(record_id(f"role-{entity_id}"), entity_id)
        elif kind == "equipment":
            self.device_ids.setdefault(record_id(entity_id), entity_id)
        elif kind == "place" and after_data:
            self.place_ids.setdefault(
                record_id(entity_id), (entity_id, str(after_data.get("unit") or ""))
            )
        after = payload.get("after")
        if after is None:
            self.truth.get(kind, {}).pop(entity_id, None)
            # What the record says of a thing that has left the truth is no longer part of the
            # hospital's state (format 2): it is reached through the thing's history instead, so
            # the keys stay the size of the hospital (A9).
            self.record = {a: p for a, p in self.record.items() if p[2] != entity_id}
        else:
            self.truth.setdefault(kind, {})[entity_id] = after
        data = after or payload.get("before") or {}
        unit = data.get("unit")
        if isinstance(unit, str) and unit:
            self.units.add(unit)
        if kind == "place" and after is not None:
            self.catalogue["places"].setdefault(
                entity_id,
                {
                    "id": entity_id,
                    "unit": after.get("unit"),
                    "kind": after.get("place_kind"),
                    "ref": f"Location/{record_id(entity_id)}",
                },
            )
            key = (str(after.get("unit")), str(after.get("place_kind")))
            was = self.held.get(entity_id)
            now = after.get("status") == "held"
            if was is not None and not now:
                self.level[was] -= 1
                del self.held[entity_id]
            elif was is None and now:
                self.level[key] += 1
                self.held[entity_id] = key
            self.series.setdefault(key, [])
        elif kind == "person" and after is not None:
            self.catalogue["people"].setdefault(
                entity_id,
                {
                    "id": entity_id,
                    "unit": after.get("home_unit") or after.get("unit"),
                    "roles": after.get("roles"),
                    "ref": f"PractitionerRole/{record_id(entity_id)}",
                },
            )
        elif kind == "equipment" and after is not None:
            self.catalogue["devices"].setdefault(
                entity_id,
                {
                    "id": entity_id,
                    "unit": after.get("unit"),
                    "kind": after.get("equipment_kind"),
                    "ref": f"Device/{record_id(entity_id)}",
                },
            )

    def _sample(self, until: float) -> None:
        """Series points for every five minutes up to ``until``, from the level before it."""
        while self.series_upto + SERIES_STEP <= until:
            self.series_upto += SERIES_STEP
            for key in self.series:
                self.series[key].append(self.level.get(key, 0))
            self.behind.append(
                sum(
                    1
                    for place in self.truth.get("place", {}).values()
                    if self.location_says.get(record_id(str(place["id"])), "") != _bed_status(place)
                )
            )
            for i, strip in enumerate(self.strips):
                self.strip_values[i].append(self._strip_value(i, strip))
            self.activity.append(self._activity)
            self.agents.append(self._agents)
            self.shifts.append(self._shifts)
            self._activity = self._agents = self._shifts = 0

    def _strip_value(self, i: int, strip: dict[str, Any]) -> int:
        form = strip.get("form")
        if form == "occupancy":
            return self.level.get((str(strip.get("unit")), str(strip.get("place"))), 0)
        if form == "queue":
            wanted = {tuple(p) for p in strip.get("steps") or []}
            return sum(
                1
                for unit, chain, name in self.waiting_steps.values()
                if unit == strip.get("unit") and (chain, name) in wanted
            )
        return self.counted.pop(i, 0)

    # -------------------------------------------------------------------- writing

    def _count(self, folder: str, size: int) -> None:
        self.sizes[folder] += size
        self.largest = max(self.largest, size)

    def _key(self, hour: int) -> None:
        key = {
            "hour": hour,
            # The last entry before the key (U4): a moment with nothing since still has one.
            "seq": self.last_seq,
            "truth": {k: dict(sorted(v.items())) for k, v in sorted(self.truth.items()) if v},
            "record": dict(sorted(self.record.items())),
        }
        self._count("keys", _write(self.target / "keys" / f"{hour}.json", key))
        self.keys.append(hour)

    def _close_hour(self) -> None:
        if self.chunk:
            first, last = int(self.chunk[0]["seq"]), int(self.chunk[-1]["seq"])
            self.hours.append([self.hour, first, last])
            self._count("chunks", _write(self.target / "chunks" / f"{self.hour}.json", self.chunk))
        if self.bodies:
            self._count("record", _write(self.target / "record" / f"{self.hour}.json", self.bodies))
        self.chunk, self.bodies = [], {}
        if self.live:
            _write(self.target / "index.json", {**self._index(self.run_id), "live": True})
            # The chunk holds the hour now: its open file goes, after the index says so.
            if self._open is not None and self._open_hour == self.hour:
                self._open.close()
                self._open = None
            (self.target / OPEN / f"{self.hour}.ndjson").unlink(missing_ok=True)

    def _index(self, run_id: str) -> dict[str, Any]:
        return {
            "format": VIEW_FORMAT,
            "run": run_id,
            "keyEveryHours": self.key_every,
            "span": {
                "firstSeq": self.first_seq or 0,
                "lastSeq": self.last_seq,
                "simStart": self.origin,
                "simEnd": self.end,
            },
            "hours": self.hours,
            "keys": self.keys,
            "units": sorted(self.units),
            # As a decimal string: exact in a browser, whatever its size (U21).
            "seed": str(self.seed) if self.seed is not None else None,
            "start": self.start,
        }

    def finish(self, run_id: str) -> dict[str, Any]:
        self._close_hour()
        self._sample(self.end)
        for name, found in self.lookups.items():
            shards: dict[str, dict[str, list[int]]] = defaultdict(dict)
            for identifier, hours in found.items():
                shards[shard(identifier)][identifier] = sorted(hours)
            for name_shard, table in sorted(shards.items()):
                size = _write(
                    self.target / name / f"{name_shard}.json", dict(sorted(table.items()))
                )
                self._count(name, size)
        series = {
            "step": SERIES_STEP,
            "behind": self.behind,
            "strips": [
                {**{k: v for k, v in strip.items() if k != "steps"}, "values": values}
                for strip, values in zip(self.strips, self.strip_values, strict=True)
            ],
            "activity": self.activity,
            "agents": self.agents,
            "shifts": self.shifts,
            "held": {
                unit: {
                    kind: points for (u, kind), points in sorted(self.series.items()) if u == unit
                }
                for unit in sorted({u for u, _ in self.series})
            },
        }
        self._count("series", _write(self.target / "series.json", series))
        catalogue = {
            "units": sorted(self.units),
            **{k: [v[i] for i in sorted(v)] for k, v in self.catalogue.items()},
        }
        self._count("catalogue", _write(self.target / "catalogue.json", catalogue))
        self._count("disruptions", _write(self.target / "disruptions.json", self.disruptions))
        self.live = False
        self._count("index", _write(self.target / "index.json", self._index(run_id)))
        return {
            "bytes": dict(sorted(self.sizes.items())),
            "total": sum(self.sizes.values()),
            "largestFile": self.largest,
            "hours": len(self.hours),
            "keys": len(self.keys),
        }


# ------------------------------------------------------------------------ reading


class View:
    """A built ``view/`` folder, read: the state at any moment, and any one thing's history."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)
        self.index = json.loads((self.folder / "index.json").read_text())
        if self.index.get("format") != VIEW_FORMAT:
            raise BundleError(
                f"view index format {self.index.get('format')}; this reader knows {VIEW_FORMAT}"
            )

    def _json(self, *parts: str) -> Any:
        return json.loads((self.folder.joinpath(*parts)).read_text())

    def hour_holding(self, seq: int) -> int:
        """The hour whose chunk holds ``seq``, or the last before it."""
        found = 0
        for hour, first, _last in self.index["hours"]:
            if first > seq:
                break
            found = hour
        return found

    def chunk(self, hour: int) -> list[dict[str, Any]]:
        path = self.folder / "chunks" / f"{hour}.json"
        return json.loads(path.read_text()) if path.exists() else []

    def body(self, hour: int, seq: int) -> dict[str, Any]:
        bodies: dict[str, Any] = self._json("record", f"{hour}.json")
        return dict(bodies[str(seq)])

    def state_at(
        self, seq: int
    ) -> tuple[dict[str, dict[str, dict[str, Any]]], dict[tuple[str, str], dict[str, Any]]]:
        """The truth and the record as they stood after entry ``seq``: one key, and the chunks
        from it to the hour that holds ``seq``. The same shape as ``history.rough_state_at``."""
        hour = self.hour_holding(seq)
        start = max(k for k in self.index["keys"] if k <= hour)
        key = self._json("keys", f"{start}.json")
        truth: dict[str, dict[str, dict[str, Any]]] = key["truth"]
        pointers: dict[str, list[Any]] = key["record"]
        for each in range(start, hour + 1):
            for entry in self.chunk(each):
                if int(entry["seq"]) > seq:
                    break
                apply(entry, truth, pointers, each)
        record = {}
        files: dict[int, dict[str, Any]] = {}
        for address, (at, written, _about) in pointers.items():
            if at not in files:
                files[at] = self._json("record", f"{at}.json")
            resource_type, _, resource_id = address.partition("/")
            record[(resource_type, resource_id)] = dict(files[at][str(written)])
        return truth, record

    def truth_at(self, seq: int) -> dict[str, dict[str, dict[str, Any]]]:
        """The truth alone after entry ``seq``: what a board needs, without the record's bodies."""
        hour = self.hour_holding(seq)
        start = max(k for k in self.index["keys"] if k <= hour)
        truth: dict[str, dict[str, dict[str, Any]]] = self._json("keys", f"{start}.json")["truth"]
        pointers: dict[str, list[Any]] = {}
        for each in range(start, hour + 1):
            for entry in self.chunk(each):
                if int(entry["seq"]) > seq:
                    break
                apply(entry, truth, pointers, each)
        return truth

    def history(self, lookup: str, identifier: str) -> list[dict[str, Any]]:
        """Every entry about one patient, person, device or unit, reading only the shard its
        lookup names and the chunks that shard lists."""
        path = self.folder / LOOKUPS.get(lookup, lookup) / f"{shard(identifier)}.json"
        if not path.exists():
            return []
        hours = json.loads(path.read_text()).get(identifier, [])
        key = "subject" if lookup in ("subject", "subjects") else LOOKUPS.get(lookup, lookup)
        found = []
        for hour in hours:
            for entry in self.chunk(hour):
                value = (entry.get("payload") or {}).get("involves", {}).get(key)
                if value == identifier or (isinstance(value, list) and identifier in value):
                    found.append(entry)
        return found


def apply(
    entry: dict[str, Any],
    truth: dict[str, dict[str, dict[str, Any]]],
    pointers: dict[str, list[Any]],
    hour: int,
) -> None:
    """Apply one chunk entry forward: the reference reducer, which the viewer's must match.

    A pointer is ``[hour, seq, subject]``: where the body is, and the patient it is about, if
    any. When a thing leaves the truth, the pointers about it go (format 2)."""
    payload = entry.get("payload") or {}
    if entry.get("kind") == "truth" and payload.get("entityKind"):
        kind, entity_id = str(payload["entityKind"]), str(payload["entityId"])
        after = payload.get("after")
        if after is None:
            truth.get(kind, {}).pop(entity_id, None)
            for address in [a for a, p in pointers.items() if p[2] == entity_id]:
                del pointers[address]
        else:
            truth.setdefault(kind, {})[entity_id] = after
    elif entry.get("kind") == "record" and payload.get("deleted") and "address" in payload:
        pointers.pop(str(payload["address"]), None)
    elif entry.get("kind") == "record" and "address" in payload:
        pointers[str(payload["address"])] = [hour, int(entry["seq"]), payload.get("about")]


def sizes(folder: Path) -> Iterable[tuple[str, int]]:
    for path in sorted(Path(folder).rglob("*.json")):
        yield str(path.relative_to(folder)), path.stat().st_size
