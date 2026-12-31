# SPDX-License-Identifier: Apache-2.0
"""Part 6, H124 and H128: what ``docs/guides/SCENARIO_5.md`` says may be asked is asked here, of the
hospital itself, with the guide's own examples."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.triggers import Triggers
from wardsim_kernel.clock import ClockSettings
from wardsim_world.bench import install_stop, run

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView, fhir_id
from wardsim_world import Case, Patient, Place, Request, RunClock, World

ROOT = Path(__file__).resolve().parents[2]
GUIDE = (ROOT / "docs" / "guides" / "SCENARIO_5.md").read_text()
EXAMPLE = re.compile(r"<!-- example: ([\w-]+)(?: [^>]*)? -->\s*```json\n(.*?)```", re.DOTALL)
EXAMPLES = dict(EXAMPLE.findall(GUIDE))
START = datetime(2027, 3, 1, tzinfo=UTC)
HOUR = 3600.0


class Hospital:
    def __init__(self) -> None:
        library = ContentLibrary(ROOT / "content")
        packages = (
            library.package(PackageKind.HOSPITAL, "community-200-beds"),
            library.package(PackageKind.POPULATION, "community-adults-beds"),
            library.package(PackageKind.BEHAVIOUR, "clinical-beds"),
        )
        parameters, _ = resolve_parameters(packages)
        kernel = Kernel(5, clock_settings=ClockSettings(tail_seconds=0, tail_after_publish=False))
        registry = default_registry()
        binds = {**packages[1].manifest.plugins.binds, **packages[2].manifest.plugins.binds}
        self.world = World(
            kernel,
            registry.resolve(binds),
            *packages,
            library.vocabularies(),
            calendar=RunClock(
                start_weekday=START.weekday(), start_ordinal=START.date().toordinal()
            ),
            parameters=parameters,
        )
        self.record = RecordView()
        documenter = Documenter(self.world, self.record, lambda s: START + timedelta(seconds=s))
        self.triggers = Triggers(
            self.world, documenter, self.record, lambda at: (at - START).total_seconds()
        )
        documenter.write_static()
        self.world.build()
        install_stop(self.world)
        self._asked = 0

    def run(self, hours: float) -> None:
        until = self.world.clock.now + hours * HOUR
        run(self.world, until)
        assert self.world.clock.now >= until, "a run that fails stops short"

    def post(self, example: str, patient: str, **names: str) -> str:
        """One of the guide's examples, its blanks filled, as an agent would write it."""
        body = EXAMPLES[example]
        for name, value in {"patient": patient, **names}.items():
            body = body.replace("{{" + name + "}}", fhir_id(value))
        two_hours_on = START + timedelta(seconds=self.world.clock.now, hours=2)
        body = body.replace("{{until}}", two_hours_on.isoformat())
        assert "{{" not in body
        self._asked += 1
        resource = {**json.loads(body), "id": f"asked-{self._asked}"}
        self.record.merge(resource, "agent")
        self.triggers.apply(None, resource, "agent")
        return str(resource["id"])

    def withdraw(self, task: str, caller: str = "agent") -> None:
        before = dict(self.record.get("Task", task) or {})
        after = {**before, "status": "cancelled"}
        self.record.merge(after, caller)
        self.triggers.apply(before, after, caller)

    def begun(self, task: str) -> bool:
        request = self.world.asked_by(f"Task/{task}")
        steps = self.world.steps_of(request.case) if request and request.case else []
        return any(s.started is not None for s in steps)

    def looking(self) -> float:
        """Hours the office's people have spent on what was asked of them about beds."""
        w = self.world
        asks = {"bed-choice", "bed-hold", "bed-first", "bed-move"}
        return sum(
            (s.finished - s.started) / HOUR
            for c in w.truth.all(Case)
            if c.service in asks
            for s in w.steps_of(c.id)
            if s.workers and s.started is not None and s.finished is not None
        )

    def answer(self, task: str) -> tuple[str, str]:
        found: dict[str, Any] = self.record.get("Task", task) or {}
        return str(found["status"]), str((found.get("statusReason") or {}).get("text", ""))

    def held_for(self, patient: str) -> list[dict[str, Any]]:
        return [
            a for a in self.record.all("Appointment")
            if str(a["id"]).startswith("held-")
            and a["participant"][0]["actor"]["reference"] == f"Patient/{fhir_id(patient)}"
        ]  # fmt: skip

    def on_wards(self) -> list[Patient]:
        """Patients in a ward bed of their own, with nothing else going on about beds."""
        beds = {
            p.owner
            for p in self.world.truth.query(Place, status="held")
            if p.place_kind == "bed" and p.owner
        }
        found = []
        for patient in self.world.truth.all(Patient):
            stays = self.world.truth.query(Case, subject=patient.id, status="active")
            if (patient.unit or "").startswith("medical") and any(c.id in beds for c in stays):
                found.append(patient)
        return sorted(found, key=lambda p: p.id)


