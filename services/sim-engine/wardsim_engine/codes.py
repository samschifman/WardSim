# SPDX-License-Identifier: Apache-2.0
"""Checking the codes content uses against a terminology server.

The project's rule (``docs/fhir-ig/input/pagecontent/terminology.md``): no terminology code is
used until it has been verified.
Content names codes in its documentation templates; this finds every one and looks it up.
Codes in our own namespace (``http://wardsim.dev/fhir/``) are ours to define and are listed, not
looked up.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx

from wardsim_content import ContentLibrary, PackageKind

TX_SERVER = os.environ.get("WARDSIM_TX_URL", "https://tx.fhir.org/r4")
OURS = "http://wardsim.dev/fhir/"

Lookup = Callable[[str, str], str | None]


def codings_in(value: Any) -> set[tuple[str, str]]:
    """Every (system, code) pair in a template, wherever it sits."""
    found: set[tuple[str, str]] = set()
    if isinstance(value, dict):
        system, code = value.get("system"), value.get("code")
        if isinstance(system, str) and isinstance(code, str) and "{" not in code:
            found.add((system, code))
        for inner in value.values():
            found |= codings_in(inner)
    elif isinstance(value, list):
        for inner in value:
            found |= codings_in(inner)
    return found


def codes_of_content(content_dir: Path) -> dict[tuple[str, str], list[str]]:
    """Every code used by any hospital package's templates, or named as a value of a need of a
    standard system, with where it is used."""
    library = ContentLibrary(content_dir)
    used: dict[tuple[str, str], list[str]] = {}
    for package_id in library.package_ids(PackageKind.HOSPITAL):
        package = library.package(PackageKind.HOSPITAL, package_id)
        for unit in package.units.values():
            for name, template in unit.templates.items():
                for pair in codings_in(template):
                    used.setdefault(pair, []).append(f"{package_id}/{unit.unit_definition}/{name}")
        for entry in package.hospital.device_kinds if package.hospital else ():
            if entry.standard:
                pair = (entry.standard.system, entry.standard.code)
                used.setdefault(pair, []).append(f"{package_id}/device_kinds/{entry.code}")
    # A need whose values are codes of a standard system (H30): every value is a code in use.
    for kind, vocabulary in library.vocabularies().items():
        for entry in vocabulary.entries:
            if entry.system:
                for value in entry.values:
                    pair = (entry.system, value)
                    used.setdefault(pair, []).append(f"vocabulary {kind.value}/{entry.code}")
            if entry.standard:  # a device kind's standard code (Q5b)
                pair = (entry.standard.system, entry.standard.code)
                used.setdefault(pair, []).append(f"vocabulary {kind.value}/{entry.code}")
    return used


def lookup_on_server(system: str, code: str) -> str | None:
    """The display of a code on the terminology server, or ``None`` if it is not there."""
    response = httpx.get(
        f"{TX_SERVER}/CodeSystem/$lookup",
        params={"system": system, "code": code},
        headers={"Accept": "application/fhir+json"},
        timeout=30.0,
    )
    if response.status_code != 200:
        return None
    for parameter in response.json().get("parameter", []):
        if parameter.get("name") == "display":
            return str(parameter.get("valueString", ""))
    return ""


def verify(content_dir: Path, lookup: Lookup = lookup_on_server) -> tuple[list[str], list[str]]:
    """Check every code. Returns (lines to print, codes that did not resolve)."""
    lines, missing = [], []
    for (system, code), where in sorted(codes_of_content(content_dir).items()):
        if system.startswith(OURS):
            lines.append(f"ours      {system} | {code}")
            continue
        display = lookup(system, code)
        if display is None:
            missing.append(f"{system}|{code}")
            lines.append(f"NOT FOUND {system} | {code}   used in {', '.join(sorted(set(where)))}")
        else:
            lines.append(f"ok        {system} | {code}   {display}")
    return lines, missing
