# SPDX-License-Identifier: Apache-2.0
"""A scripted client: a simple program, with no model in it, that does what an agent does.

It **reads** the record, **acts** by writing to it, **waits** on a timer, and **observes** the
event stream — the whole loop an agent goes through — using the same faces an agent uses. It is
for tests and for soaking the simulator. It is not an agent and it decides nothing clever: every
time it wakes it asks one member of staff whether they are free, and if the record shows a
patient waiting for a place and a free place of the kind they need, it gives them that place.

Which role to ask, which kind of place to give, and how to recognise a patient who is waiting are
given to it: this module names no kind of unit.
"""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from wardsim_record import base

from .control import ControlFace
from .gateway import GatewayFace
from .host import EngineHost, LifecycleError


@dataclass
class Tally:
    """What the client did and saw. Counts only."""

    wakes: int = 0
    reads: int = 0
    questions: int = 0
    replies: int = 0
    placements_tried: int = 0
    placements_made: int = 0
    events_seen: int = 0
    failures: list[str] = field(default_factory=list)


class ScriptedClient:
    """Wakes every ``every_seconds`` of simulated time and goes round the loop once."""

    def __init__(
        self,
        host: EngineHost,
        control: ControlFace,
        *,
        role: str,
        place_kind: str,
        is_waiting: Callable[[dict[str, Any]], bool],
        every_seconds: float = 1800.0,
        identity: str = "scripted-client",
    ) -> None:
        self.host, self.control = host, control
        self.gateway = GatewayFace(host)
        self.role, self.place_kind, self.is_waiting = role, place_kind, is_waiting
        self.every = every_seconds
        self.caller = {"id": identity, "role": "agent"}
        self.tally = Tally()
        self._woken: queue.Queue[tuple[str, float]] = queue.Queue()
        self._done = threading.Event()
        self._asked: set[str] = set()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="scripted-client")
        self._number = 0
        host.add_timer_sink(self._on_timer)
        # The event stream of the run that exists now, or of the next one if there is none yet.
        if host.kernel is not None:
            host.kernel.recorder.subscribe(self._on_entry)
        else:
            host.add_entry_listener(self._on_entry)

    # ------------------------------------------------------------------ lifecycle

    def start(self) -> None:
        """Set the first timer and begin. Call after the run is created and before it starts.

        The first round is one interval after the clock reads now: a run that begins from a
        warm-up begins at the warm-up's end, not at second zero (lever audit: the first timer was
        set at ``every`` seconds, in the past, so the client went round once early, at the first
        instant; H68's bundles show it, ``CHANGES_NEEDED.md`` §19.12)."""
        now = float(self.host.read_clock().get("simSeconds", 0.0))
        self._set_timer(now + self.every)
        self._thread.start()

    def stop(self) -> None:
        self._done.set()
        self._thread.join(timeout=5)

    # -------------------------------------------------------------------- observe

    def _on_entry(self, entry: Any) -> None:
        """The event stream: only what is observable reaches the client."""
        if entry.visibility.value != "observable":
            return
        self.tally.events_seen += 1
        resource = entry.payload.get("resource") or {}
        if resource.get("resourceType") == "Communication":
            for answered in resource.get("inResponseTo", []):
                if str(answered.get("reference", "")).split("/")[-1] in self._asked:
                    self.tally.replies += 1

    # ----------------------------------------------------------------------- wait

    def _set_timer(self, at: float) -> None:
        self.control.handle("timer_set", {"caller": self.caller, "at": at, "topic": "round"})

    def _on_timer(self, topic: str, requester: str, sim_seconds: float, _when: datetime) -> None:
        if requester != self.caller["id"]:
            return
        # On the engine thread: hold the clock at once, then hand over to the client's thread.
        try:
            self.host.start_work(f"round-{sim_seconds}", 60)
        except LifecycleError:
            return  # the timer fired in the run's last instant: there is nothing left to do
        self._woken.put((f"round-{sim_seconds}", sim_seconds))

    def _loop(self) -> None:
        while not self._done.is_set():
            try:
                work, at = self._woken.get(timeout=0.05)
            except queue.Empty:
                continue
            try:
                self._round(at)
            except Exception as exc:  # a soak must not stop because one round failed
                self.tally.failures.append(f"{at}: {exc}")
            finally:
                self._set_timer(at + self.every)
                self.host.finish_work(work)

    # ----------------------------------------------------------------- read, act

    def _read(self, resource_type: str) -> list[dict[str, Any]]:
        self.tally.reads += 1
        record = self.host.record
        found = record.all(resource_type) if record is not None else []
        about = {"caller": self.caller, "method": "GET", "path": f"/{resource_type}", "status": 200}
        self.gateway.handle("read", about)
        return found

    def _write(self, resource: dict[str, Any], before: dict[str, Any] | None) -> list[str]:
        """A write as the gateway reports it: started, changed with before and after, finished."""
        self._number += 1
        version = int((before or {}).get("meta", {}).get("versionId", 0)) + 1
        record = self.host.record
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
        return list(reply.get("effects", []))

    def _round(self, at: float) -> None:
        self.tally.wakes += 1
        # Ask one member of staff of the given role, on shift by their hours, whether they are free.
        roles = [
            r
            for r in self._read("PractitionerRole")
            if any(
                c == {"system": base.CS_ROLE, "code": self.role}
                for code in r.get("code", [])
                for c in code.get("coding", [])
            )
            and r.get("active", True)
        ]
        if roles:
            person = roles[self.tally.wakes % len(roles)]["practitioner"]["reference"]
            ident = f"{self.caller['id']}-q-{self.tally.wakes}"
            self._asked.add(ident)
            self._write(
                {
                    "resourceType": "Communication",
                    "id": ident,
                    "status": "completed",
                    "category": [
                        {"coding": [{"system": base.CS_PURPOSE, "code": "ask_availability"}]}
                    ],
                    "sender": {"reference": f"Device/{self.caller['id']}"},
                    "recipient": [{"reference": person}],
                    "payload": [{"contentString": "Are you free?"}],
                },
                None,
            )
            self.tally.questions += 1
        # Give a waiting patient a free place, going by the record.
        free = [
            loc
            for loc in self._read("Location")
            if (loc.get("operationalStatus") or {}).get("code") == "U"
            and any(
                c == {"system": base.CS_PLACE_KIND, "code": self.place_kind}
                for kind in loc.get("type", [])
                for c in kind.get("coding", [])
            )
        ]
        waiting = [e for e in self._read("Encounter") if self.is_waiting(e)]
        if free and waiting:
            encounter, place = waiting[0], free[0]
            after = {
                **encounter,
                "location": [
                    *encounter.get("location", []),
                    {"location": {"reference": f"Location/{place['id']}"}, "status": "reserved"},
                ],
            }
            self.tally.placements_tried += 1
            if self._write(after, encounter):
                self.tally.placements_made += 1
