# SPDX-License-Identifier: Apache-2.0
"""Part 3, H69: a population sample predicts a run, patient for patient. (With the conditions
hospital: moved from the engine service's tests, which name no real content.)"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.bundle import read_entries
from wardsim_contracts.run_set import RunSet
from wardsim_engine.population import sample
from wardsim_engine.runner import run_one

CONTENT = Path(__file__).resolve().parents[1]
START = datetime.fromisoformat("2027-03-01T00:00:00+00:00")
POPULATION = "community-adults-conditions"


def patients_of(bundle: str) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for entry in read_entries(Path(bundle) / "log.ndjson"):
        p = entry["payload"]
        if p.get("entityKind") == "patient" and p.get("change") == "create":
            found[p["after"]["id"]] = p["after"]
    return found


def run(tmp_path: Path, name: str, **extra: Any) -> dict[str, dict[str, Any]]:
    spec = RunSet.model_validate(
        {"manifest": "hospital-two-weeks-conditions", "seeds": [3], "length": "1d", **extra}
    )
    outcome = run_one(CONTENT, spec, 3, tmp_path / name)
    assert outcome.bundle is not None
    return patients_of(outcome.bundle)


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, Any], dict[str, Any]]:
    tmp = tmp_path_factory.mktemp("runs")
    plain = run(tmp, "plain")
    longer_slots = run(
        tmp,
        "longer",
        overrides={
            "clinic-slot-length": {"value": {"dist": "fixed", "value": 40, "unit": "minutes"}}
        },
    )
    return plain, longer_slots


def same_patient(drawn: dict[str, Any], lived: dict[str, Any]) -> None:
    assert lived["journey"] == drawn["journey"]
    assert (lived["acuity"] or "") == drawn["acuity"]
    assert lived["needs"] == drawn["needs"]
    assert lived["durations"] == pytest.approx(drawn["durations"])


def test_every_arrival_of_a_run_is_in_the_sample_with_the_same_time_and_patient(
    runs: tuple[dict[str, Any], dict[str, Any]],
) -> None:
    plain, _ = runs
    drawn = sample(CONTENT, POPULATION, start=START, days=1.0, seed=3)
    by_id = {a.patient.id: a for a in drawn.arrivals}
    arrived = {pid: p for pid, p in plain.items() if p["booking"] is None}
    assert arrived and set(arrived) == set(by_id)
    for pid, lived in arrived.items():
        one = by_id[pid]
        assert lived["arrived"] == pytest.approx(one.at)
        same_patient(one.patient.model_dump(), lived)


def test_two_clinic_schedules_book_different_numbers_and_the_same_patients(
    runs: tuple[dict[str, Any], dict[str, Any]],
) -> None:
    plain, longer = runs

    def booked(found: dict[str, Any]) -> dict[str, Any]:
        return {pid: p for pid, p in found.items() if "/clinic/" in pid}

    a, b = booked(plain), booked(longer)
    assert a and b and len(a) != len(b)
    drawn = sample(
        CONTENT,
        POPULATION,
        start=START,
        days=1.0,
        seed=3,
        bookings={"clinic": max(len(a), len(b)) + 50},
    )
    by_id = {x.patient.id: x for x in drawn.bookings}
    for found in (a, b):
        for pid, lived in found.items():
            same_patient(by_id[pid].patient.model_dump(), lived)


def test_a_different_calendar_start_or_overrides_give_a_different_sample_and_identity() -> None:
    one = sample(CONTENT, POPULATION, start=START, days=1.0, seed=3)
    later = sample(
        CONTENT,
        POPULATION,
        start=datetime.fromisoformat("2027-03-03T06:00:00+00:00"),
        days=1.0,
        seed=3,
    )
    moved = sample(
        CONTENT,
        POPULATION,
        start=START,
        days=1.0,
        seed=3,
        overrides={"population/ed-arrivals-per-day/value": 130},
    )
    assert one.identity.digest != later.identity.digest != moved.identity.digest
    assert [a.at for a in one.arrivals] != [a.at for a in later.arrivals]
    assert len(moved.arrivals) > len(one.arrivals)
    again = sample(CONTENT, POPULATION, start=START, days=1.0, seed=3)
    assert json.dumps(again.model_dump(mode="json")) == json.dumps(one.model_dump(mode="json"))
