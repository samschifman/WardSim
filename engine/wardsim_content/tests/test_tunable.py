# SPDX-License-Identifier: Apache-2.0
"""Part 3, H64: tunable values with addresses, ranges and constraints; configurations."""

from __future__ import annotations

from pathlib import Path

import pytest
from wardsim_content.configurations import check_configuration, stands_in_for
from wardsim_content.schema import Parameter
from wardsim_content.tunable import (
    AddressError,
    apply_addresses,
    describe,
    parse_address,
    read,
    tunable_values,
    write,
)

from wardsim_content import ContentLibrary, PackageKind

FIXTURES = Path(__file__).parent / "fixtures" / "content"
CONTENT = Path(__file__).resolve().parents[3] / "content"


def fixture_packages(hospital: str = "fixture-a") -> tuple:  # type: ignore[type-arg]
    library = ContentLibrary(FIXTURES)
    return (
        library.package(PackageKind.HOSPITAL, hospital),
        library.package(PackageKind.POPULATION, "fixture-pop"),
        library.package(PackageKind.BEHAVIOUR, "fixture-plain"),
    )


def keyed() -> Parameter:
    return Parameter.model_validate(
        {
            "name": "keyed-shares",
            "kind": "share",
            "keyed_by": "urgency",
            "by_key": {
                "1": {"dist": "fixed", "value": 0.2, "unit": "share"},
                "2": {"dist": "fixed", "value": 0.4, "unit": "share"},
            },
            "traces_to": [],
            "confidence": "Assumed",
        }
    )


def test_an_address_names_one_number() -> None:
    a = parse_address("population/urgency-shares/table/2")
    assert (a.kind, a.parameter, a.key, a.field, a.entry) == (
        "population",
        "urgency-shares",
        None,
        "table",
        "2",
    )
    assert str(parse_address("hospital/x@nurse/value")) == "hospital/x@nurse/value"
    for bad in ("hospital/a-chain", "hospital/x/steps/3", "hospital/x/table", "binds/placement"):
        with pytest.raises(AddressError):
            parse_address(bad)


def test_a_keyed_share_a_table_entry_and_a_distribution_field_move_by_address() -> None:
    p = keyed()
    moved = write(p, parse_address("population/keyed-shares@2/value"), 0.5)
    assert read(moved, parse_address("population/keyed-shares@2/value")) == 0.5
    assert read(moved, parse_address("population/keyed-shares@1/value")) == 0.2
    packages = fixture_packages()
    overrides, done = apply_addresses(
        packages,
        {
            "hospital/greet-time/median": 6.5,
            "population/urgency-shares/table/1": 0.2,
            "population/urgency-shares/table/3": 0.5,
        },
    )
    assert overrides["greet-time"].value is not None
    assert overrides["greet-time"].value.median == 6.5
    assert overrides["urgency-shares"].value is not None
    assert overrides["urgency-shares"].value.table == {"1": 0.2, "2": 0.3, "3": 0.5}
    assert {d["address"] for d in done} == {
        "hospital/greet-time/median",
        "population/urgency-shares/table/1",
        "population/urgency-shares/table/3",
    }


def test_a_move_that_breaks_a_sum_to_one_is_refused_with_the_reason() -> None:
    with pytest.raises(AddressError, match="sum"):
        apply_addresses(fixture_packages(), {"population/urgency-shares/table/3": 0.7})


def test_a_move_outside_its_range_is_refused_unless_marked() -> None:
    with pytest.raises(AddressError, match="outside its range"):
        apply_addresses(fixture_packages(), {"hospital/tidy-time/value": 100})
    overrides, done = apply_addresses(
        fixture_packages(), {"hospital/tidy-time/value": {"value": 100, "beyond_range": True}}
    )
    assert done[0]["beyondRange"] is True
    with pytest.raises(AddressError, match="never moves a value beyond"):
        apply_addresses(
            fixture_packages(),
            {"hospital/tidy-time/value": {"value": 100, "beyond_range": True}},
            calibration=True,
        )


def conditions() -> tuple:  # type: ignore[type-arg]
    library = ContentLibrary(CONTENT)
    return (
        library.package(PackageKind.HOSPITAL, "community-200-conditions"),
        library.package(PackageKind.POPULATION, "community-adults-conditions"),
        library.package(PackageKind.BEHAVIOUR, "conditions"),
    )


