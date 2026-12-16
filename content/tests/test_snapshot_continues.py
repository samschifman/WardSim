# SPDX-License-Identifier: Apache-2.0
"""Part 3, H62: a run of the conditions hospital warmed up from a snapshot is the same world as
one unbroken run. (Moved from the engine service's tests, which name no real content.)"""

from __future__ import annotations

from pathlib import Path

from wardsim_contracts.bundle import read_entries, simulation_part
from wardsim_contracts.run_set import RunSet
from wardsim_engine.runner import run_one

CONTENT = Path(__file__).resolve().parents[1]


def test_a_snapshot_of_the_conditions_hospital_continues_as_an_unbroken_run(
    tmp_path: Path,
) -> None:
    """Twelve hours from empty then twelve more, against one run of a day: the second half is
    the same world either way (H62). Two things are not the same and are left out, each logged
    in CHANGES_NEEDED.md: the scheduler's own event numbers held on steps (``*_event``), which a
    restore renumbers, and the ``involves`` annotation the recorder adds for the viewer, which
    after a restore names places an unbroken run's entry does not."""
    whole = run_one(
        CONTENT,
        RunSet(manifest="hospital-two-weeks-conditions", seeds=(3,), length="1d"),
        3,
        tmp_path / "whole",
    )
    split = run_one(
        CONTENT,
        RunSet(
            manifest="hospital-two-weeks-conditions",
            seeds=(3,),
            length="12h",
            warmUp="12h",
            start="2027-03-01T12:00:00+00:00",
        ),
        3,
        tmp_path / "split",
    )
    assert whole.bundle and split.bundle

    def world_only(value: object) -> object:
        if isinstance(value, dict):
            return {
                k: world_only(v)
                for k, v in value.items()
                if k != "involves" and not k.endswith("_event")
            }
        if isinstance(value, list):
            return [world_only(v) for v in value]
        return value

    def second_half(bundle: str) -> list[object]:
        return [
            world_only(simulation_part(e))
            for e in read_entries(Path(bundle) / "log.ndjson")
            if e["kind"] == "truth" and float(e["simTime"]) > 12 * 3600.0
        ]

    a, b = second_half(whole.bundle), second_half(split.bundle)
    assert len(a) == len(b) > 1000
    assert a == b
