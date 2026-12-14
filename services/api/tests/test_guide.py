# SPDX-License-Identifier: Apache-2.0
"""The guide says what the simulator does (phase H25).

The guide under ``docs/fhir-ig`` is what an agent builder works from. These tests fail if it
drifts: a refusal that is not on the variations page, an extension that is not defined, an API
reference that is not the one the service generates.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from wardsim_api.export_openapi import render
from wardsim_api.gateway import REFUSALS

from wardsim_record import base

REPO = Path(__file__).resolve().parents[3]
GUIDE = REPO / "docs" / "fhir-ig"
PAGES = GUIDE / "input" / "pagecontent"
FSH = "\n".join(p.read_text() for p in sorted((GUIDE / "input" / "fsh").glob("*.fsh")))
OURS = "http://wardsim.dev/fhir"


def page(name: str) -> str:
    return (PAGES / name).read_text()


def defined_urls() -> set[str]:
    return set(re.findall(r'\^url = "([^"]+)"', FSH))


def engine_urls() -> dict[str, str]:
    """Every URL of our own that the engine can write, by the constant that names it."""
    return {
        name: value
        for name, value in vars(base).items()
        if isinstance(value, str) and value.startswith(f"{OURS}/") and name.isupper()
    }


def content_urls() -> set[str]:
    found: set[str] = set()
    for path in (REPO / "content").rglob("*.yaml"):
        found.update(re.findall(rf"{re.escape(OURS)}/[A-Za-z]+/[a-z0-9-]+", path.read_text()))
    return found


# ================================================================== variations


def test_every_refusal_is_on_the_variations_page_word_for_word() -> None:
    variations = page("variations.md")
    for reason, (status, text) in REFUSALS.items():
        for sentence in text.split(". "):
            sentence = sentence.rstrip(".")
            assert sentence in variations, f"refusal '{reason}' is not on the variations page"
        assert f"| {status} |" in variations


def test_every_extension_and_code_system_is_defined_and_listed() -> None:
    variations = page("variations.md")
    defined = defined_urls()
    used = set(engine_urls().values()) | content_urls()
    assert len(used) >= 13
    for url in sorted(used):
        assert url in defined, f"{url} is written by the simulator and not defined in the guide"
        assert f"`{url.rsplit('/', 1)[1]}`" in variations, f"{url} is not on the variations page"
    # ...and nothing is defined that nothing writes.
    assert defined == used


def test_the_variations_page_names_what_the_plan_says_it_must() -> None:
    variations = page("variations.md").lower()
    for must in (
        "wall-clock",
        "subscriptions",
        "deliberately not in the record",
        "no domain validation on writes",
        "prefer: return=representation",
    ):
        assert must in variations, must


# ================================================================== the Shorthand


def test_the_shorthand_is_internally_consistent() -> None:
    """Not a compile — only SUSHI proves that — but every name used is a name defined."""
    names = set(re.findall(r"^(?:Extension|Profile|CodeSystem): (\w+)$", FSH, re.MULTILINE))
    ids = re.findall(r"^Id: ([a-z0-9-]+)$", FSH, re.MULTILINE)
    assert len(ids) == len(set(ids)) == len(names)
    for extension in re.findall(
        r"contains\s+(\w+) named|and\s+(\w+) named|^\s+(\w+) named", FSH, re.M
    ):
        used = next(name for name in extension if name)
        assert used in names, f"profile uses undefined extension {used}"
    for parent in re.findall(r"^Parent: (\w+)$", FSH, re.MULTILINE):
        assert parent in {
            "Location", "Device", "Practitioner", "PractitionerRole", "HealthcareService",
            "Communication", "Task", "Patient",
        }  # fmt: skip
    # An extension's url is its id under StructureDefinition; a code system's under CodeSystem.
    blocks = re.split(r"\n(?=(?:Extension|Profile|CodeSystem): )", FSH)
    for block in blocks:
        kind = re.match(r"(Extension|CodeSystem): ", block)
        if not kind:
            continue
        ident = re.search(r"^Id: ([a-z0-9-]+)$", block, re.MULTILINE)
        url = re.search(r'\^url = "([^"]+)"', block)
        assert ident and url
        folder = "StructureDefinition" if kind.group(1) == "Extension" else "CodeSystem"
        assert url.group(1) == f"{OURS}/{folder}/{ident.group(1)}"
        assert re.search(r'^Description: ".{40,}"$', block, re.MULTILINE), ident.group(1)


def test_the_fixed_purposes_in_the_guide_are_the_ones_the_engine_understands() -> None:
    from wardsim_plugins.interfaces import PURPOSES

    block = FSH.split("CodeSystem: RequestPurpose")[1].split("CodeSystem:")[0]
    assert set(re.findall(r"^\* #(\w+) ", block, re.MULTILINE)) == set(PURPOSES)
    catalogue = page("request-catalogue.md")
    for purpose in PURPOSES:
        assert f"`{purpose}`" in catalogue


# ================================================================== the reference


def test_the_api_reference_beside_the_guide_is_the_one_the_service_generates() -> None:
    kept = (GUIDE / "reference" / "openapi.json").read_text()
    assert kept == render(), "regenerate with: make openapi"
    paths = json.loads(kept)["paths"]
    reference = page("control-and-observer.md")
    for path in paths:
        if path.startswith("/api/observer/") and "{" not in path:
            assert path in reference, f"{path} is not in the control and observer reference"
    for path in (
        "/api/sim/work/start",
        "/api/sim/work/finish",
        "/api/sim/timers",
        "/api/manifests",
    ):
        assert path in paths and path in reference


def test_the_event_stream_page_matches_the_envelope() -> None:
    from wardsim_contracts.cloud_events import (
        STREAM_NAME,
        CloudEvent,
        CloudEventType,
        record_subject,
        timer_subject,
    )

    events = page("event-stream.md")
    for kind in CloudEventType:
        assert kind.value in events
    for field in CloudEvent.model_fields:
        assert f"`{field}`" in events, field
    assert STREAM_NAME in events
    assert (
        record_subject("Encounter", True, "ed-1") == "wardsim.event.record.Encounter.created.ed-1"
    )
    assert record_subject("Patient", False, None) == "wardsim.event.record.Patient.updated._"
    assert timer_subject("check-the-queue") == "wardsim.event.timer.check-the-queue"
    assert "wardsim.event.record.<ResourceType>.created.<unit>" in events
    assert "wardsim.event.timer.<topic>" in events


def test_every_page_the_index_names_exists_and_every_page_is_named() -> None:
    index = page("index.md")
    linked = set(re.findall(r"\]\(([a-z-]+\.md)\)", index))
    present = {p.name for p in PAGES.glob("*.md")} - {"index.md"}
    assert linked == present
