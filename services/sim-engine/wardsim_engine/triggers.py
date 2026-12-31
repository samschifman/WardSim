# SPDX-License-Identifier: Apache-2.0
"""Triggers: when a write to the record has an effect in the world (ARCHITECTURE §10.1).

A write has an effect only if it matches a trigger. Anything else is stored and does nothing, as
in a real record system. Triggers are general, not per unit. Three, to begin with:

* a new **Communication** addressed to a person is delivered to their inbox;
* a new **Task** asking for a service starts that service's work;
* a planned or reserved **location on an Encounter** answers a placement.

Nothing here validates what an agent wrote. A write that is valid FHIR and makes no sense is
simply stored (decision 2): the world's consequences are the agent's only feedback.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from wardsim_plugins.interfaces import PURPOSES
from wardsim_record.ids import fhir_id

from wardsim_record import Documenter, RecordView, base
from wardsim_world import Request, World


def _id(reference: Any, kind: str) -> str | None:
    """The id in a FHIR reference of the given resource type, or ``None``."""
    ref = reference.get("reference") if isinstance(reference, dict) else None
    if isinstance(ref, str) and ref.startswith(f"{kind}/"):
        return ref.split("/", 1)[1]
    return None


class Triggers:
    def __init__(
        self,
        world: World,
        documenter: Documenter,
        record: RecordView,
        seconds: Callable[[datetime], float] | None = None,
    ) -> None:
        #: The simulated second a calendar moment is: for what a request says is wanted by when.
        self._seconds = seconds
        self.world = world
        self.documenter = documenter
        self.record = record
        world.request_listeners.append(self._on_request_done)
        world.results.told_listeners.append(self._on_told)
        documenter.produced_listeners.append(self._on_produced)

    def apply(self, before: dict[str, Any] | None, after: dict[str, Any], caller: str) -> list[str]:
        """Apply whatever effect a stored write has. Returns a description of each effect."""
        kind = after.get("resourceType")
        if kind == "Communication" and before is None:
            return self._communication(after, caller)
        if kind == "Task" and before is None:
            return self._task(after, caller)
        if kind == "Task" and before is not None and after.get("status") == "cancelled":
            return self._withdrawn(before, after, caller)
        if kind == "Encounter":
            return self._encounter(before, after, caller)
        return []

    # ------------------------------------------------------------ Communication

    def _communication(self, resource: dict[str, Any], caller: str) -> list[str]:
        effects = []
        payload = resource.get("payload") or [{}]
        text = str(payload[0].get("contentString", "")) if isinstance(payload[0], dict) else ""
        purpose = ""
        for category in resource.get("category", []):
            for coding in category.get("coding", []):
                # Only our own code system declares a purpose; any other category is ignored
                # and the text is matched against fixed phrasings instead.
                if coding.get("system") == base.CS_PURPOSE and coding.get("code") in PURPOSES:
                    purpose = purpose or str(coding["code"])
        about: dict[str, str] = {}
        for item in resource.get("about", []):
            ref = item.get("reference") if isinstance(item, dict) else None
            if isinstance(ref, str) and "/" in ref:
                kind, _, fhir = ref.partition("/")
                known = self._entity("place", fhir) if kind == "Location" else None
                known = known or (self._entity("patient", fhir) if kind == "Patient" else None)
                known = known or (self._entity("equipment", fhir) if kind == "Device" else None)
                about["subject"] = known or ref
        for extension in resource.get("extension", []):
            if extension.get("url") == base.SD_ABOUT_FACT:
                about["fact"] = str(extension.get("valueString", ""))
            if extension.get("url") == base.SD_SIGN_OFF_FOR:
                about["for"] = str(extension.get("valueString", ""))
        for recipient in resource.get("recipient", []):
            person = self._entity("person", _id(recipient, "Practitioner"))
            if person is None:
                continue
            delivered = self.world.deliver_message(
                person,
                f"message/{resource['id']}/{person}",
                sender=caller,
                purpose=purpose,
                text=text,
                about=about,
                origin=f"Communication/{resource['id']}",
            )
            if delivered:
                effects.append(f"delivered to {person}")
        return effects

    # --------------------------------------------------------------------- Task

    def _task(self, resource: dict[str, Any], caller: str) -> list[str]:
        service = None
        for coding in (resource.get("code") or {}).get("coding", []):
            if coding.get("system") == base.CS_SERVICE:
                service = str(coding.get("code"))
        if service is None:
            return []
        subject_kind, subject = (
            "patient",
            self._entity("patient", _id(resource.get("for"), "Patient")),
        )
        if subject is None and _id(resource.get("for"), "Practitioner"):
            # Work about a member of staff — moving them, say (H32).
            subject_kind = "person"
            subject = self._entity("person", _id(resource.get("for"), "Practitioner"))
        place = self._entity("place", _id(resource.get("focus"), "Location"))
        if subject is None and place is not None:
            subject_kind, subject = "place", place
        if subject is None:
            return []
        # Where the work is to happen, if the Task says: a unit, or a place (H32).
        where = _id(resource.get("location"), "Location")
        location = self._unit(where) or self._entity("place", where)
        if subject_kind == "patient" and self.world.results.tells(service):
            # A named person told of a patient (part 6, stage D).
            told = self._entity("person", _id(resource.get("owner"), "Practitioner"))
            why = self.world.results.tell(told, subject, f"Task/{resource['id']}")
            if why is not None:
                return self._reject(resource, why)
            self._merge(resource, "in-progress")
            return [f"{told} is being told of {subject}"]
        # For this subject: a look at a patient is answered only by the unit they lie in (part 5).
        who = subject if subject_kind == "patient" else None
        answers = self.world._units_offering(service, who) or service in self.world._stand_ins
        if not answers:
            # Nothing in this hospital answers it, for this subject where they are: said on the
            # Task, so nobody waits on it (WardLab request 3, 0.10.1). Before, it was stored and
            # left as written.
            where = " for a patient where this one lies" if subject_kind == "patient" else ""
            self.record.merge(
                {
                    "resourceType": "Task",
                    "id": resource["id"],
                    "status": "rejected",
                    "statusReason": {"text": f"No unit answers '{service}'{where}."},
                },
                "world",
            )
            return [f"rejected: nothing answers {service}"]
        if subject_kind == "patient" and self.world.already_asked(service, subject):
            # Content says it is asked once at a time (part 6): the asker is told so.
            self.record.merge(
                {
                    "resourceType": "Task",
                    "id": resource["id"],
                    "status": "rejected",
                    "statusReason": {"text": f"'{service}' is already open for this patient."},
                },
                "world",
            )
            return [f"rejected: {service} already open"]
        no = (
            self.world.placing.refuses(service, subject, location)
            if subject_kind == "patient"
            else None
        )
        if no is not None:
            # Content gives a patient one place, and one search for it, at a time (part 6).
            self.record.merge(
                {
                    "resourceType": "Task",
                    "id": resource["id"],
                    "status": "rejected",
                    "statusReason": {"text": no},
                },
                "world",
            )
            return [f"rejected: {no}"]
        instead = (
            self.world.results.answers_instead(service, subject)
            if subject_kind == "patient"
            else None
        )
        if instead is not None:
            return self._reject(resource, instead)
        asked_from = (
            self.world.placing.asked_from(service, subject) if subject_kind == "patient" else None
        )
        request = self.world.request_service(
            service,
            subject_kind,
            subject,
            place=place,
            origin=f"Task/{resource['id']}",
            location=location,
            from_unit=asked_from,
            until=self._until(resource),
        )
        terms = {"asker": caller} if self.world.may_withdraw(request) else {}
        if resource.get("priority") in ("urgent", "asap", "stat"):
            # How pressing the asker says it is: a behaviour may order work by it (stage D).
            terms["pressing"] = str(resource["priority"])
        self.world.set_terms(request, terms)
        if subject_kind == "patient":
            self.world.results.asked_outside(service, subject)
        self.record.merge(
            {"resourceType": "Task", "id": resource["id"], "status": "in-progress"}, "world"
        )
        return [f"asked for {service} ({request})"]

    def _merge(self, resource: dict[str, Any], status: str, why: str | None = None) -> None:
        said: dict[str, Any] = {"resourceType": "Task", "id": resource["id"], "status": status}
        if why:
            said["statusReason"] = {"text": why}
        self.record.merge(said, "world")

    def _reject(self, resource: dict[str, Any], why: str) -> list[str]:
        self._merge(resource, "rejected", why)
        return [f"rejected: {why}"]

    def _withdrawn(self, before: dict[str, Any], after: dict[str, Any], caller: str) -> list[str]:
        """Whoever asked for something no longer wants it (part 6, stage D): ended, if content
        lets it be and nobody has begun; otherwise the Task says where it stands."""
        if before.get("status") != "in-progress":
            return []
        request = self.world.asked_by(f"Task/{after['id']}")
        if request is None or request.terms.get("asker") is None:
            return []
        if request.terms["asker"] != caller:
            self._merge(after, "in-progress", "Only whoever asked for it may withdraw it.")
            return ["not withdrawn: asked for by someone else"]
        if not self.world.end_unstarted(request.id, "cancelled:Withdrawn by whoever asked."):
            self._merge(after, "in-progress", "It has begun, and goes on.")
            return ["not withdrawn: it has begun"]
        return [f"withdrawn ({request.id})"]

    def _on_told(self, origin: str, status: str, why: str | None) -> None:
        """Someone named has read what a Task had them told, or could not."""
        task_id = origin.split("/", 1)[1]
        if self.record.get("Task", task_id) is not None:
            self._merge({"id": task_id}, status, why)

    def _until(self, resource: dict[str, Any]) -> float | None:
        """When a Task says it is no longer wanted: the end of its restriction (part 6)."""
        end = ((resource.get("restriction") or {}).get("period") or {}).get("end")
        if self._seconds is None or not isinstance(end, str):
            return None
        try:
            return self._seconds(datetime.fromisoformat(end))
        except ValueError:
            return None  # a year or a month alone: no moment

    def _on_request_done(self, request: Request) -> None:
        """The work an agent's Task asked for is done: say so on the Task."""
        if request.origin and request.origin.startswith("Task/"):
            task_id = request.origin.split("/", 1)[1]
            if self.record.get("Task", task_id) is not None:
                outcome = request.outcome or ""
                refused = outcome.startswith("refused")
                # Ended undone because the patient left first (0.10.1): cancelled, with why.
                cancelled = outcome.startswith("cancelled")
                task: dict[str, Any] = {
                    "resourceType": "Task",
                    "id": task_id,
                    "status": "rejected" if refused else "cancelled" if cancelled else "completed",
                }
                if refused or cancelled:
                    task["statusReason"] = {"text": outcome.partition(":")[2]}
                self.record.merge(task, "world")

    def _on_produced(self, origin: str, made: list[str]) -> None:
        """What an agent's Task asked for has been written: the Task names it, in ``output``
        (0.10.1, decision 454). FHIR R4 lets an Observation's ``basedOn`` name no Task, so the
        link is the Task's to hold. Written once the resources are in the record, so a Task
        never points at what is not there yet."""
        if not origin.startswith("Task/") or not made:
            return
        task_id = origin.split("/", 1)[1]
        task = self.record.get("Task", task_id)
        if task is None:
            return
        output = list(task.get("output") or [])
        held = {(o.get("valueReference") or {}).get("reference") for o in output}
        output += [
            {"type": {"text": "Produced"}, "valueReference": {"reference": ref}}
            for ref in made
            if ref not in held
        ]
        self.record.merge({"resourceType": "Task", "id": task_id, "output": output}, "world")

    # ---------------------------------------------------------------- Encounter

    def _encounter(
        self, before: dict[str, Any] | None, after: dict[str, Any], caller: str
    ) -> list[str]:
        subject = self._entity("patient", _id(after.get("subject"), "Patient"))
        if subject is None:
            return []
        already = {
            (_id(entry.get("location"), "Location"), entry.get("status"))
            for entry in (before or {}).get("location", [])
        }
        effects = []
        for entry in after.get("location", []):
            place_ref = _id(entry.get("location"), "Location")
            status = entry.get("status")
            if status not in ("planned", "reserved") or (place_ref, status) in already:
                continue
            place = self._entity("place", place_ref)
            if place is not None and self.world.assign_place(subject, place, actor=caller):
                effects.append(f"assigned {place} to {subject}")
        return effects

    def _unit(self, record_id: str | None) -> str | None:
        """The unit whose Location has this id, if any."""
        if not record_id:
            return None
        return next((u for u in self.world.units if fhir_id(u) == record_id), None)

    def _entity(self, kind: str, record_id: str | None) -> str | None:
        return self.documenter.entities.get((kind, record_id)) if record_id else None
