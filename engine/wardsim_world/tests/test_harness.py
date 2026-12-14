# SPDX-License-Identifier: Apache-2.0
"""The part 2.5 scenario harness (M1): it answers from the log alone."""

from __future__ import annotations

from pathlib import Path

from wardsim_kernel.testing import ListSink
from wardsim_world.bench import bench, fixed
from wardsim_world.harness import RunLog, gaps, occurrences, trial, unclosed

HOUR = 3600.0

CLEAN = [
    {"event": "point", "point": "p1", "subject": "x1", "at": 10.0},
    {"event": "point", "point": "p2", "subject": "x1", "at": 70.0},
    {"event": "waiting_for", "why": "qualification", "subject": "x1", "at": 20.0},
]
PLANTED = [
    *CLEAN,
    {"event": "thing_went_wrong", "cause": "nobody knew", "subject": "x1", "at": 30.0},
    {"event": "thing_went_wrong", "cause": "nobody knew", "subject": "x2", "at": 40.0},
    {"event": "thing_went_wrong", "why": "off duty", "subject": "x3", "at": 50.0},
]


def test_the_harness_finds_a_failure_planted_in_a_hand_written_log_and_none_in_a_clean_one() -> (
    None
):
    clean = occurrences([RunLog.from_entries(CLEAN)], "thing_went_wrong")
    assert not clean.occurred and clean.total == 0 and clean.runs_with == 0
    planted = occurrences(
        [RunLog.from_entries(CLEAN, 1), RunLog.from_entries(PLANTED, 2)], "thing_went_wrong"
    )
    assert planted.occurred and planted.total == 3 and planted.runs_with == 1
    assert planted.per_run == [0, 3] and planted.mean == 1.5
    assert planted.causes == {"nobody knew": 2, "off duty": 1}
    assert planted.examples[0]["seed"] == 2
    # A filter narrows it: by a field's value, or by a test of it.
    assert occurrences([RunLog.from_entries(PLANTED)], "thing_went_wrong", subject="x2").total == 1
    later = occurrences(
        [RunLog.from_entries(PLANTED)], "thing_went_wrong", at=lambda t: t is not None and t > 35
    )
    assert later.total == 2


def test_gaps_pair_the_first_start_with_the_first_end_after_it_by_key() -> None:
    log = RunLog.from_entries(
        [
            {"event": "began", "subject": "a", "at": 0.0},
            {"event": "began", "subject": "b", "at": 5.0},
            {"event": "began", "subject": "a", "at": 7.0},
            {"event": "ended", "subject": "a", "at": 30.0},
        ]
    )
    assert gaps([log], "began", "ended") == [30.0]
    assert unclosed([log], "began", "ended") == 1


def test_the_harness_runs_an_invented_hospital_over_seeds_and_reads_its_log(
    tmp_path: Path,
) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "places": [{"kind": "nook"}],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [{"step": "see", "who": ["r1"], "how_long": "param:t", "point": "p1"}],
            }
        ],
    }

    def build(root: Path, seed: int) -> tuple[object, ListSink]:
        sink = ListSink()
        world = bench(
            root,
            {"u": unit},
            [
                {
                    "id": "u1",
                    "definition": "u",
                    "places": {"nook": 1},
                    "staff": {"r1": {"always": 1}},
                }
            ],
            [fixed("t", 5)],
            per_day=48,
            seed=seed,
            sink=sink,
        )
        return world, sink

    logs = trial(build, seeds=range(3), until=6 * HOUR, root=tmp_path)
    assert [log.seed for log in logs] == [0, 1, 2]
    seen = occurrences(logs, "point", point="p1")
    assert seen.runs_with == 3 and seen.total > 3
    # Different seeds, different arrivals: the logs are not all the same.
    assert len({len(log.entries) for log in logs}) > 1 or len(set(seen.per_run)) > 1
