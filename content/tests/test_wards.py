# SPDX-License-Identifier: Apache-2.0
"""Wards, critical care and bed management (H41): an admitted patient goes to a real bed that
someone found, cleaned and staffed. Measured over weeks three to six of a six-week run, so the
empty start neither empties the wards nor cuts long stays short."""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink
from wardsim_world.entities import Staffing

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_world import Place, RunClock, World

#: The slow tier (`make test-slow`, nightly): a six-week run for tolerance bands, a calibration
#: check the judge now does against a standard. To be deleted once a judged baseline is part of a
#: release (the test clean-up, decision 2).
pytestmark = pytest.mark.slow

CONTENT = Path(__file__).resolve().parents[1]
DAY = 86400.0
START = datetime(2027, 3, 1, tzinfo=UTC)
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)
FROM, TO = 14 * DAY, 42 * DAY


def hospital(seed: int = 27) -> tuple[World, ListSink]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, "community-200"),
        library.package(PackageKind.POPULATION, "community-adults"),
        library.package(PackageKind.BEHAVIOUR, "plain"),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(seed, clock_settings=NO_AGENTS, sink=sink)
    world = World(
        kernel,
        default_registry().resolve(),
        *packages,
        library.vocabularies(),
        calendar=RunClock(start_weekday=START.weekday(), start_ordinal=START.date().toordinal()),
        parameters=parameters,
    )
    world.build()
    return world, sink


@pytest.fixture(scope="module")
def six_weeks() -> dict[str, Any]:
    world, sink = hospital()
    world.clock.set_horizon(TO)
    world.kernel.run_to_end()
    points: dict[str, dict[str, Any]] = defaultdict(dict)
    changes: list[tuple[float, str, int]] = []
    kinds = {"bed": "ward", "icu-bed": "icu"}
    for entry in sink.entries:
        payload = entry.payload
        if payload.get("event") == "point":
            points[payload["case"]].setdefault(payload["point"], entry.sim_time)
            points[payload["case"]]["unit"] = payload["unit"]
        after = payload.get("after") if payload.get("entityKind") == "place" else None
        if after and after["place_kind"] in kinds:
            was = (payload.get("before") or {}).get("status") == "held"
            if was != (after["status"] == "held"):
                changes.append((entry.sim_time, kinds[after["place_kind"]], 1 if not was else -1))
    level: Counter[str] = Counter()
    area: Counter[str] = Counter()
    last = FROM
    for at, group, delta in sorted(changes):
        if at > FROM:
            for g in ("ward", "icu"):
                area[g] += level[g] * (min(at, TO) - last)
            last = min(at, TO)
        level[group] += delta
    for g in ("ward", "icu"):
        area[g] += level[g] * (TO - last)
    beds = Counter()
    for place in world.truth.all(Place):
        if place.place_kind in kinds:
            beds[kinds[place.place_kind]] += 1
    waits = [
        e.payload
        for e in sink.entries
        if e.payload.get("event") == "waiting_for" and e.sim_time >= FROM
    ]
    return {
        "points": points,
        "occupancy": {g: area[g] / (TO - FROM) / beds[g] for g in ("ward", "icu")},
        "waits": waits,
    }


def stays(points: dict[str, Any], start: str, end: str) -> list[float]:
    return [
        (p[end] - p[start]) / DAY
        for p in points.values()
        if start in p and end in p and 7 * DAY <= p[start] <= 30 * DAY
    ]


def test_ward_occupancy_is_within_tolerance_of_the_register(six_weeks: dict[str, Any]) -> None:
    # bed_occupancy_rate: 75.3% of staffed beds (a comparison figure: produced, never loaded).
    assert 0.65 < six_weeks["occupancy"]["ward"] < 0.85, six_weeks["occupancy"]


def test_length_of_stay_is_within_tolerance_of_the_register(six_weeks: dict[str, Any]) -> None:
    # Two-thirds from the emergency department (mean 5.2 days) and a third direct (about 4.0):
    # about 4.8 days, plus the patient's own arrangements to leave.
    ward = stays(six_weeks["points"], "admitted-to-ward", "left-ward")
    assert len(ward) > 300
    assert 4.8 * 0.85 < statistics.fmean(ward) < 4.8 * 1.15
    icu = stays(six_weeks["points"], "admitted-to-critical-care", "left-critical-care")
    assert len(icu) > 20
    assert 1.57 * 0.75 < statistics.median(icu) < 1.57 * 1.35  # icu_los median 1.57 days


def test_discharges_come_in_the_afternoon_as_the_register_has_them(
    six_weeks: dict[str, Any],
) -> None:
    hours = sorted(
        (p["left-ward"] % DAY) / 3600
        for p in six_weeks["points"].values()
        if p.get("left-ward", 0) >= FROM
    )
    # discharge_hour_distribution: 13% by noon, median 15:00.
    assert sum(h < 12 for h in hours) / len(hours) < 0.25
    assert 14.0 <= statistics.median(hours) <= 16.0


def test_admitted_patients_wait_for_a_ward_bed_for_a_cause_the_log_names(
    six_weeks: dict[str, Any],
) -> None:
    causes = Counter(w["why"] for w in six_weeks["waits"] if w["why"].startswith("no_place"))
    assert causes  # beds run short at times
    assert set(causes) <= {"no_place_free", "no_place_ready", "no_place_staffed"}
    for wait in six_weeks["waits"]:
        if wait["why"].startswith("no_place"):
            assert {"free", "not_ready", "not_staffed", "place_kind"} <= set(wait)


def test_a_ward_short_of_staff_holds_beds_as_not_staffed() -> None:
    world, _ = hospital(seed=31)
    world.clock.set_horizon(5 * DAY)
    world.kernel.run_to_end()
    world.apply_change(
        {"change": "staff_absent", "unit": "medical-ward-1", "role": "ward-nurse", "count": 5}
    )
    staffing = world.truth.require(Staffing, "staffing/medical-ward-1/ward-nurse")
    assert (
        staffing.people <= 2 and staffing.over > 0
    )  # those left carry the patients, over the limit
    free = [p for p in world.truth.query(Place, unit="medical-ward-1") if p.status == "free"]
    assert free and not any(p.staffed for p in free)  # free beds nobody can take a patient into
