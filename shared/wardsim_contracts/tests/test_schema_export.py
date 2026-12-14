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
        assert schema["type"] == "object"
        assert "properties" in schema


def test_the_event_envelope_is_a_cloud_event(tmp_path: Path) -> None:
    export(tmp_path)
    schema = json.loads((tmp_path / "CloudEvent.schema.json").read_text(encoding="utf-8"))
    assert {"specversion", "id", "source", "type", "subject", "time"} <= set(schema["properties"])


def test_no_retired_contract_is_exported(tmp_path: Path) -> None:
    names = {p.name for p in export(tmp_path)}
    for retired in ("Event", "MetricsSnapshot", "RunScorecard", "ScenarioManifest"):
        assert f"{retired}.schema.json" not in names
    assert not any("Body" in n or "Command" in n for n in names)
