# SPDX-License-Identifier: Apache-2.0
"""Tests for JSON Schema export."""

from __future__ import annotations

import json
from pathlib import Path

from wardsim_contracts.export_schema import SCHEMA_MODELS, export


def test_export_writes_valid_json_for_every_model(tmp_path: Path) -> None:
    written = export(tmp_path)
    assert len(written) == len(SCHEMA_MODELS)
    for path in written:
        assert path.exists()
        schema = json.loads(path.read_text(encoding="utf-8"))
        # Every exported schema is an object schema with properties.
        assert schema["type"] == "object"
        assert "properties" in schema


def test_event_schema_uses_camelcase_aliases(tmp_path: Path) -> None:
    export(tmp_path)
    schema = json.loads((tmp_path / "Event.schema.json").read_text(encoding="utf-8"))
    assert "simTime" in schema["properties"]
    assert "wallTime" in schema["properties"]
    assert "causedBy" in schema["properties"]