def test_beds_and_high_confidence_values_are_refused_and_staffing_accepted() -> None:
    packages = conditions()
    with pytest.raises(AddressError):
        apply_addresses(packages, {"hospital/medical-ward-1/places/bed": 30}, calibration=True)
    high = next(t for t in tunable_values(packages) if t.confidence == "High")
    with pytest.raises(AddressError, match="High confidence"):
        apply_addresses(packages, {str(high.address): high.value}, calibration=True)
    _, done = apply_addresses(
        packages, {"hospital/staff-ed-1-emergency-nurse-day/value": 9}, calibration=True
    )
    assert done[0]["to"] == 9
    with pytest.raises(AddressError, match="whole"):
        apply_addresses(packages, {"hospital/staff-ed-1-emergency-nurse-day/value": 8.5})


def test_every_value_lies_in_its_range_and_every_movable_value_has_one() -> None:
    for packages in (conditions(), fixture_packages()):
        for value in tunable_values(packages):
            if value.movable:
                assert value.range is not None, value.address
            if value.range is not None and value.range_from == "written":
                low, high = value.range
                assert low <= value.value <= high, (str(value.address), value.value, value.range)


def test_only_assumed_and_low_values_move() -> None:
    for value in tunable_values(conditions()):
        if value.confidence in ("Medium", "High"):
            assert not value.movable


def test_an_assumed_value_without_a_range_moves_from_half_to_twice_itself() -> None:
    p = fixture_packages()[0].parameters["tidy-time"]
    info = describe("hospital", p, parse_address("hospital/tidy-time/value"))
    assert info.range == (5.0, 20.0) and info.range_from == "assumed-default"


def test_staffing_given_as_parameters_is_the_staffing_it_replaced() -> None:
    library = ContentLibrary(CONTENT)
    base = library.package(PackageKind.HOSPITAL, "community-200")
    tuned = library.package(PackageKind.HOSPITAL, "community-200-conditions")
    assert base.hospital is not None and tuned.hospital is not None
    from wardsim_content.loader import staff_number

    for unit in base.hospital.units:
        other = next(u for u in tuned.hospital.units if u.id == unit.id)
        for role, shifts in unit.staff.items():
            for shift, count in shifts.items():
                given = other.staff[role][shift]
                assert staff_number(tuned, given) == count, (unit.id, role, shift)


def test_a_configuration_names_packages_that_exist_and_stand_in_only_for_their_base() -> None:
    assert check_configuration(FIXTURES, "fixture-tuned") == []
    library = ContentLibrary(FIXTURES)
    assert stands_in_for(library, PackageKind.HOSPITAL, "fixture-a-tuned", "fixture-a")
    assert not stands_in_for(library, PackageKind.HOSPITAL, "fixture-a-tuned", "fixture-b")


def test_every_shipped_configuration_names_packages_that_exist() -> None:
    from wardsim_content.configurations import configuration_names

    for name in configuration_names(CONTENT):
        assert check_configuration(CONTENT, name) == []


def test_a_calibrated_package_holds_parameter_values_only_and_loads(tmp_path: Path) -> None:
    import shutil

    from wardsim_content.tunable import extend_package

    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    library = ContentLibrary(content)
    base = library.package(PackageKind.HOSPITAL, "fixture-a")
    files = extend_package(
        (base,),
        "hospital",
        "fixture-a",
        "fixture-a-cal",
        {"hospital/tidy-time/value": 12, "hospital/greet-time/median": 6},
        {"standard": "invented", "calibration": "cal-1", "digest": "abc"},
        content / "hospitals" / "fixture-a-cal",
    )
    assert files == ["package.yaml", "parameters.yaml"]
    assert sorted(p.name for p in (content / "hospitals" / "fixture-a-cal").iterdir()) == files
    tuned = ContentLibrary(content).package(PackageKind.HOSPITAL, "fixture-a-cal")
    tidy = tuned.parameters["tidy-time"]
    assert tidy.value is not None and tidy.value.value == 12
    assert tidy.calibrated is not None and tidy.calibrated.calibration == "cal-1"
    assert tidy.traces_to == base.parameters["tidy-time"].traces_to
    assert tuned.parameters["leave-time"] == base.parameters["leave-time"]
    text = (content / "hospitals" / "fixture-a-cal" / "parameters.yaml").read_text()
    assert text.startswith("# SPDX-License-Identifier") and "GENERATED" in text
    with pytest.raises(AddressError):
        extend_package(
            (base,),
            "hospital",
            "fixture-a",
            "x",
            {"hospital/tidy-time/value": 100},
            {"standard": "s", "calibration": "c", "digest": "d"},
            tmp_path / "x",
        )
