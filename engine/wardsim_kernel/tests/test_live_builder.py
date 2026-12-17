# SPDX-License-Identifier: Apache-2.0
"""The live view index (H47, A1, A7): written as each hour closes, the open hour on disk, and a
watcher resuming from any sequence number. Moved from the engine service's live view tests:
they use the kernel's builder only."""

from __future__ import annotations

import json
from pathlib import Path

from wardsim_contracts.view_index import entries_after
from wardsim_kernel.view import VIEW, LiveBuilder

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "view-bundle"


def test_the_partial_index_is_written_as_each_hour_closes(tmp_path: Path) -> None:
    source = FIXTURE
    bundle = tmp_path / "b"
    bundle.mkdir()
    live = LiveBuilder(bundle, "run-x")
    entries = [json.loads(line) for line in (source / "log.ndjson").read_text().splitlines()]
    for entry in entries:
        live.take(entry)
        if entry["simTime"] >= 3 * 3600:
            break
    index = json.loads((bundle / VIEW / "index.json").read_text())
    assert index["live"] is True and [h[0] for h in index["hours"]] == [0, 1, 2]
    assert (
        live.now()["seq"] == entries[[e["simTime"] >= 3 * 3600 for e in entries].index(True)]["seq"]
    )


def test_the_open_hour_is_on_disk_and_a_watcher_resumes_from_any_seq(
    tmp_path: Path,
) -> None:
    source = FIXTURE
    bundle = tmp_path / "b"
    bundle.mkdir()
    live = LiveBuilder(bundle, "run-x")
    # On disk before anything has happened, so a watcher can open the run at once.
    assert json.loads((bundle / VIEW / "index.json").read_text())["live"] is True
    entries = [json.loads(line) for line in (source / "log.ndjson").read_text().splitlines()]
    taken = []
    for entry in entries:
        if entry["simTime"] >= 3.5 * 3600:
            break
        live.take(entry)
        taken.append(entry)
    head = live.now()
    assert head == {"hour": 3, "seq": taken[-1]["seq"], "simTime": taken[-1]["simTime"]}
    assert (bundle / VIEW / "open" / "3.ndjson").is_file()
    # From anywhere: the seqs after it, in order, with every record write's body.
    for since in (0, taken[40]["seq"], taken[-5]["seq"]):
        got = list(entries_after(bundle / VIEW, since))
        assert [int(e["seq"]) for e, _ in got] == [int(e["seq"]) for e in taken if e["seq"] > since]
        assert all(body is not None for e, body in got if e["kind"] == "record")
    # Once the hour closes, its open file goes and its chunk serves the same entries.
    for entry in entries[len(taken) :]:
        live.take(entry)
        if entry["simTime"] >= 4 * 3600:
            break
    assert not (bundle / VIEW / "open" / "3.ndjson").exists()
    later = [int(e["seq"]) for e, _ in entries_after(bundle / VIEW, taken[-5]["seq"])]
    assert later[:4] == [int(e["seq"]) for e in taken[-4:]]
