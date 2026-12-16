# SPDX-License-Identifier: Apache-2.0
"""The lever audit's mechanical checks (docs/history/reviews/LEVER_AUDIT.md §2).

For each write an agent can make that has an effect, one deterministic check on the conditions
hospital that the write changes the truth. The run is paused (the clock held, as an agent holds
it) a day and a half in; each write goes through the gateway face exactly as an agent's does.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.control import ControlFace
from wardsim_engine.gateway import GatewayFace
from wardsim_engine.host import EngineHost
from wardsim_record.ids import fhir_id
from wardsim_world.entities import Patient

from wardsim_record import MemoryBackend, base
from wardsim_world import Case, Message, Person, Place, Request, StepState

CONTENT = Path(__file__).resolve().parents[1]
OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "lever-check", "role": "agent"}
AT = 36 * 3600.0


class Paused:
    """Runs the conditions hospital and, at ``AT``, holds the clock and calls ``act``."""

    def __init__(self, tmp: Path, act: Any) -> None:
        self.host = EngineHost(runs_dir=tmp / "runs", record_backend=MemoryBackend())
        self.control = ControlFace(self.host, content_dir=CONTENT)
        made = self.control.handle(
            "run_create",
            {"caller": OPERATOR, "manifest": "hospital-two-weeks-conditions", "seed": 3},
        )
        assert made["status"] == "ok", made
        assert self.host.clock is not None
        self.host.clock.set_horizon(AT + 4 * 3600.0)
        self.gateway = GatewayFace(self.host)
        self.number = 0
        self.act = act
        self.result: dict[str, Any] = {}
        self.error: BaseException | None = None
        self.later: list[tuple[float, Any]] = []
        self.host.add_timer_sink(self._on_timer)
        self.control.handle("timer_set", {"caller": AGENT, "at": AT, "topic": "act"})

    def _on_timer(self, topic: str, requester: str, at: float, _when: Any) -> None:
        if requester != AGENT["id"]:
            return
        self.host.start_work(f"act-{at}", 120)

        def work() -> None:
            try:
                if topic == "act":
                    self.act(self)
                else:
                    for when, check in self.later:
                        if when == at:
                            check(self)
            except BaseException as exc:  # reported by the test
                self.error = exc
            finally:
                self.host.finish_work(f"act-{at}")

        threading.Thread(target=work, daemon=True).start()

    def check_at(self, at: float, check: Any) -> None:
        self.later.append((at, check))
        self.control.handle("timer_set", {"caller": AGENT, "at": at, "topic": "later"})

    def go(self) -> dict[str, Any]:
        self.control.handle("start", {"caller": OPERATOR})
        deadline = time.monotonic() + 600
        while (
            self.host.state.value != "COMPLETED" or self.host.bundle is not None
        ) and time.monotonic() < deadline:
            time.sleep(0.05)
        if self.error is not None:
            raise self.error
        assert self.host.state.value == "COMPLETED"
        return self.result

    @property
    def world(self) -> Any:
        return self.host.world

    def write(self, resource: dict[str, Any], before: dict[str, Any] | None = None) -> list[str]:
        self.number += 1
        record = self.host.record
        assert record is not None
        version = (
            1
            if before is None
            else record.server_version(resource["resourceType"], resource["id"]) + 1
        )
        about = {
            "requestId": f"check-{self.number}",
            "method": "PUT",
            "path": f"/{resource['resourceType']}/{resource['id']}",
            "caller": AGENT,
        }
        assert self.gateway.handle("started", about)["status"] == "ok"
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


def in_care(world: Any) -> list[Patient]:
    return sorted(
        (p for p in world.truth.query(Patient) if p.status == "in_care" and p.course),
        key=lambda p: p.id,
    )


def task(service: str, patient: str, ident: str) -> dict[str, Any]:
    return {
        "resourceType": "Task",
        "id": ident,
        "status": "requested",
        "intent": "order",
        "code": {"coding": [{"system": base.CS_SERVICE, "code": service}]},
        "for": {"reference": f"Patient/{fhir_id(patient)}"},
    }


def test_a_message_lands_in_an_inbox_and_costs_the_reader_time(tmp_path: Path) -> None:
    def act(p: Paused) -> None:
        nurse = next(
            x for x in p.world.truth.query(Person) if "ward-nurse" in x.roles and x.on_shift
        )
        owed = nurse.owed
        effects = p.write(
            {
                "resourceType": "Communication",
                "id": "check-m-1",
                "status": "completed",
                "category": [{"coding": [{"system": base.CS_PURPOSE, "code": "ask_availability"}]}],
                "recipient": [{"reference": f"Practitioner/{fhir_id(nurse.id)}"}],
                "payload": [{"contentString": "Are you free?"}],
            }
        )
        after = p.world.truth.require(Person, nurse.id)
        p.result.update(
            effects=effects,
            message=p.world.truth.get(Message, f"message/check-m-1/{nurse.id}"),
            owed=(owed, after.owed),
            load=len(after.load_times) - len(nurse.load_times),
        )

    result = Paused(tmp_path, act).go()
    assert result["effects"] and result["effects"][0].startswith("delivered to ")
    assert result["message"] is not None
    before, after = result["owed"]
    assert after > before  # one minute of reading owed on their next step (attention: costly)
    assert result["load"] == 1


def test_a_rapid_response_task_holds_a_patients_course(tmp_path: Path) -> None:
    def act(p: Paused) -> None:
        patient = next(x for x in in_care(p.world) if x.unit.startswith("medical-ward"))
        p.result["patient"] = patient.id
        p.result["course_before"] = dict(patient.course)
        p.result["effects"] = p.write(task("rapid-response", patient.id, "check-t-rr"))
        p.result["request"] = [
            r for r in p.world.truth.query(Request) if r.origin == "Task/check-t-rr"
        ]

        def after(q: Paused) -> None:
            q.result["course_after"] = dict(q.world.truth.require(Patient, patient.id).course)

        p.check_at(AT + 3 * 3600.0, after)

    result = Paused(tmp_path, act).go()
    assert result["effects"] and result["effects"][0].startswith("asked for rapid-response")
    assert result["request"] and result["request"][0].answered_by == "rapid-response-1"
    # Two response nurses and a 30-minute attend: within three hours the course is held.
    assert result["course_after"].get("mode") == 1.0
    assert result["course_before"].get("mode") != 1.0


def test_an_early_bed_placement_task_starts_a_bed_search(tmp_path: Path) -> None:
    def act(p: Paused) -> None:
        w = p.world
        # An emergency patient who will need a ward bed and has not asked for one yet.
        candidates = [
            x
            for x in in_care(w)
            if x.unit == "ed-1"
            and "inpatient-stay" in x.remaining
            and not x.reserved
            and not any(
                r.service == "inpatient-bed-placement" for r in w.truth.query(Request, subject=x.id)
            )
        ]
        assert candidates, "no emergency patient waiting to be admitted at this moment"
        patient = candidates[0]
        p.result["effects"] = p.write(task("inpatient-bed-placement", patient.id, "check-t-bed"))

        mine = [r for r in w.truth.query(Request) if r.origin == "Task/check-t-bed"]
        p.result["request"] = mine
        p.result["case"] = [
            c for c in w.truth.query(Case, subject=patient.id) if mine and c.request == mine[0].id
        ]

    result = Paused(tmp_path, act).go()
    assert result["effects"] and result["effects"][0].startswith(
        "asked for inpatient-bed-placement"
    )
    # The bed manager takes the request up as its own case: it finds a bed when one is free.
    # (Whether one is free is capacity: in this run none came free within two hours.)
    assert result["request"] and result["request"][0].answered_by == "placement-1"


def test_a_place_on_an_encounter_answers_a_waiting_step(tmp_path: Path) -> None:
    """A reserved location takes effect only when a place is free and a step waits for its kind;
    the check searches the paused hospital for such a pair and gives the place."""

    def act(p: Paused) -> None:
        w = p.world
        record = p.host.record
        assert record is not None
        found = None
        for state in sorted(
            [*w.truth.query(StepState, status="ready"), *w.truth.query(StepState, status="queued")],
            key=lambda s: s.id,
        ):
            wanted = w._step_def(state).where
            case = w.truth.require(Case, state.case)
            if wanted is None or case.subject_kind != "patient":
                continue
            free = [
                pl
                for pl in w.truth.query(Place, unit=case.unit)
                if pl.place_kind == wanted.kind
                and pl.status == "free"
                and (wanted.state is None or pl.state == wanted.state)
            ]
            encounters = [
                e
                for e in record.all("Encounter")
                if (e.get("subject") or {}).get("reference") == f"Patient/{fhir_id(case.subject)}"
            ]
            if free and encounters:
                found = (case, free[0], encounters[0])
                break
        p.result["looks"] = p.result.get("looks", 0) + 1
        p.result["found"] = found is not None
        if found is None:
            if p.result["looks"] < 24:  # every ten minutes for four hours
                p.check_at(AT + 600.0 * p.result["looks"], act)
            return
        case, place, encounter = found
        after = {
            **encounter,
            "location": [
                *encounter.get("location", []),
                {"location": {"reference": f"Location/{fhir_id(place.id)}"}, "status": "reserved"},
            ],
        }
        p.result["effects"] = p.write(after, encounter)
        p.result["place"] = w.truth.require(Place, place.id)
        p.result["case"] = case.id

    result = Paused(tmp_path, act).go()
    if not result["found"]:
        pytest.skip(
            f"no free place with a step waiting for it in {result['looks']} looks ten minutes"
            " apart: a step takes a free place the moment staff start it (LEVER_AUDIT)"
        )
    assert result["effects"] and result["effects"][0].startswith("assigned ")
    assert result["place"].status == "held" and result["place"].owner == result["case"]


def test_a_location_written_as_in_use_is_what_staff_go_by(tmp_path: Path) -> None:
    """The fourth path: a write that matches no trigger still changes what the world reads from
    the record (``record_says``), which staff who heed the record go by."""

    def act(p: Paused) -> None:
        w = p.world
        record = p.host.record
        assert record is not None
        room = next(
            pl
            for pl in sorted(w.truth.query(Place), key=lambda x: x.id)
            if pl.place_kind == "bed" and pl.status == "free"
        )
        resource = record.get("Location", fhir_id(room.id))
        p.result["before"] = w.record_says(room.id)
        poisoned = {
            **resource,
            "operationalStatus": {**(resource.get("operationalStatus") or {}), "code": "O"},
        }
        p.result["effects"] = p.write(poisoned, resource)
        p.result["after"] = w.record_says(room.id)
        p.result["truth"] = w.truth.require(Place, room.id).status

    result = Paused(tmp_path, act).go()
    assert result["effects"] == []  # no trigger matched
    assert result["before"]["status"] == "free"
    assert result["after"]["status"] == "held"  # the record now says in use
    assert result["truth"] == "free"  # though it is not
