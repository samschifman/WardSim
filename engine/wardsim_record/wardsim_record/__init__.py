# SPDX-License-Identifier: Apache-2.0
"""Truth into record (ARCHITECTURE §9).

The engine holds what is true. The record holds what has been written down, which can be late,
missing or wrong. This package is the bridge: the documentation plug-in decides what is written
and when, the **record view** keeps the engine's own copy of the record, and the **record
writer** sends each instant's changes to the FHIR server as one batch, before anything is
published.

It names no kind of unit or service. What a step writes comes from a template in content.
"""

from wardsim_record.documenter import Documenter
from wardsim_record.ids import fhir_id
from wardsim_record.view import RecordView
from wardsim_record.writer import (
    FhirServerBackend,
    MemoryBackend,
    NoServerBackend,
    RecordBackend,
    RecordWriter,
)

__all__ = [
    "Documenter",
    "FhirServerBackend",
    "MemoryBackend",
    "NoServerBackend",
    "RecordBackend",
    "RecordView",
    "RecordWriter",
    "fhir_id",
]
