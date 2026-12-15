# SPDX-License-Identifier: Apache-2.0
"""Part 4, H79: the clock when something is attached. It waits a tail only after an instant
that published something followed; every lease from an attachment says which event it answers,
and one that came after the clock moved on is written down as late."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.bundle import open_identity, read_entries
from wardsim_contracts.run_set import RunSet
from wardsim_contracts.run_state import RunState
from wardsim_engine.control import ControlFace
from wardsim_engine.following import subject_matches
from wardsim_engine.host import EngineHost

from wardsim_kernel import EntryKind, LogEntry, Visibility
from wardsim_record import MemoryBackend

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "engine" / "wardsim_content" / "tests" / "fixtures" / "content"
OPERATOR = {"id": "trial-runner", "role": "operator"}
AGENT = {"id": "sys:dispatcher", "role": "agent", "attachment": "sys"}
FOLLOWED = "wardsim.event.record.Location.updated.>"


def make(
    tmp_path: Path,
    *,
    follows: list[str],
    tail: float = 0.05,
    length: str = "3h",
    pace: float | None = None,
) -> tuple[EngineHost, ControlFace]:
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    run_set = RunSet.model_validate(
        {
            "name": "clock",
            "manifest": "fixture",
            "seeds": [5],
            "length": length,
            "disruptions": [],
            "attached": ["sys"],
        }
    )
    answer = control.handle(
        "run_create",
        {
            "caller": OPERATOR,
            "runSet": run_set.model_dump(mode="json", by_alias=True),
            "seed": 5,
            "clock": {
                "tailSeconds": tail,
                "tailAfterPublish": True,
                "maxHoldSeconds": 30,
                "quietSpeed": pace,
            },
            "attachments": [{"label": "sys", "issuer": "x", "follows": follows}],
        },
    )
    assert answer["status"] == "ok", answer
    deadline = time.monotonic() + 120
    while not control.state().get("made"):
        assert time.monotonic() < deadline and not control.state().get("error")
        time.sleep(0.02)
    return host, control


def finish(host: EngineHost, control: ControlFace) -> Path:
    assert host.bundle is not None
    bundle = host.bundle.path
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    deadline = time.monotonic() + 300
    while not (host.state is RunState.COMPLETED and host.bundle is None):
        assert time.monotonic() < deadline
        time.sleep(0.05)
    return bundle


def tails(bundle: Path) -> int:
    return sum(
        1
        for e in read_entries(bundle / "log.ndjson")
        if e["kind"] == "clock"
        and e["payload"].get("event") == "state_changed"
        and e["payload"].get("state") == "tail"
    )


def test_subject_patterns_match_as_nats_does() -> None:
    assert subject_matches("wardsim.event.>", "wardsim.event.record.Task.created._")
    assert subject_matches(
        "wardsim.event.record.*.created.>", "wardsim.event.record.Task.created.ed"
    )
    assert not subject_matches("wardsim.event.record.Task.created", "wardsim.event.record.Task")
    assert not subject_matches("wardsim.event.timer.x", "wardsim.event.timer.y")


def test_with_nobody_following_the_clock_waits_no_tail_and_the_run_is_the_same(
    tmp_path: Path,
) -> None:
    host, control = make(tmp_path / "a", follows=[], tail=0.2)
    began = time.monotonic()
    attached = finish(host, control)
    assert tails(attached) == 0
    assert time.monotonic() - began < 60
    host, control = make(tmp_path / "b", follows=[FOLLOWED], tail=0.0)
    other = finish(host, control)
    assert open_identity(attached).simulation_digest == open_identity(other).simulation_digest


def test_with_a_follower_of_one_subject_the_clock_waits_only_after_it(tmp_path: Path) -> None:
    host, control = make(tmp_path, follows=[FOLLOWED], tail=0.01)
    following = host.following
    assert following is not None
    bundle = finish(host, control)
    created = {
        e["simTime"]
        for e in read_entries(bundle / "log.ndjson")
        if e["kind"] == "record"
        and e["payload"].get("resource", {}).get("resourceType") == "Location"
        and int(e["payload"].get("version", 1)) > 1
        and e["visibility"] == "observable"
    }
    # One tail for each instant that published an encounter created, and for no other.
    assert following.followed_instants == len(created) > 0
    assert following.unfollowed_publishes > 0
    assert tails(bundle) <= following.followed_instants


def test_a_lease_from_an_attachment_must_say_what_it_answers(tmp_path: Path) -> None:
    host, control = make(tmp_path, follows=[], pace=60.0)
    control.handle("start", {"caller": OPERATOR})
    control.handle("pause", {"caller": OPERATOR})
    refused = control.handle("work_start", {"caller": AGENT, "id": "w1"})
    assert refused["status"] == "error" and "which event it answers" in refused["reason"]
    table = control.handle("work_start", {"caller": {"id": "dev", "role": "agent"}, "id": "w2"})
    assert table["status"] == "ok"
    control.handle("work_finish", {"caller": {"id": "dev", "role": "agent"}, "id": "w2"})
    ahead = control.handle("work_start", {"caller": AGENT, "id": "w3", "after": 10**9})
    assert ahead["status"] == "error" and "not yet published" in ahead["reason"]
    control.handle("stop", {"caller": OPERATOR})


def late_leases(bundle: Path) -> tuple[int, int]:
    answers = [
        e["payload"]
        for e in read_entries(bundle / "log.ndjson")
        if e["kind"] == "clock" and e["payload"].get("event") == "lease_answers"
    ]
    return sum(1 for a in answers if a["late"]), len(answers)


@pytest.mark.parametrize(("tail", "late"), [(0.0, True), (1.0, False)])
def test_a_short_tail_makes_late_leases_and_they_are_counted(
    tmp_path: Path, tail: float, late: bool
) -> None:
    """A follower that answers each place updated 0.4 s after it sees it: with no tail the
    clock has moved on; with a tail it has not."""
    host, control = make(tmp_path, follows=[FOLLOWED], tail=tail, length="3h", pace=3600.0)
    seen: list[int] = []

    def listener(entry: LogEntry) -> None:
        if (
            entry.kind is EntryKind.RECORD
            and entry.visibility is Visibility.OBSERVABLE
            and entry.payload.get("resource", {}).get("resourceType") == "Location"
            and int(entry.payload.get("version", 1)) > 1
        ):
            seen.append(entry.seq)
            threading.Timer(0.4, answer, args=(entry.seq,)).start()

    def answer(seq: int) -> None:
        body: dict[str, Any] = {
            "caller": AGENT,
            "id": f"case/{seq}",
            "ttlSeconds": 0.1,
            "after": seq,
        }
        control.handle("work_start", body)
        control.handle("work_finish", {"caller": AGENT, "id": f"case/{seq}"})

    assert host.kernel is not None
    host.kernel.recorder.subscribe(listener)
    bundle = finish(host, control)
    time.sleep(0.2)
    counted_late, counted = late_leases(bundle)
    assert counted > 0
    assert (counted_late > 0) is late
