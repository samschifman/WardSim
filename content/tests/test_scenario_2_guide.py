# SPDX-License-Identifier: Apache-2.0
"""Part 6, H113: what ``docs/guides/SCENARIO_2.md`` says may be asked and read is so."""

from __future__ import annotations

import dataclasses
import json
import re
from pathlib import Path
from typing import Any

import pytest

from wardsim_content import ContentLibrary, PackageKind, check_together

ROOT = Path(__file__).resolve().parents[2]
GUIDE = (ROOT / "docs" / "guides" / "SCENARIO_2.md").read_text()
EXAMPLE = re.compile(r"<!-- example: ([\w-]+)(?: [^>]*)? -->\s*```json\n(.*?)```", re.DOTALL)
WARDS = ("medical-ward", "medical-ward-own-rule", "surgical-ward")


@pytest.fixture(scope="module")
def units() -> dict[str, Any]:
    library = ContentLibrary(ROOT / "content")
    return dict(library.package(PackageKind.HOSPITAL, "community-200-wards").units)


def test_each_example_asks_for_a_service_every_ward_answers_for_its_own_patients(
    units: dict[str, Any],
) -> None:
    asked = {json.loads(body)["code"]["coding"][0]["code"] for _, body in EXAMPLE.findall(GUIDE)}
    assert asked == {"discharge-chase", "discharge-review", "result-told"}
    for ward in WARDS:
        demands = {d.service: d for d in units[ward].demand}
        for service in asked:
            assert demands[service].here_only and demands[service].once
            assert demands[service].ends_when_declined


def test_every_service_the_guide_names_as_one_to_ask_for_is_offered(units: dict[str, Any]) -> None:
    table = GUIDE.split("## What an agent may ask")[1].split("<!--")[0]
    named = set(re.findall(r"`([a-z]+-[a-z]+)`", table))
    offered = {s for u in units.values() for s in u.offers}
    assert named and named <= offered


def test_what_a_nurse_ringing_round_can_hurry_is_what_the_guide_says(units: dict[str, Any]) -> None:
    for ward in WARDS:
        chain = next(c for c in units[ward].chains if c.chain == "discharge-chase")
        assert set(chain.steps[0].hastens) == {
            "discharge-medicines", "therapy-assessment", "specialist-advice",
        }  # fmt: skip


def test_the_codes_the_guide_reads_by_are_the_ones_the_wards_write(units: dict[str, Any]) -> None:
    table = GUIDE.split("## What stands in the way")[1].split("## ")[0]
    codes = set(re.findall(r"`(\d{8,9}|\d+-\d)`", table))
    assert len(codes) > 7
    for ward in WARDS:
        written = json.dumps(units[ward].model_dump(mode="json")["templates"])
        assert {c for c in codes if c not in written} == set()


def test_a_background_or_dimension_nobody_has_is_refused_when_the_packages_are_put_together() -> (
    None
):
    library = ContentLibrary(ROOT / "content")
    h = library.package(PackageKind.HOSPITAL, "community-200-wards")
    p = library.package(PackageKind.POPULATION, "community-adults-wards")
    b = library.package(PackageKind.BEHAVIOUR, "clinical-wards")
    words = library.vocabularies()
    assert not check_together(h, p, b, words)
    name, unit = next(
        (k, u) for k, u in sorted(h.units.items()) if u.calls and u.calls.concern is not None
    )
    assert unit.calls is not None and unit.calls.concern is not None
    first, *rest = unit.calls.concern.about
    for field in ("needs_background", "dimension"):
        about = (first.model_copy(update={field: "mispelt"}), *rest)
        concern = unit.calls.concern.model_copy(update={"about": about})
        calls = unit.calls.model_copy(update={"concern": concern})
        units = {**h.units, name: unit.model_copy(update={"calls": calls})}
        found = check_together(dataclasses.replace(h, units=units), p, b, words)
        assert any("mispelt" in str(problem) for problem in found), field


def test_what_the_two_scenarios_ask_of_a_ward_is_the_same_peoples_time(
    units: dict[str, Any],
) -> None:
    """Part 6, H115: a look at a patient (scenario 1) and ringing round for one (scenario 2)."""
    for ward in WARDS:
        chains = {c.chain: c for c in units[ward].chains}
        looking, ringing = (
            {role for s in chains[name].steps for role in s.who}
            for name in ("assess", "discharge-chase")
        )
        assert looking & ringing, ward


def test_sending_a_patient_home_waits_for_the_written_order_and_nobodys_memory(
    units: dict[str, Any],
) -> None:
    """Regression (part 6): what a nurse was told could be lost at a change of shift, and with it
    the patient, whom nobody could then send home."""
    for ward in WARDS:
        steps = {s.step: s for c in units[ward].chains for s in c.steps if c.chain == "ward-stay"}
        assert not steps["discharge"].needs_known, ward
        before, seen = {"discharge"}, set()
        while before:
            name = before.pop()
            seen.add(name)
            before |= set(steps[name].after) - seen
        assert "discharge-order" in seen and steps["discharge-order"].documents_as, ward
