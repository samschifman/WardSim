# SPDX-License-Identifier: Apache-2.0
"""What scenario 5's two fixed rules share (part 6, H127): who is waiting for a ward bed, which beds
are ready, as the record shows them. ``wards`` maps the service a bed request names to the beginning
of its wards' names; every name comes from ``attachOptions``. Not agents, and nobody's test arms."""

from __future__ import annotations

from typing import Any

from lever_base import LeverScript, coded, ref_id

from wardsim_record import base


class BedRule(LeverScript):
    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        #: A search asked about already: one ask each.
        self.asked: set[str] = set()

    def waiting(self) -> list[tuple[str, str, str]]:
        """Each open request for a ward bed not asked about yet, oldest first: its id, the patient,
        and the service of the ward wanted."""
        found = []
        for task in sorted(self.read("Task"), key=lambda t: (str(t.get("authoredOn")), t["id"])):
            wanted = next((i.get("valueString") for i in task.get("input", [])), None)
            if (
                task.get("status") == "in-progress"
                and wanted in self.options["wards"]
                and str(self.options["bed_service"]) in coded(task, "code", base.CS_SERVICE)
                and str(task["id"]).startswith(str(self.options["search_ids"]))
                and task["id"] not in self.asked
            ):
                found.append((str(task["id"]), ref_id(task.get("for")), str(wanted)))
        return found

    def ready(self) -> dict[str, int]:
        """How many beds the record shows ready and kept for nobody, by ward."""
        beds: dict[str, int] = {}
        kept = {
            ref_id(p.get("actor"))
            for a in self.read("Appointment")
            if a.get("status") == "booked"
            for p in a.get("participant", [])
        }
        for bed in self.free_places(str(self.options["bed_kind"])):
            if bed["id"] in kept:
                continue
            ward = str(bed["id"]).rsplit(f"-{self.options['bed_kind']}-", 1)[0]
            beds[ward] = beds.get(ward, 0) + 1
        return beds

    def of_service(self, ward: str, service: str) -> bool:
        return ward.startswith(str(self.options["wards"][service]))
