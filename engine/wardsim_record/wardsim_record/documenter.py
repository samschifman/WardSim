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

from wardsim_plugins.interfaces import IdentityRequest, NameLists, Reading, TruthChange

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
        #: Told, when a set of resources written because something in the record asked for it
        #: (``origin``, such as ``Task/abc``) is in the record: the origin, and the resources of
        #: the set that no other of them references — a panel and its score, not the readings
        #: the panel holds (0.10.1, decision 454).
        self.produced_listeners: list[Callable[[str, list[str]], None]] = []
        #: From a record id back to the world: (kind, record id) -> entity id.
        self.entities: dict[tuple[str, str], str] = {}
        self._shifts = {name: (s.start, s.end) for name, s in world.hospital.shifts.items()}
        self._getting_ready = tuple(world.hospital.getting_ready_states)
        #: Descriptive data content supplies and only the record holds (H29).
        staff = world.hospital.staff_names
        self._staff_names = (
            NameLists(given=dict(staff.given), family=tuple(staff.family)) if staff else None
        )
        identity = world.population.identity
        self._patient_names = (
            NameLists(given=dict(identity.names.given), family=tuple(identity.names.family))
            if identity
            else None
        )
        self._unit_names = {u.id: u.name for u in world.hospital.units if u.name}
        self._place_names = {
            (unit_id, place.kind): place.name
            for unit_id, definition in world.units.items()
            for place in definition.places
            if place.name
        }
        world.truth.subscribe(self._on_truth)
        world.document_listeners.append(self._on_document)
        world.reply_listeners.append(self._on_reply)
        world.check_listeners.append(self._on_check)
        world.record = view
        world.record_says = self.says
        world.clock.register_handler(E_WRITE, self._on_delayed_write)
        world.kernel.register_part("record", view.dump, view.load)
        #: For each thing written about, when the last write still to come will land. A later
        #: write about the same thing never lands before it: the record may be late, never out
        #: of order.
        self._lands: dict[str, float] = {}
        world.kernel.register_part("record_writes", self._dump_lands, self._load_lands)
        #: For each thing the record is not faithful about, why (H38): ``late``, ``wrong``,
        #: ``gap`` or ``local-practice``. Cleared when a faithful write about it lands.
        self.why: dict[str, str] = {}
        #: When each thing was last checked by someone looking at it (H39).
        self._checked: dict[str, float] = {}
        world.kernel.register_part(
            "record_why", lambda: dict(sorted(self.why.items())), self._load_why
        )
        # Kept in a snapshot too, so a resumed run does not forget what was checked (A11).
        world.kernel.register_part(
            "record_checked", lambda: dict(sorted(self._checked.items())), self._load_checked
        )

    def _load_checked(self, data: dict[str, float]) -> None:
        self._checked = {str(k): float(v) for k, v in data.items()}

    def rebuild_entities(self) -> None:
        """Which thing in the truth each record id stands for, from the truth as it is: after a
        snapshot is loaded, which tells no one (CR5, A11). Without it an agent's message to
        someone listed in the record reaches nobody."""
        from wardsim_world.entities import ALL

        for entity_type in ALL:
            if entity_type.kind not in base.KINDS:
                continue
            for thing in self.world.truth.all(entity_type):
                self.entities[(entity_type.kind, fhir_id(thing.id))] = thing.id

    def _dump_lands(self) -> dict[str, float]:
        return dict(sorted(self._lands.items()))

    def _load_lands(self, data: dict[str, float]) -> None:
        self._lands = {str(k): float(v) for k, v in data.items()}

    def _load_why(self, data: dict[str, str]) -> None:
        self.why = {str(k): str(v) for k, v in data.items()}

    @property
    def pending(self) -> int:
        """How many things have a write still to land."""
        now = self.world.clock.now
        return sum(1 for at in self._lands.values() if at > now)

    # ------------------------------------------------------------- the building

    def write_static(self) -> None:
        """What is true of the hospital before anything happens: the site, its units, and the
        services it offers — including which are stand-ins."""
        hospital = self.world.hospital.hospital
        site = base.hospital_location(hospital)
        if self.world.hospital.name:
            site["name"] = self.world.hospital.name
        self.view.put(site, "world")
        for unit_id, definition in sorted(self.world.units.items()):
            unit = base.unit_location(hospital, unit_id)
            if unit_id in self._unit_names:
                unit["name"] = self._unit_names[unit_id]
            self.view.put(unit, "world")
            for code in definition.offers:
                offered = base.service(unit_id, code)
                # Which patients it is for, where the unit takes only some (0.13.1).
                offered |= base.only_for(
                    [d.only_if for d in definition.demand if d.service == code],
                    self.world.hospital.services_say_who_they_are_for,
                )
                self.view.put(offered, "world")
        for stand_in in self.world.hospital.stand_ins:
            self.view.put(base.service(None, stand_in.service, addressable=False), "world")
        # One DeviceDefinition for each kind of device the hospital has (R1, Q5b): what it is,
        # in a standard code where the device library or the hospital gives one.
        from wardsim_content.schema import VocabularyKind

        library = self.world.vocabularies.get(VocabularyKind.DEVICES)
        own = {k.code: k for k in self.world.hospital.device_kinds}
        for kind in sorted({k for (_, k) in self.world.kits}):
            entry = own.get(kind) or (library.entry(kind) if library else None)
            self.view.put(base.device_definition(kind, entry), "world")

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
            at=self.world.clock.now,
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
            at=self.world.clock.now,
        )
        self._document(change, unit=unit)

    def _on_check(self, entity_id: str) -> None:
        """Someone has looked at a thing and writes down what they see (H39): its record is put
        right now, whatever was late, wrong or missing about it."""
        record_id = fhir_id(entity_id)
        kind = next((k for (k, rid), eid in self.entities.items() if eid == entity_id), None)
        if kind is None:
            return
        from wardsim_world.entities import ALL

        entity_type = next((t for t in ALL if t.kind == kind), None)
        thing = self.world.truth.get(entity_type, entity_id) if entity_type else None
        if thing is None:
            return
        data = thing.to_dict()
        for resource in base.entity(kind, data, self._shifts, self._getting_ready):
            self._describe(resource, data)
            if resource["resourceType"] == "Patient":
                self.view.merge(resource, "checked")
            else:
                self.view.put(resource, "checked")
        self.why.pop(f"{BASE}{record_id}", None)
        self._lands.pop(record_id, None)
        # Anything about it still on its way describes it as it was: it no longer lands.
        self._checked[f"{BASE}{record_id}"] = self.world.clock.now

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
        subject = patient.id if patient else None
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
        # Who the patient is beyond why they came (part 5, H91): ``{background:<code>}`` is
        # ``"yes"`` for each condition and detail they have, for a template's ``when``.
        if patient is not None and patient.clinical.get("background"):
            for code in patient.clinical["background"]:
                context[f"background:{code}"] = "yes"
        # Anything else the world wrote the template with (part 2.5: an intention, a level, a team,
        # a fact, a document): given to the template too, an engine id made a FHIR id.
        for key, value in detail.items():
            if key in context or key in ("identity", "needs"):
                continue
            if key == "origin":
                # Already a reference in the record, as written (``Task/abc``; 0.10.1).
                context[key] = value
                continue
            if key == "kept_until" and value is not None:
                context[key] = self._to_datetime(float(value)).isoformat()
            elif key == "expected_on":
                context["expected_date"] = self._to_datetime(float(value)).date().isoformat()
            else:
                context[key] = fhir_id(value) if isinstance(value, str) and "/" in value else value
        if subject is not None and self._patient_names is not None:
            # Drawn now, only if a template asks: the truth holds none of it (H29).
            identity = self.identity_of(subject)
            context["identity"] = identity
        return context

    # ------------------------------------------------------------ who things are (H29)

    def identity_of(self, subject: str) -> dict[str, str] | None:
        """Who a patient is, as the record says it: drawn by the identity plug-in from what the
        population package offers, the same in every run of a seed. ``None`` if the population
        names nobody or the patient is not in the building."""
        from wardsim_world import Patient

        spec, names = self.world.population.identity, self._patient_names
        patient = self.world.truth.get(Patient, subject)
        if spec is None or names is None or patient is None:
            return None
        sources = [s.source for s in self.world.population.sources]
        request = IdentityRequest(
            # Someone who came back is who they were (part 6).
            subject=str(patient.returned.get("root", subject)),
            source_index=sources.index(patient.source) + 1 if patient.source in sources else 0,
            ordinal=patient.ordinal,
            arrived_on=self._to_datetime(
                float(patient.returned.get("first_arrived", patient.arrived))
            )
            .date()
            .isoformat(),
            names=names,
            # A patient whose background was drawn (part 5, H91) is of the age band it gave.
            age_shares=(
                {str(patient.clinical["age_band"]): 1.0}
                if patient.clinical.get("age_band")
                else self.world.params.table(spec.age[6:])
            ),
            sex_shares=self.world.params.table(spec.sex[6:]),
            record_number=spec.record_number,
            open_band_years=(
                self.world.params.fixed(spec.open_band_years[6:]) if spec.open_band_years else None
            ),
        )
        found = self.world.plugins.identity.patient(request, self.world.rng)
        return {
            "family": found.family,
            "given": " ".join(found.given),
            "birth-date": found.birth_date,
            "sex": found.sex,
            "record-number": found.record_number,
        }

    def _specialities(self) -> set[str]:
        from wardsim_content.schema import VocabularyKind

        vocabulary = self.world.vocabularies.get(VocabularyKind.QUALIFICATIONS)
        if vocabulary is None:
            return set()
        return {e.code for e in vocabulary.entries if e.kind == "speciality"}

    def _describe(self, resource: dict[str, Any], content: dict[str, Any]) -> None:
        """Add to a resource written from the truth what content says the thing is called."""
        kind = resource["resourceType"]
        if kind == "Appointment":
            for key in ("start", "end"):
                resource[key] = self._to_datetime(float(resource[key])).isoformat()
        if kind == "PractitionerRole" and resource.get("notAvailable"):
            reason = content.get("absence")
            said = (
                self.world.hospital.absence_reasons.get(str(reason), "Absent")
                if reason
                else "Absent"
            )
            entry: dict[str, Any] = {"description": said}
            if content.get("absent_since") is not None:
                start = self._to_datetime(float(content["absent_since"])).isoformat()
                entry["during"] = {"start": start}
            resource["notAvailable"] = [entry]
        if kind == "PractitionerRole" and content.get("qualifications"):
            # A qualification that is a speciality is the role's specialty too (H31).
            specialities = self._specialities()
            held = [q for q in content["qualifications"] if q in specialities]
            if held:
                resource["specialty"] = [
                    {"coding": [{"system": base.CS_QUALIFICATION, "code": q}]} for q in held
                ]
        if kind == "Practitioner" and self._staff_names is not None:
            name = self.world.plugins.identity.person(
                str(content["id"]), self._staff_names, self.world.rng
            )
            resource["name"] = [{"family": name.family, "given": list(name.given)}]
        elif kind == "Device" and content.get("equipment_kind"):
            spec = self.world.kits.get((str(content["unit"]), str(content["equipment_kind"])))
            if spec is not None and spec.name:
                number = str(content["id"]).rpartition("-")[2]
                resource["deviceName"] = [
                    {"name": spec.name.replace("{n}", number), "type": "user-friendly-name"}
                ]
        elif kind == "Location" and content.get("place_kind"):
            pattern = self._place_names.get((str(content["unit"]), str(content["place_kind"])))
            if pattern:
                number = str(content["id"]).rpartition("-")[2]
                # {n} is the number; any other brace is the content's own (A12).
                resource["name"] = pattern.replace("{n}", number)

    # ------------------------------------------------------------------- writing

    def _document(self, change: TruthChange, unit: str) -> None:
        now = self.world.clock.now
        for write in self._plugin.document(change, self.world.rng):
            # What the write is about: the patient a step concerned, or the thing that changed.
            about = str(write.content.get("subject") or "") or fhir_id(change.entity_id)
            payload = {
                "template": write.template,
                "unit": unit,
                "content": write.content,
                "author": write.author,
                "about": about,
                "kind": write.kind,
                "made": now,
            }
            # Why the record is not faithful about a thing is kept against the simulator's own
            # write of it — the thing the observer can check — not the patient a template is
            # about (H38).
            faith = (
                f"{BASE}{fhir_id(change.entity_id)}" if write.template.startswith(BASE) else None
            )
            if faith is not None:
                payload["faith"] = faith
            if write.kind == "gap":
                if faith is not None:
                    self.why[faith] = "gap"  # never written: the record keeps what it had
                continue
            lands = max(now + max(0.0, write.delay), self._lands.get(about, 0.0))
            if lands <= now:
                self._lands.pop(about, None)
                self._apply(payload)
                if faith is not None:
                    if write.kind == "wrong":
                        self.why[faith] = "wrong"
                    else:
                        self.why.pop(faith, None)
            else:
                self._lands[about] = lands
                if faith is not None:
                    self.why[faith] = write.kind if write.kind != "faithful" else "late"
                self.world.clock.schedule_event(lands - now, E_WRITE, payload)

    def _on_delayed_write(self, payload: dict[str, Any]) -> None:
        faith = payload.get("faith")
        if faith and float(payload.get("made", 0.0)) < self._checked.get(str(faith), -1.0):
            return  # someone has looked since this was written down: it is out of date
        about = str(payload.get("about") or "")
        if self._lands.get(about, 0.0) <= self.world.clock.now:
            self._lands.pop(about, None)
            if payload.get("faith") and payload.get("kind") != "wrong":
                self.why.pop(str(payload["faith"]), None)  # caught up: faithful again
        self._apply(payload)
        # Whoever goes by the record may now act on what it has just learned.
        unit = str(payload.get("unit") or payload["content"].get("unit") or "")
        self.world.record_changed(unit)

    # ------------------------------------------------------- the record against the truth

    def says(self, entity_id: str) -> dict[str, str] | None:
        """What the record says of a place or a piece of equipment: its state, and for a place
        whether it is in use. ``None`` if the record does not have it."""
        record_id = fhir_id(entity_id)
        resource = self.view.get("Location", record_id) or self.view.get("Device", record_id)
        if resource is None:
            return None
        said = {}
        for extension in resource.get("extension", []):
            if extension.get("url") == base.EXT_STATE:
                said["state"] = str(extension.get("valueString", ""))
        code = (resource.get("operationalStatus") or {}).get("code")
        if code is not None:
            said["status"] = "held" if code == "O" else "free"
        return said

    def divergence(self) -> list[dict[str, Any]]:
        """Where the record says something other than what is true, now.

        For every place, piece of equipment, person and patient: the record as it would be if
        everything true had been written, against the record as it is. For the observer face
        only: an agent has no way to see this.
        """
        from wardsim_world.entities import Equipment, Patient, Person, Place

        found = []
        for entity_type in (Place, Equipment, Person, Patient):
            for thing in self.world.truth.all(entity_type):
                for expected in base.entity(
                    entity_type.kind, thing.to_dict(), self._shifts, self._getting_ready
                ):
                    self._describe(expected, thing.to_dict())
                    kind, record_id = expected["resourceType"], expected["id"]
                    held = self.view.get(kind, record_id)
                    differs = {
                        field: {"truth": value, "record": (held or {}).get(field)}
                        for field, value in expected.items()
                        if (held or {}).get(field) != value
                    }
                    if differs:
                        found.append(
                            {
                                "entity": thing.id,
                                "entityKind": entity_type.kind,
                                "resource": f"{kind}/{record_id}",
                                "inRecord": held is not None,
                                "differs": differs,
                                # Which way the record went wrong (H38).
                                "kind": self.why.get(f"{BASE}{fhir_id(thing.id)}", "late"),
                            }
                        )
        return found

    def _apply(self, payload: dict[str, Any]) -> None:
        template, content = str(payload["template"]), dict(payload["content"])
        author = str(payload.get("author") or "")
        if template.startswith(BASE):
            for resource in base.entity(
                template[len(BASE) :], content, self._shifts, self._getting_ready
            ):
                self._describe(resource, content)
                if resource["resourceType"] == "Patient":
                    # Merged, not replaced: who the patient is was written at registration
                    # and is not the truth's to overwrite (H29).
                    self.view.merge(resource, author)
                else:
                    self.view.put(resource, author)
            return
        definition = self.world.units.get(str(payload["unit"]))
        if definition is None or template not in definition.templates:
            return
        written = render(definition.templates[template], content)
        for resource, replace in written:
            if replace:
                self.view.put(resource, author)
            else:
                self.view.merge(resource, author)
        origin = content.get("origin")
        if isinstance(origin, str) and origin and self.produced_listeners:
            referenced = {ref for resource, _ in written for ref in _references_in(resource)}
            made = [
                f"{r['resourceType']}/{r['id']}"
                for r, _ in written
                if f"{r['resourceType']}/{r['id']}" not in referenced
            ]
            for listener in self.produced_listeners:
                listener(origin, made)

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


def _references_in(value: Any) -> list[str]:
    """Every ``reference`` string anywhere in a resource."""
    if isinstance(value, dict):
        found = [value["reference"]] if isinstance(value.get("reference"), str) else []
        for item in value.values():
            found.extend(_references_in(item))
        return found
    if isinstance(value, list):
        return [ref for item in value for ref in _references_in(item)]
    return []
