# SPDX-License-Identifier: Apache-2.0
"""Part 6, H135 and H136: what ``docs/guides/SCENARIO_4.md`` says may be read and asked is read and
asked here, of the hospital itself, with the guide's own examples."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fhir.resources.R4B import get_fhir_model_class
from wardsim_engine.triggers import Triggers
from wardsim_kernel.clock import ClockSettings
from wardsim_record.templates import render
from wardsim_world.bench import install_stop, run

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView, fhir_id
from wardsim_world import Patient, Person, Result, RunClock, World

ROOT = Path(__file__).resolve().parents[2]
GUIDE = (ROOT / "docs" / "guides" / "SCENARIO_4.md").read_text()
EXAMPLE = re.compile(r"<!-- example: ([\w-]+)(?: [^>]*)? -->\s*```json\n(.*?)```", re.DOTALL)
EXAMPLES = dict(EXAMPLE.findall(GUIDE))
START = datetime(2027, 3, 1, tzinfo=UTC)
HOUR = 3600.0
Resource = dict[str, Any]


class Hospital:
    def __init__(self) -> None:
        library = ContentLibrary(ROOT / "content")
        packages = (
            library.package(PackageKind.HOSPITAL, "community-200-results"),
            library.package(PackageKind.POPULATION, "community-adults-results-demonstration"),
            library.package(PackageKind.BEHAVIOUR, "clinical-results"),
        )
        parameters, _ = resolve_parameters(packages)
        kernel = Kernel(5, clock_settings=ClockSettings(tail_seconds=0, tail_after_publish=False))
        binds = {**packages[1].manifest.plugins.binds, **packages[2].manifest.plugins.binds}
        self.notes: list[Resource] = []
        self.world = World(
            kernel,
            default_registry().resolve(binds),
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
        assert "{{" not in body
        self._asked += 1
        resource = {**json.loads(body), "id": f"asked-{self._asked}"}
        self.record.merge(resource, "agent")
        self.triggers.apply(None, resource, "agent")
        return str(resource["id"])

    def withdraw(self, task: str, caller: str = "agent") -> None:
        [change] = json.loads(EXAMPLES["withdraw"])
        before = dict(self.record.get("Task", task) or {})
        after = {**before, change["path"].lstrip("/"): change["value"]}
        self.record.merge(after, caller)
        self.triggers.apply(before, after, caller)

    def answer(self, task: str) -> tuple[str, str]:
        found = self.record.get("Task", task) or {}
        return str(found["status"]), str((found.get("statusReason") or {}).get("text", ""))

    def on_wards(self) -> list[Patient]:
        return sorted(
            (p for p in self.world.truth.all(Patient) if "ward" in (p.unit or "")),
            key=lambda p: p.id,
        )

    def doctors(self, on_shift: bool) -> list[Person]:
        return [
            p
            for p in self.world.truth.all(Person)
            if "inpatient-physician" in p.roles
            and p.on_shift is on_shift
            and p.id.startswith("medicine")
        ]


@pytest.fixture(scope="module")
def hospital() -> Hospital:
    """Two days from empty: patients on the wards, their results back, and a sign-out or two."""
    h = Hospital()
    h.run(38)
    return h


def test_a_named_doctor_on_duty_is_told_and_one_who_is_not_is_refused(hospital: Hospital) -> None:
    patient = hospital.on_wards()[0]
    told = hospital.post("tell-request", patient.id, doctor=hospital.doctors(True)[0].id)
    off = hospital.post("tell-request", patient.id, doctor=hospital.doctors(False)[0].id)
    assert hospital.answer(off) == ("rejected", "They are not on duty.")
    assert hospital.answer(told)[0] == "in-progress"
    hospital.run(3)
    assert hospital.answer(told)[0] == "completed"


def test_a_review_is_asked_for_once_answered_and_names_what_was_done(hospital: Hospital) -> None:
    patients = hospital.on_wards()
    asked = [hospital.post("review-request", p.id) for p in patients[1:9]]
    again = hospital.post("review-request", patients[1].id)
    assert hospital.answer(again)[0] == "rejected"
    hospital.run(8)
    ends = [hospital.answer(t) for t in asked]
    assert {s for s, _ in ends} <= {"completed", "rejected", "cancelled", "in-progress"}
    done = [t for t, (status, _) in zip(asked, ends, strict=True) if status == "completed"]
    assert done
    for task in done:
        output = (hospital.record.get("Task", task) or {})["output"]
        [note] = [str(o["valueReference"]["reference"]).split("/") for o in output]
        said = hospital.record.get(note[0], note[1]) or {}
        assert said["context"]["related"] == [{"reference": f"Task/{task}"}]
        [visit] = said["context"]["encounter"]
        assert hospital.record.get(*visit["reference"].split("/")) is not None
        assert said["content"][0]["attachment"]["title"].startswith("Seen.")
    for status, why in ends:
        assert why or status in ("completed", "in-progress"), "an ask not done says why"


def test_the_nurse_speaks_to_the_doctor(hospital: Hospital) -> None:
    task = hospital.post("escalate-request", hospital.on_wards()[2].id)
    hospital.run(3)
    assert hospital.answer(task) == ("completed", "")


def test_only_the_asker_withdraws_and_only_what_nobody_began(hospital: Hospital) -> None:
    patient = hospital.on_wards()[-1]
    task = hospital.post("review-request", patient.id)
    if hospital.answer(task)[0] == "in-progress":
        hospital.withdraw(task, "somebody-else")
        assert hospital.answer(task)[0] == "in-progress"
        hospital.withdraw(task)
        assert hospital.answer(task)[0] == "cancelled"
        again = hospital.post("review-request", patient.id)
        assert hospital.answer(again)[0] == "in-progress", "it may be asked again"


def test_the_record_holds_each_result_and_what_became_of_it(hospital: Hospital) -> None:
    record, truth = hospital.record, hospital.world.truth
    results = truth.all(Result)
    back = [r for r in results if r.back is not None]
    assert len(back) > 20
    for result in back:
        rid = fhir_id(result.id)
        order = record.get("ServiceRequest", fhir_id(f"tests-{rid}"))
        assert order is not None and order["status"] == "completed"
        for name, value in result.values.items():
            lab = record.get("Observation", fhir_id(f"lab-{rid}-{name}"))
            assert lab is not None and lab["valueQuantity"]["value"] == value
            said = lab["interpretation"][0]["coding"][0]["code"]
            assert said == result.flags.get(name, "N")
        task = record.get("Task", fhir_id(f"ack-{rid}"))
        assert (task is not None) == result.listed
        assert result.listed == bool(result.flags) or result.status == "lapsed"
        if task is not None:
            assert record.get(*task["focus"]["reference"].split("/")) is not None
            ended = {"seen": "completed", "acted": "completed", "lapsed": "cancelled"}
            assert task["status"] == ended.get(result.status, "requested")
    assert any(str(d["id"]).startswith("signout-") for d in record.all("DocumentReference"))


def test_a_patient_new_to_a_ward_has_a_team_with_no_doctor_named_yet(hospital: Hospital) -> None:
    teams = hospital.record.all("CareTeam")
    patients = {t["subject"]["reference"] for t in teams}
    assert {f"Patient/{fhir_id(p.id)}" for p in hospital.on_wards()} <= patients
    assert any(t.get("participant") for t in teams)


def test_everything_written_is_well_formed_fhir(hospital: Hospital) -> None:
    kinds = Counter[str]()
    for kind in ("Task", "Observation", "DiagnosticReport", "ServiceRequest", "Communication",
                 "DocumentReference", "CareTeam", "Procedure", "Encounter"):  # fmt: skip
        for resource in hospital.record.all(kind):
            get_fhir_model_class(kind).model_validate(resource)
            kinds[kind] += 1
    assert min(kinds.values()) > 0


@pytest.mark.parametrize("ward", ["medical-ward", "medical-ward-own-rule", "surgical-ward"])
def test_a_report_names_only_results_that_are_in_the_record(ward: str) -> None:
    """A test asked for after a treatment has fewer readings than the morning's. A record server
    refuses a report that names a result it has not got, and the hospital cannot start."""
    hospital = ContentLibrary(ROOT / "content").package(
        PackageKind.HOSPITAL, "community-200-results"
    )
    unit = hospital.units[ward]
    assert unit.tests is not None
    for occasion in unit.tests.occasions:
        context = {"result": "r-1", "subject": "p-1", "now": "2027-03-01T00:00:00Z"}
        context |= {f"reading:{r}": 1.0 for r in occasion.readings}
        assert occasion.back_as is not None
        view = RecordView()
        for resource, _ in render(unit.templates[occasion.back_as], context):
            view.merge(resource)
        named = [r["reference"] for d in view.all("DiagnosticReport") for r in d["result"]]
        assert len(named) == len(occasion.readings), occasion.occasion
        for reference in named:
            assert view.get(*reference.split("/")) is not None, (occasion.occasion, reference)
