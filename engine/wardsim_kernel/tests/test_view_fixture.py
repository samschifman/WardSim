# SPDX-License-Identifier: Apache-2.0
"""The committed view-index fixture (H45) is what the builder makes from its log, and the
reference reducer agrees with a replay from the start at every entry. It is a contract with the
viewer's reducer (``ui/src/viewer/testing/fixture.ts``). To make ``view/`` again after a change
to the builder: delete it and run ``wardsim_kernel.view.build(<the folder>, key_every_hours=2)``
(``fixtures/view-bundle/README.md``)."""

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
    assert (copy / VIEW / "layout.json").read_bytes() == (FIXTURE / "layout.json").read_bytes()
    made = {p.relative_to(copy / VIEW): p.read_bytes() for p in (copy / VIEW).rglob("*.json")}
    held = {p.relative_to(FIXTURE / VIEW): p.read_bytes() for p in (FIXTURE / VIEW).rglob("*.json")}
    assert made == held


def test_the_reference_reducer_agrees_with_a_replay_at_every_entry() -> None:
    entries = [e.to_dict() for e in RunBundle(FIXTURE).log()]
    view = View(FIXTURE / VIEW)
    for entry in entries:
        seq = int(entry["seq"])
        truth, record = view.state_at(seq)
        expected_truth, expected_record = rough_state_at(entries, seq, present_only=True)
        assert {k: v for k, v in truth.items() if v} == {
            k: v for k, v in expected_truth.items() if v
        }
        assert record == expected_record


def test_the_expected_states_the_viewer_is_tested_against_are_the_reference_reducers() -> None:
    import json

    expected = json.loads((FIXTURE / "expected-states.json").read_text())
    view = View(FIXTURE / VIEW)
    for seq, state in expected.items():
        truth, record = view.state_at(int(seq))
        assert state["truth"] == {k: v for k, v in truth.items() if v}
        assert state["record"] == {f"{t}/{i}": body for (t, i), body in record.items()}


def test_record_behind_counts_the_places_whose_location_says_otherwise(tmp_path: Path) -> None:
    import json

    from wardsim_kernel.bundle import Provenance, canonical_json

    bundle = tmp_path / "b"
    bundle.mkdir()
    provenance = Provenance(run_id="r", seed=1, seed_drawn=False, log_format=2)
    (bundle / "manifest.json").write_text(json.dumps(provenance.to_dict()))

    def entry(seq: int, at: float, kind: str, payload: dict[str, object]) -> dict[str, object]:
        return {"seq": seq, "simTime": at, "kind": kind, "actor": "", "payload": payload}

    def place(seq: int, at: float, status: str) -> dict[str, object]:
        after = {"id": "u/p-1", "unit": "u", "place_kind": "k", "status": status}
        payload = {"entityKind": "place", "entityId": "u/p-1", "after": after}
        return entry(seq, at, "truth", payload)

    def location(seq: int, at: float, code: str) -> dict[str, object]:
        body = {"resourceType": "Location", "id": "u-p-1", "operationalStatus": {"code": code}}
        return entry(seq, at, "record", {"resource": body})

    log = [
        place(1, 0.0, "free"),
        location(2, 0.0, "U"),  # faithful
        place(3, 600.0, "held"),  # the record still says U: behind
        location(4, 1500.0, "O"),  # caught up
        place(5, 2400.0, "free"),  # behind again
        place(6, 3000.0, "free"),
    ]
    (bundle / "log.ndjson").write_text("\n".join(canonical_json(e) for e in log) + "\n")
    build(bundle)
    behind = json.loads((bundle / VIEW / "series.json").read_text())["behind"]
    # Each five-minute mark counts the state just before it, as the held series does.
    assert behind[:9] == [0, 0, 1, 1, 1, 0, 0, 0, 1]
