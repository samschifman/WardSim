# SPDX-License-Identifier: Apache-2.0
"""What every lever script shares (the lever audit, docs/history/reviews/LEVER_AUDIT.md).

A lever script is a blunt program with no model in it, attached to a run by ``wardsim run set``
as ``attached: [script]`` with ``attachOptions: {script: <this folder>/<file>.py, ...}``. It acts
**only** through the three writes that have an effect (``wardsim_engine/triggers.py``): a
Communication to a person, a Task asking for a service, a place on an Encounter. Every name it
uses — service, role, place kind, unit — comes from ``attachOptions``; the scripts name none.

It wakes on a timer the way an agent does, holding the clock while it works, and writes through
the gateway face, so its writes are logged and triggered exactly as an agent's are. What it did
is counted and written beside the bundle as ``lever-tally-<run>.json`` when it detaches.
"""

from __future__ import annotations

import json
import queue
import threading
from collections import Counter
from typing import Any

from wardsim_engine.control import ControlFace
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost, LifecycleError

from wardsim_record import base

#: Written on every bundle a script makes, so no one takes it for an agent's run.
INSTRUMENT = "test instrument (lever audit): a blunt script, not an agent"


def coded(resource: dict[str, Any], field: str, system: str) -> list[str]:
    """The codes of ``system`` in a CodeableConcept field (or a list of them)."""
    value = resource.get(field)
    concepts = value if isinstance(value, list) else [value] if value else []
    return [
        str(c.get("code"))
        for concept in concepts
        if isinstance(concept, dict)
        for c in concept.get("coding", [])
        if c.get("system") == system
    ]


def ref_id(reference: Any) -> str:
    ref = reference.get("reference", "") if isinstance(reference, dict) else ""
    return str(ref).split("/", 1)[-1]