@pytest.fixture(scope="module")
def hospital() -> Hospital:
    """A day from empty: enough for a dozen patients on the wards."""
    h = Hospital()
    h.run(24)
    return h


def test_the_guide_has_an_example_of_each_ask_and_the_hospital_answers_it() -> None:
    asked = {json.loads(b)["code"]["coding"][0]["code"] for b in EXAMPLES.values()}
    assert asked == {"bed-choice", "bed-hold", "bed-first", "bed-move"}
    library = ContentLibrary(ROOT / "content")
    units = library.package(PackageKind.HOSPITAL, "community-200-beds").units
    demands = {d.service: d for d in units["patient-placement"].demand}
    assert all(demands[service].once and demands[service].withdrawable for service in asked)


def test_a_patient_is_moved_and_the_work_of_it_is_done(hospital: Hospital) -> None:
    w = hospital.world
    patient = hospital.on_wards()[0]
    there = next(u for u in ("medical-ward-1", "medical-ward-2") if u != patient.unit)
    task = hospital.post("move-request", patient.id, ward=there)
    [asked] = [r for r in w.truth.query(Request, subject=patient.id) if r.service == "bed-move"]
    assert asked.from_unit == patient.unit, "asked from where they lie, not from home"
    again = hospital.post("move-request", patient.id, ward=there)
    assert hospital.answer(again)[0] == "rejected"
    bed = next(
        h for c in w.truth.query(Case, subject=patient.id, status="active") for h in c.held
        if w.truth.require(Place, h).place_kind == "bed"
    )  # fmt: skip
    for _ in range(48):
        if w.truth.require(Patient, patient.id).unit == there:
            break
        hospital.run(0.25)
    left = hospital.record.get("Location", fhir_id(bed)) or {}
    assert left["operationalStatus"]["code"] == "H", "the bed they left is to be cleaned"
    hospital.run(3)
    assert hospital.answer(task) == ("completed", "")
    assert w.truth.require(Place, bed).state == "clean", "and has been"
    lies = [
        str(e["location"][-1]["location"]["reference"])
        for e in hospital.record.all("Encounter")
        if str(e["id"]).startswith("ward-")
        and e["subject"]["reference"] == f"Patient/{fhir_id(patient.id)}"
    ]
    assert lies and lies[-1].startswith(f"Location/{there}-bed-")


