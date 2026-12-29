# SPDX-License-Identifier: Apache-2.0
"""The record says why each patient came (H30)."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_engine.population import sample
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink
from wardsim_record.ids import fhir_id

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import History, Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Patient, RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
START = datetime(2027, 3, 1, tzinfo=UTC)
DAY = 86400.0
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)
REASON = "http://wardsim.dev/fhir/CodeSystem/reason-for-visit"
SNOMED = "http://snomed.info/sct"


def run(days: int) -> dict[str, Any]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(H, "community-200"),
        library.package(P, "community-adults"),
        library.package(B, "plain"),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(8, clock_settings=NO_AGENTS, sink=sink)
    world = World(
        kernel,
        default_registry().resolve(),
        *packages,
        library.vocabularies(),
        calendar=RunClock(),
        parameters=parameters,
    )
    view = RecordView()
    Documenter(world, view, lambda s: START + timedelta(seconds=s)).write_static()
    world.build()
    world.clock.set_horizon(days * DAY)
    kernel.run_to_end()
    shares = packages[1].parameters["complaint-shares"].value.table
    assert shares is not None
    return {"view": view, "history": History(sink.entries), "shares": dict(shares)}


@pytest.fixture(scope="module")
def three_days() -> dict[str, Any]:
    """Three days: every visit's reason and condition are checked one by one."""
    return run(3)


def resources(view: RecordView, kind: str) -> list[dict[str, Any]]:
    return [r for (k, _), r in view._resources.items() if k == kind]


def test_every_finished_emergency_visit_has_a_reason_in_the_record(
    three_days: dict[str, Any],
) -> None:
    finished = [
        e
        for e in resources(three_days["view"], "Encounter")
        if e["status"] == "finished" and e["id"].startswith("ed-")  # emergency visits
    ]
    assert len(finished) > 200
    for encounter in finished:
        # Taken at registration, as a chief complaint is: even someone who left before triage
        # said why they came.
        (reason,) = encounter["reasonCode"]
        assert reason["coding"][0]["system"] == REASON and reason["coding"][0]["code"]


def test_the_record_says_the_reason_that_was_drawn(three_days: dict[str, Any]) -> None:
    patients = {fhir_id(p.id): p for p in three_days["history"].all(Patient)}
    checked = 0
    for encounter in resources(three_days["view"], "Encounter"):
        patient = patients.get(encounter["subject"]["reference"].removeprefix("Patient/"))
        if patient is None or "reasonCode" not in encounter:
            continue
        code = encounter["reasonCode"][0]["coding"][0]["code"]
        assert code == patient.needs["presenting-complaint"]
        checked += 1
    assert checked > 200


def test_the_share_of_each_reason_is_the_registers() -> None:
    """Among patients on no researched condition's journey, each reason's share is within
    three standard errors (and a point) of NHAMCS 2022 Table 9. Two weeks of arrivals drawn as a
    population sample, with no hospital run: a sample is a run's patients, one for one
    (``test_population_sample.py``), and the record says the reason drawn (the test above)."""
    library = ContentLibrary(CONTENT)
    shares = library.package(P, "community-adults").parameters["complaint-shares"].value.table
    assert shares is not None
    drawn = sample(CONTENT, "community-adults", start=START, days=14.0, seed=8)
    seen: dict[str, int] = {}
    for arrival in drawn.arrivals:
        needs = arrival.patient.needs
        if "presenting-complaint" in needs and "condition" not in needs:
            code = needs["presenting-complaint"]
            seen[code] = seen.get(code, 0) + 1
    n = sum(seen.values())
    total = sum(shares.values())
    assert n > 1000
    for code, share in shares.items():
        expected = share / total
        got = seen.get(code, 0) / n
        error = math.sqrt(expected * (1 - expected) / n)
        assert abs(got - expected) < 3 * error + 0.01, (code, got, expected)


def test_a_condition_is_recorded_only_for_a_patient_on_a_researched_condition(
    three_days: dict[str, Any],
) -> None:
    conditions = {c["subject"]["reference"]: c for c in resources(three_days["view"], "Condition")}
    with_condition = [p for p in three_days["history"].all(Patient) if "condition" in p.needs]
    assert conditions and with_condition
    for patient in three_days["history"].all(Patient):
        recorded = conditions.get(f"Patient/{fhir_id(patient.id)}")
        if "condition" not in patient.needs:
            assert recorded is None
        elif recorded is not None:  # recorded once a clinician has seen them
            assert recorded["code"]["coding"][0] == {
                "system": SNOMED,
                "code": patient.needs["condition"],
            }
            assert recorded["encounter"]["reference"].startswith("Encounter/ed-")