class LeverScript:
    """Wakes every ``every_minutes`` of simulated time and calls :meth:`round`."""

    name = "lever"

    def __init__(self, host: EngineHost, control: ControlFace, options: dict[str, Any]) -> None:
        self.host, self.control, self.options = host, control, options
        self.gateway = GatewayFace(host)
        self.every = float(options.get("every_minutes", 30.0)) * 60.0
        self.caller = {"id": f"lever-{self.name}", "role": "agent"}
        self.tally: Counter[str] = Counter()
        self.effects: Counter[str] = Counter()
        self.failures: list[str] = []
        self._woken: queue.Queue[tuple[str, float]] = queue.Queue()
        self._done = threading.Event()
        self._number = 0
        self._bundle = host.bundle.path if host.bundle is not None else None
        self._thread = threading.Thread(target=self._loop, daemon=True, name=self.caller["id"])
        host.add_timer_sink(self._on_timer)

    # ------------------------------------------------------------------ lifecycle

    def start(self) -> None:
        now = float(self.host.read_clock().get("simSeconds", 0.0))
        self._set_timer(now + self.every)
        self._thread.start()

    def stop(self) -> None:
        self._done.set()
        self._thread.join(timeout=5)
        if self._bundle is not None:
            out = self._bundle.parent / f"lever-tally-{self._bundle.name}.json"
            out.write_text(
                json.dumps(
                    {
                        "instrument": INSTRUMENT,
                        "script": self.name,
                        "options": self.options,
                        "writes": dict(self.tally),
                        "effects": dict(self.effects),
                        "failures": self.failures[:20],
                    },
                    indent=2,
                    sort_keys=True,
                )
            )

    def _set_timer(self, at: float) -> None:
        self.control.handle("timer_set", {"caller": self.caller, "at": at, "topic": "round"})

    def _on_timer(self, topic: str, requester: str, sim_seconds: float, _when: Any) -> None:
        if requester != self.caller["id"]:
            return
        try:
            self.host.start_work(f"{self.name}-{sim_seconds}", 60)
        except LifecycleError:
            return
        self._woken.put((f"{self.name}-{sim_seconds}", sim_seconds))

    def _loop(self) -> None:
        while not self._done.is_set():
            try:
                work, at = self._woken.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                self.tally["rounds"] += 1
                self.round(at)
            except Exception as exc:  # one failed round must not stop the run
                self.failures.append(f"{at}: {type(exc).__name__}: {exc}")
            finally:
                self._set_timer(at + self.every)
                self.host.finish_work(work)

    def round(self, at: float) -> None:  # pragma: no cover - each script says
        raise NotImplementedError

    # ---------------------------------------------------------------------- read

    def read(self, resource_type: str) -> list[dict[str, Any]]:
        record = self.host.record
        found = record.all(resource_type) if record is not None else []
        self.gateway.handle(
            "read",
            {"caller": self.caller, "method": "GET", "path": f"/{resource_type}", "status": 200},
        )
        return found

    def read_named(self, resource_type: str, prefix: str) -> list[dict[str, Any]]:
        """As :meth:`read`, but only those whose id begins so: a week's record has a hundred
        thousand resources, and copying them all at each round takes longer than the hospital does.
        What a search by code gives an agent, a prefix gives here."""
        record = self.host.record
        kept = record._resources if record is not None else {}
        ids = sorted(i for kind, i in list(kept) if kind == resource_type and i.startswith(prefix))
        self.gateway.handle(
            "read",
            {"caller": self.caller, "method": "GET", "path": f"/{resource_type}", "status": 200},
        )
        found = (record.get(resource_type, i) for i in ids) if record is not None else ()
        return [r for r in found if r is not None]

    def people_with_role(self, role: str, unit: str | None = None) -> list[str]:
        """Practitioner references of active roles with this code (and in this unit's Location,
        if given), as the record shows them."""
        found = []
        for r in self.read("PractitionerRole"):
            if not r.get("active", True) or role not in coded(r, "code", base.CS_ROLE):
                continue
            if unit and not any(unit in ref_id(loc) for loc in r.get("location", [])):
                continue
            found.append(str(r["practitioner"]["reference"]))
        return sorted(set(found))

    def free_places(self, place_kind: str) -> list[dict[str, Any]]:
        return [
            loc
            for loc in self.read("Location")
            if (loc.get("operationalStatus") or {}).get("code") == "U"
            and place_kind in coded(loc, "type", base.CS_PLACE_KIND)
        ]

    # --------------------------------------------------------------------- write

    def _write(self, resource: dict[str, Any], before: dict[str, Any] | None) -> list[str]:
        self._number += 1
        record = self.host.record
        version = 1
        if record is not None and before is not None:
            version = record.server_version(resource["resourceType"], resource["id"]) + 1
        about = {
            "requestId": f"{self.caller['id']}-{self._number}",
            "method": "PUT",
            "path": f"/{resource['resourceType']}/{resource['id']}",
            "caller": self.caller,
        }
        if self.gateway.handle("started", about)["status"] != "ok":
            return []
        change = {
            "type": resource["resourceType"],
            "id": resource["id"],
            "version": version,
            "before": before,
            "after": {**resource, "meta": {"versionId": str(version)}},
        }
        reply = self.gateway.handle("changed", {**about, "changes": [change]})
        self.gateway.handle("finished", about)
        effects = list(reply.get("effects", []))
        kind = resource["resourceType"]
        self.tally[kind] += 1
        if effects:
            self.effects[kind] += 1
        return effects

    def message(
        self,
        person_ref: str,
        purpose: str,
        text: str,
        *,
        about: str | None = None,
        fact: str | None = None,
        sign_for: str | None = None,
    ) -> list[str]:
        self._number += 1
        resource: dict[str, Any] = {
            "resourceType": "Communication",
            "id": f"{self.caller['id']}-m-{self._number}",
            "status": "completed",
            "category": [{"coding": [{"system": base.CS_PURPOSE, "code": purpose}]}],
            "sender": {"reference": f"Device/{self.caller['id']}"},
            "recipient": [{"reference": person_ref}],
            "payload": [{"contentString": text}],
        }
        if about:
            resource["about"] = [{"reference": about}]
        extensions = []
        if fact:
            extensions.append({"url": base.SD_ABOUT_FACT, "valueString": fact})
        if sign_for:
            extensions.append({"url": base.SD_SIGN_OFF_FOR, "valueString": sign_for})
        if extensions:
            resource["extension"] = extensions
        return self._write(resource, None)

    def task(
        self,
        service: str,
        *,
        patient: str | None = None,
        practitioner: str | None = None,
        focus: str | None = None,
        location: str | None = None,
        owner: str | None = None,
        priority: str | None = None,
    ) -> list[str]:
        self._number += 1
        resource: dict[str, Any] = {
            "resourceType": "Task",
            "id": f"{self.caller['id']}-t-{self._number}",
            "status": "requested",
            "intent": "order",
            "code": {"coding": [{"system": base.CS_SERVICE, "code": service}]},
        }
        if patient:
            resource["for"] = {"reference": f"Patient/{patient}"}
        elif practitioner:
            resource["for"] = {"reference": practitioner}
        if focus:
            resource["focus"] = {"reference": f"Location/{focus}"}
        if location:
            resource["location"] = {"reference": f"Location/{location}"}
        if owner:
            resource["owner"] = {"reference": f"Practitioner/{owner}"}
        if priority:
            resource["priority"] = priority
        return self._write(resource, None)

    def place(self, encounter: dict[str, Any], location_id: str) -> list[str]:
        after = {
            **encounter,
            "location": [
                *encounter.get("location", []),
                {"location": {"reference": f"Location/{location_id}"}, "status": "reserved"},
            ],
        }
        return self._write(after, encounter)


def attach_class(cls: type[LeverScript]) -> Any:
    """The ``attach`` function a run set calls, for a script class."""

    def attach(host: EngineHost, control: ControlFace, options: dict[str, Any]) -> Any:
        script = cls(host, control, options)
        script.start()
        return script.stop

    return attach