def test_each_ask_about_a_wait_is_done_or_refused_with_its_reason(hospital: Hospital) -> None:
    w = hospital.world
    lying = hospital.on_wards()
    # Nobody waits for one who has a bed: each is refused, and says so.
    for example in ("place-request", "hold-request", "first-request"):
        names = {"ward": "medical-ward-3", "bed": "medical-ward-3/bed-1"}
        task = hospital.post(example, lying[1].id, **names)
        hospital.run(2)
        status, why = hospital.answer(task)
        assert (status, why) == ("rejected", "No request for a place is open for this patient.")
    # One who does wait: every bed of the wards is taken, so there is time to ask.
    beds = [p for p in w.truth.query(Place, status="free") if p.place_kind == "bed"]
    for place in beds:
        w._set(place, status="held", owner="nobody")
    waiting = w.admit("clinic", 900)
    w._set(w.truth.require(Patient, waiting), needs={"inpatient-service": "medical"})
    w.request_service("inpatient-bed-placement", "patient", waiting)
    hospital.run(0.25)
    source = {w._source(c) for c in w.truth.query(Case, subject=waiting, status="active")}
    assert source == {"arrival"}, "one from home, as the office's order calls them"
    wanted = next(p for p in beds if p.unit == "medical-ward-4")
    held = hospital.post("hold-request", waiting, bed=wanted.id)
    first = hospital.post("first-request", waiting)
    for _ in range(60):
        if hospital.answer(held)[0] == hospital.answer(first)[0] == "completed":
            break
        hospital.run(0.05)
    assert hospital.answer(held) == ("completed", "") == hospital.answer(first)
    # The record says that it is held, and until when; and, once it cannot come to them, why not.
    about = f"Patient/{fhir_id(waiting)}"
    [said] = hospital.held_for(waiting)
    assert said["status"] == "pending", said
    assert said["start"] < said["end"]
    assert [p["actor"]["reference"] for p in said["participant"]] == [
        about, f"Location/{fhir_id(wanted.id)}"
    ]  # fmt: skip
    w.apply_change({"change": "close_unit", "unit": wanted.unit})
    [said] = hospital.held_for(waiting)
    assert said["status"] == "cancelled"
    assert said["cancelationReason"]["text"] == "That place is closed to new patients."
    w.apply_change({"change": "open_unit", "unit": wanted.unit})
    # Where they wait is in the search's input: a Task's requester cannot refer to a Location.
    clerk = next(t for t in hospital.record.all("Task") if (t.get("requester") or {}))
    inputs = {i["type"]["text"]: i for i in clerk["input"]}
    waits = inputs["Where the patient waits"]["valueReference"]["reference"]
    assert waits == f"Location/{clerk['requester']['display']}"


def test_a_ward_says_which_services_patients_it_takes(hospital: Hospital) -> None:
    """By the same words as a bed request's: whoever reads both can match them."""
    stays = [
        s for s in hospital.record.all("HealthcareService")
        if s["type"][0]["coding"][0]["code"] == "inpatient-stay"
    ]  # fmt: skip
    takes = {
        s["location"][0]["reference"].split("/")[1]: [
            c["code"] for x in s["specialty"] for c in x["coding"]
        ]
        for s in stays
    }
    assert takes["surgical-ward-1"] == ["surgical"]
    assert {tuple(v) for k, v in takes.items() if k.startswith("medical")} == {("medical",)}
    wanted = {
        i["valueString"]
        for t in hospital.record.all("Task")
        for i in t.get("input", [])
        if "valueString" in i
    }
    assert wanted <= {"medical", "surgical"} and wanted


def test_an_attendance_says_what_it_is() -> None:
    library = ContentLibrary(ROOT / "content")
    unit = library.package(PackageKind.HOSPITAL, "community-200-beds").units["critical-care"]
    body = unit.templates["response-note"]["body"]
    assert body["type"] == [{"text": "Response team attendance"}] and body["period"]


def test_an_ask_withdrawn_before_the_office_looks_takes_none_of_its_time() -> None:
    """Each of the four, asked while the one coordinator is at something else."""
    hospital = Hospital()
    hospital.run(24)
    w = hospital.world
    lying = hospital.on_wards()
    names = {"ward": "medical-ward-3", "bed": "medical-ward-3/bed-1"}
    before = hospital.looking()
    # The first keeps the coordinator busy, so nobody has begun the others.
    kept = hospital.post("first-request", lying[0].id)
    for _ in range(200):
        if hospital.begun(kept):
            break
        hospital.run(0.01)
    asked = [
        hospital.post(example, lying[1].id, **names)
        for example in ("place-request", "hold-request", "first-request", "move-request")
    ]
    for task in asked:
        hospital.withdraw(task, "somebody-else")
        assert hospital.answer(task)[0] == "in-progress"
        hospital.withdraw(task)
        assert hospital.answer(task) == ("cancelled", "Withdrawn by whoever asked.")
    hospital.withdraw(kept)
    assert hospital.answer(kept) == ("in-progress", "It has begun, and goes on.")
    hospital.run(4)
    assert hospital.answer(kept)[0] == "rejected", "looked at: nobody waits for them"
    assert w.truth.require(Patient, lying[1].id).unit == lying[1].unit
    assert 0 < hospital.looking() - before < 0.2, "one look, and only one"
    searches = [
        t for t in hospital.record.all("Task")
        if str(t["id"]).startswith("bed-") and t["status"] == "in-progress"
        and t["for"]["reference"] == f"Patient/{fhir_id(lying[1].id)}"
    ]  # fmt: skip
    assert not searches, "nor does the record still say that a bed is looked for"


