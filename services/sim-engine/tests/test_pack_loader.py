# SPDX-License-Identifier: Apache-2.0
"""Tests for the scenario pack loader."""

from __future__ import annotations

from pathlib import Path

import pytest
from wardsim_sim.pack_loader import (
    PackNotFoundError,
    ParameterError,
    discover_packs,
    load_manifest,
    resolve_label_refs,
    resolve_params,
)

_MINIMAL_YAML = """\
id: test_pack
name: Test Pack
description: A test scenario.
seed:
  loader: "test_pack.seed:build"
anchor: surgery_time
parameters:
  - key: surgery_time
    type: datetime
    default: "2026-06-15T07:30:00Z"
  - key: delay_hours
    type: int
    default: 14
    min: 1
    max: 48
timeline:
  - at: "T-7d"
    event: pre_op
  - at: "T-{delay_hours}h"
    event: incident
  - at: "T-0"
    event: surgery_start
branches:
  - onCommand: cancel_appointment
    effects:
      - verb: set_appointment_status
        params:
          status: cancelled
"""


@pytest.fixture()
def scenarios_dir(tmp_path: Path) -> Path:
    """Create a temporary scenarios directory with a test pack."""
    pack_dir = tmp_path / "test_pack"
    pack_dir.mkdir()
    (pack_dir / "scenario.yaml").write_text(_MINIMAL_YAML)
    return tmp_path


class TestDiscoverPacks:
    def test_finds_pack(self, scenarios_dir: Path) -> None:
        packs = discover_packs(scenarios_dir)
        assert packs == ["test_pack"]

    def test_ignores_dirs_without_yaml(self, tmp_path: Path) -> None:
        (tmp_path / "no_yaml").mkdir()
        packs = discover_packs(tmp_path)
        assert packs == []

    def test_nonexistent_dir(self, tmp_path: Path) -> None:
        packs = discover_packs(tmp_path / "nope")
        assert packs == []

    def test_multiple_packs_sorted(self, tmp_path: Path) -> None:
        for name in ["zebra", "alpha"]:
            d = tmp_path / name
            d.mkdir()
            (d / "scenario.yaml").write_text(
                _MINIMAL_YAML.replace("id: test_pack", f"id: {name}")
            )
        packs = discover_packs(tmp_path)
        assert packs == ["alpha", "zebra"]


class TestLoadManifest:
    def test_parses_yaml(self, scenarios_dir: Path) -> None:
        m = load_manifest(scenarios_dir, "test_pack")
        assert m.id == "test_pack"
        assert m.anchor == "surgery_time"
        assert len(m.parameters) == 2
        assert len(m.timeline) == 3
        assert len(m.branches) == 1

    def test_unknown_pack_raises(self, scenarios_dir: Path) -> None:
        with pytest.raises(PackNotFoundError):
            load_manifest(scenarios_dir, "nonexistent")


class TestResolveParams:
    def test_defaults(self, scenarios_dir: Path) -> None:
        m = load_manifest(scenarios_dir, "test_pack")
        params = resolve_params(m)
        assert params["delay_hours"] == 14
        assert params["surgery_time"] == "2026-06-15T07:30:00Z"

    def test_override(self, scenarios_dir: Path) -> None:
        m = load_manifest(scenarios_dir, "test_pack")
        params = resolve_params(m, {"delay_hours": 6})
        assert params["delay_hours"] == 6

    def test_out_of_bounds_raises(self, scenarios_dir: Path) -> None:
        m = load_manifest(scenarios_dir, "test_pack")
        with pytest.raises(ParameterError, match="min"):
            resolve_params(m, {"delay_hours": 0})

    def test_over_max_raises(self, scenarios_dir: Path) -> None:
        m = load_manifest(scenarios_dir, "test_pack")
        with pytest.raises(ParameterError, match="max"):
            resolve_params(m, {"delay_hours": 100})

    def test_unknown_param_raises(self, scenarios_dir: Path) -> None:
        m = load_manifest(scenarios_dir, "test_pack")
        with pytest.raises(ParameterError, match="Unknown"):
            resolve_params(m, {"bogus": 42})


class TestResolveLabelRefs:
    def test_chains_correctly(self) -> None:
        labels = {"patient": "urn:uuid:aaa", "appointment": "urn:uuid:bbb"}
        urn_to_server = {"urn:uuid:aaa": "Patient/1", "urn:uuid:bbb": "Appointment/2"}
        result = resolve_label_refs(labels, urn_to_server)
        assert result == {"patient": "Patient/1", "appointment": "Appointment/2"}

    def test_missing_urn_skipped(self) -> None:
        labels = {"patient": "urn:uuid:aaa", "orphan": "urn:uuid:zzz"}
        urn_to_server = {"urn:uuid:aaa": "Patient/1"}
        result = resolve_label_refs(labels, urn_to_server)
        assert result == {"patient": "Patient/1"}
        assert "orphan" not in result
