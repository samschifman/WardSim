# SPDX-License-Identifier: Apache-2.0
"""The catalogue of what simulated people understand, generated from content.

Nobody writes this list by hand. The purposes are a fixed list; what each role in each unit can
be asked under them, and in which fixed phrasings, is read from the unit definitions of a
hospital package, with the phrasings understood from anyone added from the conversation plug-in.
"""

from __future__ import annotations

from typing import Any

from wardsim_plugins.defaults import BUILT_IN_PATTERNS, describe
from wardsim_plugins.interfaces import PURPOSES, Ask

from wardsim_content import Package


def conversation_catalogue(hospital: Package) -> dict[str, Any]:
    """What can be asked of whom in this hospital, as plain data."""
    units: list[dict[str, Any]] = []
    for name, definition in sorted(hospital.units.items()):
        entries = []
        for entry in definition.conversation:
            kind = next((k for k in ("place", "equipment") if k in entry.about), "")
            ask = Ask(
                purpose=f"ask_{entry.ask}",
                subject_kind=entry.about.get(kind, ""),
                fact=entry.about.get("field", ""),
                signs_for=entry.for_ or "",
                patterns=tuple(entry.patterns),
            )
            entries.append(
                {
                    "purpose": ask.purpose,
                    "of": list(entry.of) or list(definition.roles),
                    "about": describe(ask),
                    "patterns": list(ask.patterns),
                }
            )
        units.append({"unit": name, "entries": entries})
    return {
        "hospital": hospital.id,
        "purposes": list(PURPOSES),
        "anyone": [
            {"purpose": purpose, "patterns": list(patterns)}
            for purpose, patterns in sorted(BUILT_IN_PATTERNS.items())
        ],
        "units": units,
    }


def catalogue_markdown(catalogue: dict[str, Any]) -> str:
    """The catalogue as a page a person, or an agent's author, can read."""
    lines = [
        f"# What people in `{catalogue['hospital']}` understand",
        "",
        "Generated from the hospital package. Do not edit by hand.",
        "",
        "A message to a person is a FHIR `Communication` addressed to their `Practitioner`. It may",
        "declare a purpose from this list, as a `category` coding in the code system",
        "`http://wardsim.dev/fhir/CodeSystem/request-purpose`; or it may simply say one of the",
        "fixed phrasings below. Anything else gets a reply that says it was not understood and",
        "lists what that person can answer.",
        "",
        "Purposes: " + ", ".join(f"`{p}`" for p in catalogue["purposes"]) + ".",
        "",
        "## Anyone",
        "",
        "| Purpose | Phrasings |",
        "|---|---|",
    ]
    for row in catalogue["anyone"]:
        phrases = "; ".join(f"“{p}”" for p in row["patterns"])
        lines.append(f"| `{row['purpose']}` | {phrases} |")
    for unit in catalogue["units"]:
        lines += ["", f"## Unit definition `{unit['unit']}`", ""]
        if not unit["entries"]:
            lines.append("Nothing beyond what anyone understands.")
            continue
        lines += ["| Ask | Of | Phrasings |", "|---|---|---|"]
        for entry in unit["entries"]:
            phrases = "; ".join(f"“{p}”" for p in entry["patterns"]) or "—"
            lines.append(f"| `{entry['about']}` | {', '.join(entry['of'])} | {phrases} |")
    return "\n".join(lines) + "\n"
