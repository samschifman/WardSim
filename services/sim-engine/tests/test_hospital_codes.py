# SPDX-License-Identifier: Apache-2.0
"""Every code content uses is looked up before it is relied on (phase H18)."""

from __future__ import annotations

import shutil
from pathlib import Path

from wardsim_engine.codes import codes_of_content, codings_in, verify

FIXTURES = (
    Path(__file__).resolve().parents[3]
    / "engine"
    / "wardsim_content"
    / "tests"
    / "fixtures"
    / "content"
)


def test_codes_are_found_wherever_they_sit_in_a_template() -> None:
    template = {
        "resource": "Encounter",
        "body": {
            "class": {"system": "http://a", "code": "X"},
            "type": [
                {
                    "coding": [
                        {"system": "http://b", "code": "Y"},
                        {"system": "http://b", "code": "{need:z}"},
                    ]
                }
            ],
        },
    }
    assert codings_in(template) == {
        ("http://a", "X"),
        ("http://b", "Y"),
    }  # a placeholder is not a code


def test_content_is_checked_and_a_code_that_does_not_resolve_is_reported(tmp_path: Path) -> None:
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    unit = content / "hospitals" / "fixture-a" / "units" / "front.yaml"
    unit.write_text(
        unit.read_text()
        + """  coded:
    resource: Encounter
    id: "enc-{subject}"
    body:
      class: {system: "http://terminology.hl7.org/CodeSystem/v3-ActCode", code: EMER}
      priority: {coding: [{system: "http://example.org/made-up", code: NOPE}]}
      type: [{coding: [{system: "http://wardsim.dev/fhir/CodeSystem/visit", code: walk-in}]}]
"""
    )
    used = codes_of_content(content)
    assert ("http://terminology.hl7.org/CodeSystem/v3-ActCode", "EMER") in used

    def fake(system: str, code: str) -> str | None:
        return "emergency" if code == "EMER" else None

    lines, missing = verify(content, fake)
    assert missing == ["http://example.org/made-up|NOPE"]
    assert any(line.startswith("ok") and "EMER" in line for line in lines)
    assert any(line.startswith("ours") and "walk-in" in line for line in lines)
    assert any(line.startswith("NOT FOUND") and "fixture-a/front/coded" in line for line in lines)
