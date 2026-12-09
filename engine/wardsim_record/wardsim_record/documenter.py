# SPDX-License-Identifier: Apache-2.0
"""The documenter: from a change in the world to something written in the record.

It listens at the two places the world announces things — the truth store's door, and the
world's "this is to be written down" hook — and asks the **documentation plug-in** what is
written, when, and how accurately. The default writes everything at once and correctly. A
plug-in that answers "later", "not at all" or "wrongly" is where hidden truth lives.

What is written is held as it was when it happened, so a write that lands late describes the
world as it was — which is exactly what a stale record is.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from wardsim_plugins.interfaces import Reading, TruthChange

from wardsim_record import base
from wardsim_record.ids import fhir_id
from wardsim_record.templates import render
from wardsim_record.view import RecordView
from wardsim_world import World

E_WRITE = "record.write"
BASE = "base:"


class Documenter:
    def __init__(
        self,
        world: World,
        view: RecordView,
        to_datetime: Callable[[float], datetime],
    ) -> None:
        self.world = world
        self.view = view
        self._to_datetime = to_datetime
        self._plugin = world.plugins.documentation
        #: From a record id back to the world: (kind, record id) -> entity id.
        self.entities: dict[tuple[str, str], str] = {}
        self._shifts = {name: (s.start, s.end) for name, s in world.hospital.shifts.items()}
        world.truth.subscribe(self._on_truth)
        world.document_listeners.append(self._on_document)
        world.reply_listeners.append(self._on_reply)
        world.record = view
        world.clock.register_handler(E_WRITE, self._on_delayed_write)
        world.kernel.register_part("record", view.dump, view.load)

    # ------------------------------------------------------------- the building

    def write_static(self) -> None:
        """What is true of the hospital before anything happens: the site, its units, and the
        services it offers — including which are stand-ins."""
        hospital = self.world.hospital.hospital
        self.view.put(base.hospital_location(hospital), "world")
        for unit_id, definition in sorted(self.world.units.items()):
            self.view.put(base.unit_location(hospital, unit_id), "world")
            for code in definition.offers:
                self.view.put(base.service(unit_id, code), "world")
        for stand_in in self.world.hospital.stand_ins:
            self.view.put(base.service(None, stand_in.service, addressable=False), "world")

    # ----------------------------------------------------------------- listening

    def _on_truth(self, applied: Any) -> None:
        kind = applied.change.entity_kind
        if kind not in base.KINDS or applied.after is None:
            return
        self.entities[(kind, fhir_id(applied.change.entity_id))] = applied.change.entity_id
        change = TruthChange(
            entity_kind=kind,
            entity_id=applied.change.entity_id,
            change=applied.change.kind.value,
            before=applied.before.to_dict() if applied.before else None,
            after=applied.after.to_dict(),
            actor=applied.change.actor,
            template=f"{BASE}{kind}",
        )
        self._document(change, unit="")

    def _on_document(self, template: str, detail: dict[str, Any]) -> None:
        unit = str(detail.get("unit", ""))
        definition = self.world.units.get(unit)
        if definition is None or template not in definition.templates:
            return  # content names a template it does not define: nothing is written
        change = TruthChange(
            entity_kind="step",
            entity_id=str(detail.get("step") or detail.get("case") or ""),
            change="documents",
            before=None,
            after=self._context(detail),
            actor=str(detail.get("author") or ""),
            template=template,
        )
        self._document(change, unit=unit)

    def _on_reply(self, message_id: str) -> None:
        """A person has answered: their reply is a Communication linked to the question.

        A reply is something said, not something charted, so it does not pass through the
        documentation plug-in: it is in the record as soon as it is given.
        """
        from wardsim_world import Message

        message = self.world.truth.get(Message, message_id)
        if message is None or message.owner is None:
            return
        extensions: list[dict[str, Any]] = [
            {"url": base.SD_UNDERSTOOD, "valueBoolean": bool(message.understood)}
        ]
        for name, value in sorted(message.facts.items()):
            extensions.append(
                {
                    "url": base.SD_REPLY_FACT,
                    "extension": [
                        {"url": "name", "valueString": name},
                        {"url": "value", "valueString": value},
                    ],
                }
            )
        for can in message.can_answer:
            extensions.append({"url": base.SD_CAN_ANSWER, "valueString": can})
        resource: dict[str, Any] = {
            "resourceType": "Communication",
            "id": fhir_id(f"reply-{message.id.removeprefix('message/')}"),
            "status": "completed",
            "sender": {"reference": f"Practitioner/{fhir_id(message.owner)}"},
            "sent": self._to_datetime(self.world.clock.now).isoformat(),
            "payload": [{"contentString": message.reply}],
            "extension": extensions,
        }
        if message.purpose:
            resource["category"] = [
                {"coding": [{"system": base.CS_PURPOSE, "code": message.purpose}]}
            ]
        if message.origin:
            resource["inResponseTo"] = [{"reference": message.origin}]
            kind, _, question_id = message.origin.partition("/")
            question = self.view.get(kind, question_id)
            if question and question.get("sender"):
                resource["recipient"] = [question["sender"]]
        if "recipient" not in resource and message.sender:
            resource["recipient"] = [{"display": message.sender}]
        self.view.put(resource, message.owner)

    def _context(self, detail: dict[str, Any]) -> dict[str, Any]:
        """Everything a template may refer to, as it is now, as plain data."""
        from wardsim_world import Patient

        patient = self.world.truth.get(Patient, str(detail.get("subject", "")))
        context: dict[str, Any] = {
            "now": self._to_datetime(self.world.clock.now).isoformat(),
            "subject": fhir_id(str(detail.get("subject", ""))),
            "case": fhir_id(str(detail.get("case", ""))),
            "unit": fhir_id(str(detail.get("unit", ""))),
            "step": str(detail.get("step") or ""),
            "path": detail.get("path"),
            "place": fhir_id(str(detail["place"])) if detail.get("place") else None,
            "author": fhir_id(str(detail["author"])) if detail.get("author") else None,
            "acuity": patient.acuity if patient and patient.acuity else None,
            "needs": dict(patient.needs) if patient else {},
        }
        return context

    # ------------------------------------------------------------------- writing

    def _document(self, change: TruthChange, unit: str) -> None:
        for write in self._plugin.document(change, self.world.rng):
            payload = {
                "template": write.template,
                "unit": unit,
                "content": write.content,
                "author": write.author,
            }
            if write.delay <= 0:
                self._apply(payload)
            else:
                self.world.clock.schedule_event(write.delay, E_WRITE, payload)

    def _on_delayed_write(self, payload: dict[str, Any]) -> None:
        self._apply(payload)

    def _apply(self, payload: dict[str, Any]) -> None:
        template, content = str(payload["template"]), dict(payload["content"])
        author = str(payload.get("author") or "")
        if template.startswith(BASE):
            for resource in base.entity(template[len(BASE) :], content, self._shifts):
                self.view.put(resource, author)
            return
        definition = self.world.units.get(str(payload["unit"]))
        if definition is None or template not in definition.templates:
            return
        for resource, replace in render(definition.templates[template], content):
            if replace:
                self.view.put(resource, author)
            else:
                self.view.merge(resource, author)

    # ------------------------------------------------------------------ charting

    def chart(self, readings: list[Reading], unit: str, template: str) -> int:
        """Record readings of patients, as many as the charting plug-in says. Returns how many."""
        definition = self.world.units.get(unit)
        if definition is None or template not in definition.templates:
            return 0
        charted = self.world.plugins.charting.chart(readings)
        for reading in charted:
            context = {
                "now": self._to_datetime(reading.at).isoformat(),
                "subject": fhir_id(reading.subject),
                "code": reading.code,
                "value": reading.value,
                "reading": fhir_id(f"{reading.subject}-{reading.code}-{int(reading.at)}"),
            }
            for resource, replace in render(definition.templates[template], context):
                if replace:
                    self.view.put(resource, "device")
                else:
                    self.view.merge(resource, "device")
        return len(charted)
