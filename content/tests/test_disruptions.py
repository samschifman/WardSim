# SPDX-License-Identifier: Apache-2.0
"""The disruptions library (H44): things that go wrong, scripted, named and described."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from wardsim_content.offsets import resolve_changes, resolve_offset
from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import EntryKind, Kernel
from wardsim_plugins import default_registry
from wardsim_world import RunClock, World

CONTENT = Path(__file__).resolve().parents[1]
DAY, HOUR = 86400.0, 3600.0
START = datetime(2027, 3, 1, tzinfo=UTC)
NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)


def hospital(name: str = "community-200", seed: int = 27) -> tuple[World, ListSink]:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, name),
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


LIBRARY = (
    "sick-call",
    "surge",
    "scanner-fault",
    "planned-maintenance",
    "staff-moved",
    "ward-closed",
    "sick-on-shift",
    "no-night-doctor",
)
KNOWN = {
    "scale_source", "set_state", "staff_absent", "staff_return", "move_staff", "device_fault",
    "device_maintenance", "remove_equipment", "close_unit", "open_unit",
}  # fmt: skip


def lay(world: World, name: str) -> None:
    script = ContentLibrary(CONTENT).disruption(name)
    for event in script.events:
        world.schedule_disruption(
            resolve_offset(event.at, START, script.parameters),
            resolve_changes([dict(c) for c in event.changes], START, script.parameters),
            name=event.name or script.disruption,
            description=event.description or script.description,
        )


def test_every_script_in_the_library_is_named_described_and_uses_known_changes() -> None:
    library = ContentLibrary(CONTENT)
    found = sorted(p.stem for p in (CONTENT / "disruptions").glob("*.yaml"))
    assert found == sorted(LIBRARY)
    for name in LIBRARY:
        script = library.disruption(name)
        assert script.disruption == name and script.description
        for event in script.events:
            assert event.name and event.description
            assert {c["change"] for c in event.changes} <= KNOWN


@pytest.fixture(scope="module")
def disrupted() -> tuple[World, ListSink]:
    world, sink = hospital(seed=44)
    for name in LIBRARY:
        lay(world, name)
    world.clock.set_horizon(9 * DAY)
    world.kernel.run_to_end()
    return world, sink


def test_each_disruption_happens_and_the_log_names_it(disrupted: tuple[World, ListSink]) -> None:
    _, sink = disrupted
    named = Counter(e.payload.get("name") for e in sink.entries if e.kind is EntryKind.DISRUPTION)
    for title in (
        "Two nurses off sick", "Nurses back", "Surge begins", "Surge ends", "CT scanner fails",
        "X-ray maintenance", "Nurses moved", "Ward closed", "Nurse gone home sick", "Nurse back",
    ):  # fmt: skip
        assert named[title] == 1, (title, named)


# ------------------------------------------- what each disruption does (C8, after the review)


def absences(sink: ListSink, unit: str, at: float) -> list[dict[str, Any]]:
    return [
        e.payload["after"]
        for e in sink.entries
        if e.payload.get("entityKind") == "person"
        and e.sim_time == at
        and (e.payload.get("after") or {}).get("status") == "absent"
        and (e.payload.get("before") or {}).get("status") != "absent"
        and e.payload["after"]["unit"] == unit
    ]


def test_c1_a_sick_call_takes_two_nurses_due_on_the_day_shift(
    disrupted: tuple[World, ListSink],
) -> None:
    _, sink = disrupted
    gone = absences(sink, "ed-1", 2 * DAY + 6 * HOUR)
    assert len(gone) == 2 and {p["shift"] for p in gone} == {"day"}
    assert {p["absence"] for p in gone} == {"sick"} and not any(p["on_shift"] for p in gone)


def test_c1_going_home_sick_takes_one_working_the_shift(disrupted: tuple[World, ListSink]) -> None:
    _, sink = disrupted
    gone = absences(sink, "medical-ward-1", 2 * DAY + 13 * HOUR)
    assert len(gone) == 1 and gone[0]["shift"] == "day" and gone[0]["on_shift"]


def test_c1_a_move_for_a_shift_takes_two_rostered_on_it(disrupted: tuple[World, ListSink]) -> None:
    world, sink = disrupted
    moves = [
        e.payload
        for e in sink.entries
        if e.payload.get("event") == "staff_move" and e.sim_time == 2 * DAY + 6.5 * HOUR
    ]
    assert len(moves) == 2 and all(m["accepted"] and m["reason"] == "planned" for m in moves)
    from wardsim_world import Person

    assert {world.truth.require(Person, m["person"]).shift for m in moves} == {"day"}


def test_c8_a_surge_raises_arrivals_in_its_hours(disrupted: tuple[World, ListSink]) -> None:
    _, sink = disrupted
    arrivals = [
        e.sim_time
        for e in sink.entries
        if e.payload.get("event") == "point"
        and e.payload.get("point") == "arrived"
        and e.payload.get("unit") == "ed-1"
    ]

    def between(day: int) -> int:
        return sum(1 for t in arrivals if day * DAY + 14 * HOUR <= t < day * DAY + 22 * HOUR)

    usual = sum(between(d) for d in (1, 2, 4, 5, 6)) / 5
    assert usual > 0 and between(3) / usual > 1.25  # the script says one and a half times


def test_c8_the_scanner_fault_and_the_maintenance_take_their_devices_for_their_hours(
    disrupted: tuple[World, ListSink],
) -> None:
    _, sink = disrupted
    out = [e for e in sink.entries if e.payload.get("event") == "device_out"]
    fault = [
        e
        for e in out
        if e.payload["equipment"] == "imaging-1/ct-scanner-1" and e.sim_time >= DAY + 10 * HOUR
    ]
    assert fault and fault[0].payload["why"] == "faulty" and fault[0].payload["seconds"] == 8 * HOUR
    upkeep = [
        e
        for e in out
        if e.payload["why"] == "maintenance"
        and "xray-machine" in e.payload["equipment"]
        and 4 * DAY + 6 * HOUR <= e.sim_time < 4 * DAY + 7 * HOUR
    ]
    assert upkeep and upkeep[0].payload["seconds"] == 4 * HOUR


def test_a_closed_ward_takes_nobody_new_and_opens_again(disrupted: tuple[World, ListSink]) -> None:
    _, sink = disrupted
    closed, opened = 5 * DAY + 8 * HOUR, 8 * DAY + 8 * HOUR
    admitted = [
        e.sim_time
        for e in sink.entries
        if e.payload.get("event") == "point"
        and e.payload.get("point") == "admitted-to-ward"
        and e.payload.get("unit") == "medical-ward-3"
    ]
    # Anyone whose bed was already held before it closed may still arrive in the first hours.
    assert not [t for t in admitted if closed + 4 * HOUR < t < opened]
    assert [t for t in admitted if t < closed] and [t for t in admitted if t > opened]
    assert any(e.payload.get("event") == "unit_opened" for e in sink.entries)


def test_c2_every_disruption_fits_every_hospital_and_one_that_does_not_is_refused() -> None:
    from wardsim_content.loader import disruption_fits

    library = ContentLibrary(CONTENT)
    for name in ("community-200", "community-200-fast-track", "community-200-stand-ins"):
        hospital_package = library.package(PackageKind.HOSPITAL, name)
        for script in LIBRARY:
            if script == "no-night-doctor":
                continue  # these have no teams of doctors: it is for the hospitals below
            if name == "community-200-stand-ins" and script in (
                "scanner-fault",
                "planned-maintenance",
            ):
                continue  # its imaging is a stand-in: no scanner to fail
            assert disruption_fits(library.disruption(script), hospital_package) == [], (
                name,
                script,
            )
    for name in ("community-200-wards", "community-200-beds", "community-200-results"):
        with_teams = library.package(PackageKind.HOSPITAL, name)
        assert disruption_fits(library.disruption("no-night-doctor"), with_teams) == []
    plain = library.package(PackageKind.HOSPITAL, "community-200")
    assert plain.hospital is not None
    object.__setattr__(plain.hospital, "absence_reasons", {})
    problems = disruption_fits(library.disruption("sick-call"), plain)
    assert problems and "absence reason 'sick'" in problems[0].message


def test_r1_15_a_planned_move_never_takes_a_nurse_off_sick() -> None:
    """A sick call and a move for the same shift: the move takes only those at work."""
    world, sink = hospital(seed=44)
    world.schedule_disruption(
        DAY + 6 * HOUR,
        [
            {
                "change": "staff_absent",
                "unit": "medical-ward-1",
                "role": "ward-nurse",
                "count": 2,
                "reason": "sick",
                "rostered_at": DAY + 7 * HOUR,
            }
        ],  # fmt: skip
        name="sick",
        description="sick",
    )
    world.schedule_disruption(
        DAY + 6.5 * HOUR,
        [
            {
                "change": "move_staff",
                "from": "medical-ward-1",
                "to": "medical-ward-2",
                "role": "ward-nurse",
                "count": 99,
                "rostered_at": DAY + 7 * HOUR,
            }
        ],  # fmt: skip
        name="moved",
        description="moved",
    )
    world.clock.set_horizon(DAY + 8 * HOUR)
    world.kernel.run_to_end()
    sick = {p["id"] for p in absences(sink, "medical-ward-1", DAY + 6 * HOUR)}
    moved = {
        e.payload["person"]
        for e in sink.entries
        if e.payload.get("event") == "staff_move" and e.payload.get("accepted")
    }
    assert len(sick) == 2 and moved and not (sick & moved)
    from wardsim_world import Person

    for person_id in sick:
        person = world.truth.require(Person, person_id)
        assert person.status == "absent" and person.unit == "medical-ward-1"


def test_r1_16_each_equipment_form_is_checked_against_kinds_and_counts() -> None:
    from types import SimpleNamespace

    from wardsim_content.loader import disruption_fits

    plain = ContentLibrary(CONTENT).package(PackageKind.HOSPITAL, "community-200")

    def check(*changes: dict[str, Any]) -> list[str]:
        script = SimpleNamespace(
            disruption="probe", events=[SimpleNamespace(changes=list(changes))]
        )
        return [p.message for p in disruption_fits(script, plain)]

    # A kind in a unit, as set_state names it, is supported.
    assert check({"change": "set_state", "unit": "ed-1", "equipment": "infusion-pump",
                  "state": "x"}) == []  # fmt: skip
    assert check({"change": "device_fault", "equipment": "ed-1/infusion-pump-9"}) == []
    # A device past the unit's count, or a kind the unit lacks, is refused.
    assert check({"change": "device_fault", "equipment": "ed-1/infusion-pump-99999"})
    assert check({"change": "device_fault", "equipment": "imaging-1/ct-scanner-99999"})
    assert check({"change": "set_state", "unit": "ed-1", "equipment": "ventilator", "state": "x"})
    assert check({"change": "device_fault", "unit": "ed-1", "kind": "ventilator"})
