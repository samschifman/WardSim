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
left out. So is a reference with nothing to point to (``Location/{place}`` for a patient with no
place): the field that holds it, or, inside a list, the whole entry (an Encounter's location
entry), and a list left with no entries.

``{origin}`` is what in the record asked for the work a step does, when something did: a
reference such as ``Task/abc``, for a step that measures a patient (0.10.1). No shipped template
writes it: the record says what a Task produced in ``Task.output`` (decision 454).

The engine has no per-unit FHIR mapping: this is all there is, and it is general.
"""

from __future__ import annotations

import base64
import re
from typing import Any

from wardsim_record.ids import fhir_id

_PLACEHOLDER = re.compile(r"\{([\w:.\-]+)\}")
_MISSING = object()
#: A reference whose id came out empty: it and what holds it are left out.
_DANGLING = object()
_NO_ID = re.compile(r"^[A-Z][A-Za-z]+/$")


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


def _fill(value: Any, context: dict[str, Any], in_list: bool = False) -> Any:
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
        reference = filled.get("reference")
        if isinstance(reference, str) and _NO_ID.match(reference):
            return _DANGLING
        if any(v is _DANGLING for v in filled.values()) and in_list:
            return _DANGLING
        return {k: v for k, v in filled.items() if v is not _MISSING and v is not _DANGLING}
    if isinstance(value, list):
        items = [_fill(item, context, in_list=True) for item in value]
        kept = [v for v in items if v is not _MISSING and v is not _DANGLING]
        if value and not kept and any(v is _DANGLING for v in items):
            return _MISSING
        return kept
    return value


def _lookup(name: str, context: dict[str, Any]) -> Any:
    if name.startswith("base64:"):
        # Words as an attachment holds them (part 6).
        words = _lookup(name[7:], context)
        return None if words is None else base64.b64encode(str(words).encode()).decode()
    if name == "today":
        # The day alone, for a field that holds a date (part 6).
        return str(context["now"])[:10] if context.get("now") else None
    if name.startswith("need:"):
        return (context.get("needs") or {}).get(name[5:])
    if name.startswith("identity:"):
        identity = context.get("identity")
        found = identity() if callable(identity) else identity
        return (found or {}).get(name[9:])
    return context.get(name)
