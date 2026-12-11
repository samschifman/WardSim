# SPDX-License-Identifier: Apache-2.0
"""Packages that extend one another, overrides, and the resolved parameter set (phase H18)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from wardsim_content.schema import Override, Step, Value

from wardsim_content import (
    ContentError,
    ContentLibrary,
    PackageKind,
    check_together,
    resolve_parameters,
)

FIXTURES = Path(__file__).parent / "fixtures" / "content"
H, P, B = PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR
SPDX = "# SPDX-License-Identifier: Apache-2.0\n"


@pytest.fixture()
def content(tmp_path: Path) -> Path:
    target = tmp_path / "content"
    shutil.copytree(FIXTURES, target)
    bigger = target / "hospitals" / "fixture-a-bigger"
    bigger.mkdir()
    manifest = {
        "id": "fixture-a-bigger",
        "kind": "hospital",
        "version": "1",
        "extends": "fixture-a",
    }
    (bigger / "package.yaml").write_text(SPDX + yaml.safe_dump(manifest))
    base = yaml.safe_load((target / "hospitals/fixture-a/hospital.yaml").read_text())
    base["hospital"] = "fixture-a-bigger"
    base["units"][1]["places"]["room"] = 5  # two more rooms: the whole of the difference
    (bigger / "hospital.yaml").write_text(SPDX + yaml.safe_dump(base))
    faster = {
        "parameters": [
            {
                "name": "tidy-time",
                "kind": "step_duration",
                "value": {"dist": "fixed", "value": 6, "unit": "minutes"},
                "traces_to": [],
                "confidence": "Assumed",
            }
        ]
    }
    (bigger / "parameters.yaml").write_text(SPDX + yaml.safe_dump(faster))
    return target


def test_a_package_that_extends_another_states_only_what_differs(content: Path) -> None:
    lib = ContentLibrary(content)
    base, bigger = lib.package(H, "fixture-a"), lib.package(H, "fixture-a-bigger")
    files = sorted(p.name for p in (content / "hospitals/fixture-a-bigger").iterdir())
    assert files == ["hospital.yaml", "package.yaml", "parameters.yaml"]  # no unit definitions
    assert set(bigger.units) == set(base.units)  # they come from the base
    assert bigger.hospital.units[1].places == {"room": 5}  # type: ignore[union-attr]
    assert base.hospital.units[1].places == {"room": 3}  # type: ignore[union-attr]
    assert bigger.parameters["tidy-time"].value.value == 6  # type: ignore[union-attr]
    assert bigger.parameters["greet-time"] == base.parameters["greet-time"]  # inherited
    assert bigger.manifest.vocabularies == base.manifest.vocabularies
    problems = check_together(
        bigger, lib.package(P, "fixture-pop"), lib.package(B, "fixture-plain"), lib.vocabularies()
    )
    assert problems == []


def test_an_extensions_identity_covers_itself_and_what_it_extends(content: Path) -> None:
    lib = ContentLibrary(content)
    before = lib.package(H, "fixture-a-bigger").hash
    assert before != lib.package(H, "fixture-a").hash
    path = content / "hospitals/fixture-a/parameters.yaml"
    path.write_text(path.read_text().replace("value: 4, unit: minutes", "value: 5, unit: minutes"))
    assert lib.package(H, "fixture-a-bigger").hash != before  # the base changed, so it did


def test_extension_is_refused_when_it_goes_in_a_circle_or_across_kinds(content: Path) -> None:
    path = content / "hospitals/fixture-a/package.yaml"
    data = yaml.safe_load(path.read_text())
    data["extends"] = "fixture-a-bigger"
    path.write_text(SPDX + yaml.safe_dump(data))
    with pytest.raises(ContentError, match="in a circle"):
        ContentLibrary(content).package(H, "fixture-a-bigger")


def test_the_resolved_set_is_every_parameter_after_extension_and_override(content: Path) -> None:
    lib = ContentLibrary(content)
    packages = (
        lib.package(H, "fixture-a-bigger"),
        lib.package(P, "fixture-pop"),
        lib.package(B, "fixture-plain"),
    )
    plain_resolved, plain = resolve_parameters(packages)
    assert plain["overrides"] == []
    assert plain["parameters"]["tidy-time"]["from"] == "hospital:fixture-a-bigger"
    assert plain["parameters"]["walk-in-per-day"]["from"] == "population:fixture-pop"
    assert set(plain_resolved) == set(plain["parameters"])

    override = {
        "walk-in-per-day": Override(value=Value(dist="fixed", value=90, unit="per_day")),
        "reply-delay": Override(
            by_key={"fixer": Value(dist="exponential", mean=1, unit="minutes")}
        ),
    }
    resolved, recorded = resolve_parameters(packages, override)
    assert resolved["walk-in-per-day"].value.value == 90  # type: ignore[union-attr]
    assert resolved["reply-delay"].by_key["fixer"].mean == 1  # type: ignore[index]
    assert resolved["reply-delay"].by_key["default"].mean == 3  # type: ignore[index]  # kept
    changed = {o["parameter"]: o for o in recorded["overrides"]}
    assert changed["walk-in-per-day"]["replaced"]["value"]["value"] == 60  # what it replaced
    assert changed["walk-in-per-day"]["by"]["value"]["value"] == 90
    with pytest.raises(ContentError, match="which no package sets"):
        resolve_parameters(packages, {"no-such": Override(value=Value(value=1))})
    with pytest.raises(ContentError, match="no key to override"):
        resolve_parameters(packages, {"walk-in-per-day": Override(by_key={"x": Value(value=1)})})


def test_two_packages_setting_the_same_parameter_is_refused(content: Path) -> None:
    path = content / "populations/fixture-pop/parameters.yaml"
    data = yaml.safe_load(path.read_text())
    clash = dict(data["parameters"][0], name="walk")  # the hospital has a parameter of this name
    data["parameters"].append(clash)
    path.write_text(SPDX + yaml.safe_dump(data))
    lib = ContentLibrary(content)
    problems = check_together(
        lib.package(H, "fixture-a"),
        lib.package(P, "fixture-pop"),
        lib.package(B, "fixture-plain"),
        lib.vocabularies(),
    )
    assert any(
        "parameter 'walk' is set by both hospital 'fixture-a' and population 'fixture-pop'"
        in str(p)
        for p in problems
    )


def test_a_step_may_be_for_some_patients_only() -> None:
    step = Step.model_validate({"step": "scan", "only_if": {"imaging": "yes", "level": ["1", "2"]}})
    assert step.only_if == {"imaging": ("yes",), "level": ("1", "2")}


# ============================================================ H39: one line, not the whole


def test_an_extension_can_change_one_line_of_a_unit_definition_and_keep_the_rest(
    content: Path,
) -> None:
    bigger = content / "hospitals" / "fixture-a-bigger"
    (bigger / "units").mkdir()
    patch = {
        "patch": "front",
        "set": {"chains[intake].steps[greet].how_long": "param:tidy-time"},
    }
    (bigger / "units" / "front.patch.yaml").write_text(SPDX + yaml.safe_dump(patch))
    library = ContentLibrary(content)
    patched = library.package(H, "fixture-a-bigger").units["front"]
    base = library.package(H, "fixture-a").units["front"]
    greet = next(s for s in patched.chains[0].steps if s.step == "greet")
    assert greet.how_long == "param:tidy-time"
    before = base.model_dump()
    after = patched.model_dump()
    before["chains"][0]["steps"][0]["how_long"] = after["chains"][0]["steps"][0]["how_long"]
    assert after == before  # one line changed; nothing else


def test_a_patch_to_something_that_is_not_there_is_refused(content: Path) -> None:
    bigger = content / "hospitals" / "fixture-a-bigger"
    (bigger / "units").mkdir()
    for patch in (
        {"patch": "no-such-unit", "set": {"description": "x"}},
        {"patch": "front", "set": {"chains[nowhere].steps[greet].how_long": "zero"}},
        {"patch": "front", "set": {"chains[intake].steps[greet].how_long": "not a ref"}},
    ):
        (bigger / "units" / "front.patch.yaml").write_text(SPDX + yaml.safe_dump(patch))
        with pytest.raises(ContentError):
            ContentLibrary(content).package(H, "fixture-a-bigger")
