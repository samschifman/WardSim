# SPDX-License-Identifier: Apache-2.0
"""Who things are lives in the record and nowhere else (H29; DECISIONS §20.138-139)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Patient, RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
START = datetime(2027, 3, 1, tzinfo=UTC)
HOUR, DAY = 3600.0, 86400.0
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)
MR = "http://terminology.hl7.org/CodeSystem/v2-0203"


def department(behaviour: str = "plain", seed: int = 5, days: float = 1.0) -> dict[str, Any]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(H, "community-200"),
        library.package(P, "community-adults"),
        library.package(B, behaviour),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(seed, clock_settings=NO_AGENTS, sink=sink)
    plugins = default_registry().resolve(dict(packages[2].manifest.plugins.binds))
    world = World(
        kernel,
        plugins,
        *packages,
        library.vocabularies(),
        calendar=RunClock(),
        parameters=parameters,
    )
    view = RecordView()
    writes: list[tuple[float, dict[str, Any]]] = []
    put = view.put

    def recording_put(resource: dict[str, Any], author: str = "") -> bool:
        writes.append((kernel.clock.now, resource))
        return put(resource, author)

    view.put = recording_put  # type: ignore[method-assign]
    documenter = Documenter(world, view, lambda s: START + timedelta(seconds=s))
    documenter.write_static()
    world.build()
    dumps: list[dict[str, Any]] = []
    # Look at the truth several times through the run, not only at its end.
    world.clock.register_handler("test.dump", lambda _p: dumps.append(world.truth.dump()))
    for step in range(1, 5):
        world.clock.schedule_event(days * DAY * step / 4 - 1.0, "test.dump", {})
    world.clock.set_horizon(days * DAY)
    kernel.run_to_end()
    return {"world": world, "view": view, "sink": sink, "dumps": dumps, "writes": writes}


@pytest.fixture(scope="module")
def plain() -> dict[str, Any]:
    return department()


def patients_on_record(run: dict[str, Any]) -> list[dict[str, Any]]:
    view: RecordView = run["view"]
    return [r for (kind, _), r in view._resources.items() if kind == "Patient"]


def first_write_with_a_name(run: dict[str, Any]) -> dict[str, float]:
    """When each patient's name first reached the record."""
    found: dict[str, float] = {}
    for at, resource in run["writes"]:
        if resource.get("resourceType") == "Patient" and resource.get("name"):
            found.setdefault(resource["id"], at)
    return found


def test_every_registered_patient_has_a_name_a_birth_date_a_sex_and_a_record_number(
    plain: dict[str, Any],
) -> None:
    patients = patients_on_record(plain)
    assert len(patients) > 60
    numbers = set()
    for patient in patients:
        assert patient["name"][0]["family"] and patient["name"][0]["given"][0]
        assert patient["gender"] in {"female", "male"}
        born = date.fromisoformat(patient["birthDate"])
        assert 18 <= (START.date() - born).days / 365.2425 < 115
        (identifier,) = patient["identifier"]
        assert identifier["type"]["coding"][0] == {"system": MR, "code": "MR"}
        numbers.add(identifier["value"])
    assert len(numbers) == len(patients)  # record numbers are unique


def test_a_patients_identity_reaches_the_record_when_registration_is_written(
    plain: dict[str, Any],
) -> None:
    named = first_write_with_a_name(plain)
    arrived = {
        e.payload["subject"]: e.sim_time
        for e in plain["sink"].entries
        if e.payload.get("event") == "point" and e.payload.get("point") == "arrived"
    }
    from wardsim_record.ids import fhir_id

    assert named
    for subject, at in arrived.items():
        assert named.get(fhir_id(subject)) == at  # at registration: not before, not later


def test_two_runs_of_one_seed_write_the_same_identities() -> None:
    one, two = department(days=0.5), department(days=0.5)
    assert patients_on_record(one) == patients_on_record(two)
    other = department(days=0.5, seed=6)
    assert patients_on_record(one) != patients_on_record(other)


def test_with_a_stale_record_the_identity_arrives_late_with_the_rest() -> None:
    stale = department("stale-record")
    named = first_write_with_a_name(stale)
    arrived = {
        e.payload["subject"]: e.sim_time
        for e in stale["sink"].entries
        if e.payload.get("event") == "point" and e.payload.get("point") == "arrived"
    }
    from wardsim_record.ids import fhir_id

    late = [s for s, at in arrived.items() if named.get(fhir_id(s), at) > at]
    assert late  # some registrations reached the record after the patient did
    assert all(named.get(fhir_id(s), at) >= at for s, at in arrived.items())  # none before


def strings_in(value: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(value, str):
        found.add(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            found.add(str(k))
            found |= strings_in(v)
    elif isinstance(value, list):
        for v in value:
            found |= strings_in(v)
    return found


def test_the_truth_holds_no_identity_and_no_display_name(plain: dict[str, Any]) -> None:
    """The rule tested (rule 4 of the part 2 plan): a dump of the truth store, taken through the
    run, holds no patient's name, birth date or record number, and no name content gives a
    person, a place, a unit or the hospital."""
    world: World = plain["world"]
    patients = patients_on_record(plain)
    view: RecordView = plain["view"]
    forbidden = set()
    for patient in patients:
        name = patient["name"][0]
        forbidden |= {name["family"], *name["given"], patient["birthDate"]}
        forbidden.add(patient["identifier"][0]["value"])
    for (kind, _), resource in view._resources.items():
        if kind in ("Practitioner",) and resource.get("name"):
            forbidden |= {resource["name"][0]["family"], *resource["name"][0]["given"]}
        if kind == "Location":
            forbidden.add(resource["name"])
    # A Location's name may be its id where content gives it no other name; ids are allowed.
    ids = {e["id"] for dump in plain["dumps"] for rows in dump["entities"].values() for e in rows}
    forbidden -= ids
    for dump in plain["dumps"]:
        held = strings_in(dump)
        assert not (held & forbidden), sorted(held & forbidden)[:10]
        assert "Community General Hospital" not in json.dumps(dump)
    # And the truth's patient carries no field for any of it.
    fields = set(Patient.__dataclass_fields__)
    assert not fields & {"name", "family", "given", "birth_date", "sex", "gender", "mrn"}
    assert world.population.identity is not None


def test_staff_places_and_units_are_named_in_the_record(plain: dict[str, Any]) -> None:
    view: RecordView = plain["view"]
    practitioners = [r for (k, _), r in view._resources.items() if k == "Practitioner"]
    assert practitioners and all(r["name"][0]["family"] for r in practitioners)
    names = {(r["name"][0]["family"], r["name"][0]["given"][0]) for r in practitioners}
    assert len(names) > len(practitioners) * 0.8  # people can be told apart
    bays = [r for (k, i), r in view._resources.items() if k == "Location" and "treatment-bay" in i]
    assert sorted(r["name"] for r in bays)[:2] == ["Bay 1", "Bay 10"]
    unit = view.get("Location", "ed-1")
    assert unit is not None and unit["name"] == "Emergency Department"
    roles = [r for (k, _), r in view._resources.items() if k == "PractitionerRole"]
    assert all(r["location"] and r["code"] for r in roles)  # the unit and the role


def test_a_departure_does_not_wipe_who_the_patient_is(plain: dict[str, Any]) -> None:
    departed = [p for p in patients_on_record(plain) if p.get("active") is False]
    assert departed and all(p.get("name") and p.get("birthDate") for p in departed)