def test_a_move_withdrawn_gives_up_the_bed_held_for_it() -> None:
    """Asked for a full ward, with a bed there held for it: the record of the hold ends too."""
    hospital = Hospital()
    hospital.run(24)
    w = hospital.world
    patient = next(p for p in hospital.on_wards() if p.unit != "medical-ward-4")
    for place in w.truth.query(Place, status="free"):
        if place.place_kind == "bed":
            w._set(place, status="held", owner="nobody")
    bed = next(p for p in w.truth.query(Place, unit="medical-ward-4") if p.place_kind == "bed")
    move = hospital.post("move-request", patient.id, ward="medical-ward-4")
    held = hospital.post("hold-request", patient.id, bed=bed.id)
    for _ in range(60):
        if hospital.answer(held)[0] == "completed":
            break
        hospital.run(0.05)
    [said] = hospital.held_for(patient.id)
    assert said["status"] == "pending", hospital.answer(held)
    hospital.withdraw(move)
    assert hospital.answer(move) == ("cancelled", "Withdrawn by whoever asked.")
    [said] = hospital.held_for(patient.id)
    assert said["status"] == "cancelled"
    assert said["cancelationReason"]["text"] == "Withdrawn by whoever asked."


def test_every_code_the_guide_reads_by_is_one_the_hospital_writes(hospital: Hospital) -> None:
    kinds = {str(t["code"]["coding"][0]["code"]) for t in hospital.record.all("Task")
             if str(t["id"]).startswith("bed-")}  # fmt: skip
    assert "inpatient-bed-placement" in kinds
    assert any(str(a["id"]).startswith("kept-") for a in hospital.record.all("Appointment"))
    expected = [o for o in hospital.record.all("Observation")
                if o["code"]["coding"][0]["code"] == "94664-0"]  # fmt: skip
    assert expected and all(o["status"] == "preliminary" for o in expected)
    said = {
        str((loc.get("operationalStatus") or {}).get("code"))
        for loc in hospital.record.all("Location")
    }
    assert {"O", "U"} <= said


def test_the_three_scenarios_meet_in_the_same_beds_and_the_same_nurses() -> None:
    """No switch (decision 485): each crossing the plan names is in how the units are made."""
    library = ContentLibrary(ROOT / "content")
    units = library.package(PackageKind.HOSPITAL, "community-200-beds").units
    ward = units["medical-ward"]
    chains = {c.chain: c for c in ward.chains}
    # Whoever settles a patient in is whoever looks at patients.
    looks = {role for s in chains["assess"].steps for role in s.who}
    settles = {role for s in chains["settle-in"].steps for role in s.who}
    assert settles and settles <= looks
    # A bed in intensive care is given up only for a ward bed, which the office finds, clean.
    out = next(c for c in units["critical-care"].chains if c.chain == "icu-stay")
    steps = {s.step: s for s in out.steps}
    assert "bed-had" in steps["transfer-out"].after
    assert steps["bed-had"].waits_for == "inpatient-bed-placement"
    find = next(
        s
        for c in units["patient-placement"].chains
        if c.chain == "find-a-ward-bed"
        for s in c.steps
    )
    assert find.reserves is not None and find.reserves.state == "clean"
    # A patient who gets worse is not fit to go, so their bed is not about to be free.
    assert next(d for d in ward.demand if d.service == "inpatient-stay").placed_by


def test_the_office_ranks_every_place_a_bed_is_asked_from() -> None:
    """A place left out of the order would come last of all: after everyone, for ever."""
    library = ContentLibrary(ROOT / "content")
    hospital = library.package(PackageKind.HOSPITAL, "community-200-beds")
    behaviour = library.package(PackageKind.BEHAVIOUR, "clinical-beds")
    beds = {"inpatient-bed-placement", "critical-care-bed-placement"}
    found_by_office = {
        kind
        for kind, unit in hospital.units.items()
        if any(d.placed_by in beds for d in unit.demand)
        or any(a.service in beds for c in unit.chains for s in c.steps for a in s.asks_for)
    }
    asked_from = {u.id for u in hospital.hospital.units if u.definition in found_by_office}
    ranked = set(behaviour.parameters["source-order"].by_key)
    assert asked_from and asked_from | {"arrival"} == ranked  # from home
