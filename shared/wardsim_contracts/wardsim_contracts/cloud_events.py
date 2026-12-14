# SPDX-License-Identifier: Apache-2.0
"""The event stream's envelope: CloudEvents 1.0 (full-hospital ARCHITECTURE §10.2, Choice 5).

Every observable change in the simulated hospital reaches agents as one of these, carrying a FHIR
resource. The attribute names are CloudEvents' own, which are lower-case; our extension
attributes sit beside the standard ones:

* ``time`` is **simulated** time — when it happened in the world.
* ``walltime`` is when it happened for real.
* ``runid`` and ``sequence`` place it in a run's total order.
* ``traceparent`` carries W3C trace context when a caller supplied one.

Subjects on the bus are hierarchical, so an agent system can subscribe narrowly::

    wardsim.event.record.<ResourceType>.<created|updated>.<unit>
    wardsim.event.timer.<topic>

``<unit>`` is ``_`` when a resource belongs to no one unit.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

SUBJECT_PREFIX = "wardsim.event"
STREAM_NAME = "WARDSIM_EVENTS"
STREAM_SUBJECTS = [f"{SUBJECT_PREFIX}.>"]


class CloudEventType(StrEnum):
    RECORD_CREATED = "org.wardsim.record.created"
    RECORD_UPDATED = "org.wardsim.record.updated"
    #: A record resource deleted (A17): ``data`` names it; there is no resource left to carry.
    RECORD_DELETED = "org.wardsim.record.deleted"
    TIMER_FIRED = "org.wardsim.timer.fired"


class CloudEvent(BaseModel):
    """One event on the stream."""

    model_config = ConfigDict(extra="allow")

    specversion: str = "1.0"
    id: str
    source: str
    type: CloudEventType
    subject: str | None = None
    #: Simulated time, ISO 8601.
    time: str
    datacontenttype: str = "application/fhir+json"
    #: Wall-clock time, ISO 8601.
    walltime: str
    runid: str
    #: The entry's position in the run's total order, as a string (CloudEvents has no integer
    #: wide enough to be safe everywhere).
    sequence: str
    traceparent: str | None = None
    #: The id of the agent write this event follows from, if it does (H37): what the gateway
    #: called that write. An agent system tells its own echo from a new event by it.
    causedby: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


def record_subject(
    resource_type: str, created: bool, unit: str | None, *, deleted: bool = False
) -> str:
    """The bus subject for a change to a record resource."""
    change = "deleted" if deleted else "created" if created else "updated"
    return f"{SUBJECT_PREFIX}.record.{resource_type}.{change}.{_token(unit) if unit else '_'}"


def timer_subject(topic: str) -> str:
    return f"{SUBJECT_PREFIX}.timer.{topic}"


def _token(text: str) -> str:
    """One subject token: no dots, wildcards or spaces."""
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in text) or "_"
