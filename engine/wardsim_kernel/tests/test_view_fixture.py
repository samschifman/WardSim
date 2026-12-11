# SPDX-License-Identifier: Apache-2.0
"""The committed view-index fixture (H45) is what the builder makes from its log, and the
reference reducer agrees with a replay from the start at every entry."""

from __future__ import annotations

import shutil
from pathlib import Path

from wardsim_kernel.history import rough_state_at
from wardsim_kernel.view import VIEW, View, build

from wardsim_kernel import RunBundle

FIXTURE = Path(__file__).parent / "fixtures" / "view-bundle"


def test_the_committed_index_is_the_one_the_builder_makes(tmp_path: Path) -> None:
    copy = tmp_path / "bundle"
    shutil.copytree(FIXTURE, copy)
    shutil.rmtree(copy / VIEW)
    build(copy, key_every_hours=2)
    made = {p.relative_to(copy / VIEW): p.read_bytes() for p in (copy / VIEW).rglob("*.json")}
    held = {p.relative_to(FIXTURE / VIEW): p.read_bytes() for p in (FIXTURE / VIEW).rglob("*.json")}
    assert made == held


def test_the_reference_reducer_agrees_with_a_replay_at_every_entry() -> None:
    entries = [e.to_dict() for e in RunBundle(FIXTURE).log()]
    view = View(FIXTURE / VIEW)
    assert len(view.index["keys"]) == 3
    for entry in entries:
        seq = int(entry["seq"])
        truth, record = view.state_at(seq)
        expected_truth, expected_record = rough_state_at(entries, seq)
        assert {k: v for k, v in truth.items() if v} == {
            k: v for k, v in expected_truth.items() if v
        }
        assert record == expected_record
