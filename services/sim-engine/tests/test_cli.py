# SPDX-License-Identifier: Apache-2.0
"""Tests for the wardsim scenario CLI."""

from __future__ import annotations

from pathlib import Path

import pytest
from wardsim_sim.cli import main

_SCENARIOS_DIR = Path("scenarios")

_BROKEN_YAML_BAD_VERB = """\
# SPDX-License-Identifier: Apache-2.0
id: broken_verb
name: Broken Verb Test
seed:
  loader: "broken_verb.seed:build"
anchor: t
parameters:
  - key: t
    type: datetime
    default: "2026-01-01T08:00:00Z"
timeline:
  - at: "T-0"
    event: bad_event
    effects:
      - verb: nonexistent_verb
        params: {}
branches: []
"""

_BROKEN_YAML_BAD_REF = """\
# SPDX-License-Identifier: Apache-2.0
id: broken_ref
name: Broken Ref Test
seed:
  loader: "knee_replacement.seed.baseline:build_baseline_bundle"
anchor: t
parameters:
  - key: t
    type: datetime
    default: "2026-01-01T08:00:00Z"
timeline:
  - at: "T-0"
    event: test_event
    effects:
      - verb: raise_flag
        params:
          subject: "@nonexistent_label"
branches: []
"""


class TestScenarioList:
    def test_lists_knee_replacement(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(["scenario", "list"])
        assert rc == 0
        out = capsys.readouterr().out
        assert "knee_replacement" in out


class TestScenarioValidate:
    def test_knee_replacement_passes(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(["scenario", "validate", "knee_replacement"])
        assert rc == 0
        out = capsys.readouterr().out
        assert "Validation passed" in out

    def test_nonexistent_pack_fails(self) -> None:
        rc = main(["scenario", "validate", "nonexistent_pack"])
        assert rc == 1

    def test_broken_verb_fails(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        pack_dir = tmp_path / "broken_verb"
        pack_dir.mkdir()
        (pack_dir / "scenario.yaml").write_text(_BROKEN_YAML_BAD_VERB)
        rc = main(
            [
                "scenario",
                "validate",
                "broken_verb",
                "--scenarios-dir",
                str(tmp_path),
            ]
        )
        assert rc == 1
        err = capsys.readouterr().err
        assert "unknown verb" in err.lower() or "error" in err.lower()

    def test_broken_ref_fails(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        pack_dir = tmp_path / "broken_ref"
        pack_dir.mkdir()
        (pack_dir / "scenario.yaml").write_text(_BROKEN_YAML_BAD_REF)
        rc = main(
            [
                "scenario",
                "validate",
                "broken_ref",
                "--scenarios-dir",
                str(tmp_path),
            ]
        )
        assert rc == 1
        err = capsys.readouterr().err
        assert "unknown label ref" in err.lower() or "error" in err.lower()


class TestScenarioDryRun:
    def test_default_params(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(["scenario", "dry-run", "knee_replacement"])
        assert rc == 0
        out = capsys.readouterr().out
        assert "vendor_rep_delayed" in out
        assert "emit_communication" in out
        assert "raise_flag" in out
        assert "mark_device_unavailable" in out
        assert "transition_run_state" in out

    def test_custom_params(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(
            [
                "scenario",
                "dry-run",
                "knee_replacement",
                "--params",
                "rep_delay_hours=6",
            ]
        )
        assert rc == 0
        out = capsys.readouterr().out
        assert "T-6h" in out

    def test_nonexistent_pack_fails(self) -> None:
        rc = main(["scenario", "dry-run", "nonexistent_pack"])
        assert rc == 1


class TestScenarioNew:
    def test_scaffolds_pack(self, tmp_path: Path) -> None:
        rc = main(
            [
                "scenario",
                "new",
                "test_scenario",
                "--scenarios-dir",
                str(tmp_path),
            ]
        )
        assert rc == 0
        pack_dir = tmp_path / "test_scenario"
        assert (pack_dir / "scenario.yaml").is_file()
        assert (pack_dir / "seed" / "__init__.py").is_file()
        assert (pack_dir / "handlers" / "__init__.py").is_file()
        assert (pack_dir / "README.md").is_file()

    def test_existing_dir_fails(self, tmp_path: Path) -> None:
        (tmp_path / "existing").mkdir()
        rc = main(
            [
                "scenario",
                "new",
                "existing",
                "--scenarios-dir",
                str(tmp_path),
            ]
        )
        assert rc == 1
