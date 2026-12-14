# SPDX-License-Identifier: Apache-2.0
"""Documentation templates: what content says a step writes to the record.

A template is one FHIR resource, or a list of them, with placeholders::

    templates:
      seen:
        resource: Encounter
        id: "enc-{case}"
        body:
          status: in-progress
          subject: {reference: "Patient/{subject}"}
          period: {start: "{now}"}

``body`` is laid over whatever the record already holds for that id, so a later template can
change one field of a resource an earlier one wrote. Add ``replace: true`` to write the body as
the whole resource instead. Add ``when: "{need:<code>}"`` (any placeholder) to write a part only
for a subject the placeholder has a value for — a Condition only for a patient who has one (H30).

Placeholders: ``{now}`` (the simulated date-time), ``{subject}``, ``{case}``, ``{unit}``,
``{place}``, ``{step}``, ``{author}``, ``{acuity}``, ``{need:<code>}`` for a patient need, and
``{identity:family}``, ``{identity:given}``, ``{identity:birth-date}``, ``{identity:sex}`` and
``{identity:record-number}`` for who the patient is (H29: drawn when written, held nowhere
else). Ids
are already FHIR-legal. A field whose whole value is a placeholder with nothing to put in it is
left out.

The engine has no per-unit FHIR mapping: this is all there is, and it is general.
"""

from __future__ import annotations

import re
from typing import Any

from wardsim_record.ids import fhir_id

_PLACEHOLDER = re.compile(r"\{([\w:.\-]+)\}")
_MISSING = object()


class TemplateError(Exception):
    """A template that is malformed, or names something that does not exist."""


def render(
    template: dict[str, Any] | list[dict[str, Any]], context: dict[str, Any]
) -> list[tuple[dict[str, Any], bool]]:
    """Turn a template into resources. Each is returned with whether it replaces or merges."""
    parts = template if isinstance(template, list) else [template]
    out = []
    for part in parts:
        if not part:
            continue
        kind = part.get("resource")
        if not kind or "id" not in part:
            raise TemplateError("a template needs a 'resource' and an 'id'")
        if "when" in part and _fill(part["when"], context) in (_MISSING, ""):
            continue
        resource_id = _fill(part["id"], context)
        if resource_id is _MISSING or not resource_id:
            raise TemplateError(f"the id of a {kind} template could not be filled in")
        body = _fill(part.get("body", {}), context)
        # FHIR allows 64 characters: a longer filled-in id is shortened, with a digest so two
        # long ids never collide (the same rule as an engine id's, ids.fhir_id).
        body = _short_references(body or {})
        resource = {"resourceType": kind, "id": fhir_id(str(resource_id)), **body}
        out.append((resource, bool(part.get("replace", False))))
    return out


_REFERENCE = re.compile(r"^([A-Z][A-Za-z]+)/([^/]+)$")


def _short_references(value: Any) -> Any:
    """A reference to a resource whose id was too long, shortened by the same rule as that id, so
    the reference still finds it (the second review of part 2.5)."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if key == "reference" and isinstance(item, str):
                found = _REFERENCE.match(item)
                if found is not None and len(found.group(2)) > 64:
                    item = f"{found.group(1)}/{fhir_id(found.group(2))}"
            out[key] = _short_references(item)
        return out
    if isinstance(value, list):
        return [_short_references(item) for item in value]
    return value


def _fill(value: Any, context: dict[str, Any]) -> Any:
    if isinstance(value, str):
        whole = _PLACEHOLDER.fullmatch(value)
        if whole:
            found = _lookup(whole.group(1), context)
            return _MISSING if found is None else found

        def substitute(match: re.Match[str]) -> str:
            found = _lookup(match.group(1), context)
            return "" if found is None else str(found)

        return _PLACEHOLDER.sub(substitute, value)
    if isinstance(value, dict):
        filled = {k: _fill(v, context) for k, v in value.items()}
        return {k: v for k, v in filled.items() if v is not _MISSING}
    if isinstance(value, list):
        return [v for v in (_fill(item, context) for item in value) if v is not _MISSING]
    return value


def _lookup(name: str, context: dict[str, Any]) -> Any:
    if name.startswith("need:"):
        return (context.get("needs") or {}).get(name[5:])
    if name.startswith("identity:"):
        identity = context.get("identity")
        found = identity() if callable(identity) else identity
        return (found or {}).get(name[9:])
    return context.get(name)
