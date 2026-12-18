# SPDX-License-Identifier: Apache-2.0
"""Part 5, H93 and H94: every example in ``docs/guides/SCENARIO_1.md`` is run against the clinical
content, so the published rule cannot drift from what the wards do."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from wardsim_world.readings import add_up

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters

ROOT = Path(__file__).resolve().parents[2]
GUIDE = ROOT / "docs" / "guides" / "SCENARIO_1.md"
CONTENT = ROOT / "content"
EXAMPLE = re.compile(r"<!-- example: ([\w-]+)(?: [^>]*)? -->\s*```(\w+)\n(.*?)```", re.DOTALL)
WARDS = ("medical-ward", "medical-ward-own-rule", "surgical-ward")
UNITS = {"h": 3600.0, "min": 60.0}


def examples() -> dict[str, str]:
    return {m.group(1): m.group(3) for m in EXAMPLE.finditer(GUIDE.read_text())}


def seconds(text: str) -> float:
    found = re.fullmatch(r"(\d+)(h|min)", text)
    assert found, text
    return float(found.group(1)) * UNITS[found.group(2)]


def hospital() -> Any:
    return ContentLibrary(CONTENT).package(PackageKind.HOSPITAL, "community-200-clinical")


def interval_of(param: str) -> float:
    packages = tuple(
        ContentLibrary(CONTENT).package(kind, name)
        for kind, name in (
            (PackageKind.HOSPITAL, "community-200-clinical"),
            (PackageKind.POPULATION, "community-adults-clinical"),
            (PackageKind.BEHAVIOUR, "clinical"),
        )
    )
    params, _ = resolve_parameters(packages)
    value = params[param[6:]].value
    assert value is not None and value.value is not None
    return float(value.value) * {"hours": 3600.0, "minutes": 60.0}[value.unit]


def test_every_example_the_tests_run_is_in_the_guide() -> None:
    assert set(examples()) >= {"calling-rule", "worked-example", "assess-request", "call-request"}


@pytest.mark.parametrize("ward", WARDS)
def test_the_published_rule_is_what_each_ward_does(ward: str) -> None:
    rule = yaml.safe_load(examples()["calling-rule"])
    unit = hospital().units[ward]
    due = next(d for d in unit.dues if d.due == "observations")
    assert due.score == rule["score"]
    bands = rule["observations"]
    assert bands[0]["at_least"] == 0 and seconds(bands[0]["every"]) == interval_of(due.every)
    for published, used in zip(bands[1:], due.every_by_score, strict=True):
        assert published["at_least"] == used.at_least
        assert published.get("part_at_least") == used.part_at_least
        assert seconds(published["every"]) == interval_of(used.every)
    assert unit.calls is not None and unit.calls.score == rule["score"]
    assert unit.calls.level == rule["calls"]["at_least"]
    assert unit.calls.review is not None
    assert unit.calls.review.level == rule["review"]["at_least"]
    assert unit.calls.review.part_level == rule["review"]["part_at_least"]


def test_the_worked_example_comes_out_as_the_guide_says() -> None:
    example = yaml.safe_load(examples()["worked-example"])
    rule = yaml.safe_load(examples()["calling-rule"])
    score = next(s for s in hospital().hospital.scores if s.score == rule["score"])
    scored = add_up(score, example["readings"], tuple(example["background"]))
    assert scored.total == example["news2"]
    reached = [
        b
        for b in rule["observations"]
        if scored.total >= b["at_least"] or scored.top_part >= b.get("part_at_least", 99)
    ]
    assert seconds(reached[-1]["every"]) == seconds(example["next-observation"])
    calls = scored.total >= rule["calls"]["at_least"]
    review = not calls and (
        scored.total >= rule["review"]["at_least"]
        or scored.top_part >= rule["review"]["part_at_least"]
    )
    assert example["asks-for"] == ("call" if calls else "review" if review else "nothing")


@pytest.mark.parametrize(
    ("name", "service"), [("assess-request", "assessment"), ("call-request", "rapid-response")]
)
def test_each_request_asks_for_a_service_the_clinical_hospital_offers(
    name: str, service: str
) -> None:
    task = json.loads(examples()[name].replace("{{patient}}", "p1"))
    coding = task["code"]["coding"][0]
    assert coding["system"] == "http://wardsim.dev/fhir/CodeSystem/service"
    assert coding["code"] == service
    offering = [u for u in hospital().units.values() if service in u.offers]
    assert offering
    if service == "assessment":  # asked of the ward the patient lies on, never another
        for unit in offering:
            assert all(d.here_only for d in unit.demand if d.service == service)
