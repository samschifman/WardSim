# SPDX-License-Identifier: Apache-2.0
"""Part 4, H79: the clock when something is attached. It waits a tail only after an instant
that published something followed; every lease from an attachment says which event it answers,
and one that came after the clock moved on is written down as late."""

from __future__ import annotations

import queue
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.bundle import open_identity, read_entries
from wardsim_contracts.run_set import RunSet
from wardsim_contracts.run_state import RunState
from wardsim_engine.control import ControlFace
from wardsim_engine.following import subject_matches
from wardsim_engine.host import EngineHost
from wardsim_testing import wait_until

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
    listener: Any = None,
) -> tuple[EngineHost, ControlFace]:
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    if listener is not None:
        host.add_entry_listener(lambda e: listener(host, e))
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
    made = wait_until(lambda: control.state().get("made") or control.state().get("error"))
    assert made is True, control.state()
    return host, control


def finish(host: EngineHost, control: ControlFace) -> Path:
    assert host.bundle is not None
    bundle = host.bundle.path
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    wait_until(
        lambda: host.state is RunState.COMPLETED and host.bundle is None,
        timeout=300,
        what="the run completed and its bundle closed",
    )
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
    attached = finish(host, control)
    assert tails(attached) == 0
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
    host.close()


def late_leases(bundle: Path) -> tuple[int, int]:
    answers = [
        e["payload"]
        for e in read_entries(bundle / "log.ndjson")
        if e["kind"] == "clock" and e["payload"].get("event") == "lease_answers"
    ]
    return sum(1 for a in answers if a["late"]), len(answers)


@pytest.mark.parametrize(("tail", "late"), [(0.0, True), (60.0, False)])
def test_a_lease_is_late_only_if_the_clock_has_moved_on(
    tmp_path: Path, tail: float, late: bool
) -> None:
    """A follower answers the first place updated it sees. With no tail, it answers once the
    clock has moved past that event, and the lease is late; with a tail, it answers while the
    clock waits in the tail, and it is not. The test waits for those states, not for time."""
    host, control = make(tmp_path, follows=[FOLLOWED], tail=tail, length="3d", pace=3600.0)
    seen: queue.Queue[tuple[int, float]] = queue.Queue()

    def listener(entry: LogEntry) -> None:
        if (
            entry.kind is EntryKind.RECORD
            and entry.visibility is Visibility.OBSERVABLE
            and entry.payload.get("resource", {}).get("resourceType") == "Location"
            and int(entry.payload.get("version", 1)) > 1
        ):
            seen.put((entry.seq, entry.sim_time))

    assert host.kernel is not None and host.bundle is not None
    host.kernel.recorder.subscribe(listener)
    bundle = host.bundle.path
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    seq, at = seen.get(timeout=120)
    if late:
        wait_until(lambda: host.read_clock()["simSeconds"] > at, what="the clock moved on")
    else:
        assert host.read_clock()["simSeconds"] == at  # in the tail, waiting for an answer
    body: dict[str, Any] = {"caller": AGENT, "id": f"case/{seq}", "ttlSeconds": 0.1, "after": seq}
    assert control.handle("work_start", body)["status"] == "ok"
    control.handle("work_finish", {"caller": AGENT, "id": f"case/{seq}"})
    control.handle("stop", {"caller": OPERATOR})
    wait_until(lambda: host.bundle is None, what="the bundle closed")
    assert late_leases(bundle) == ((1 if late else 0), 1)


# ------------------------------------------------------------- the part 4 code review


def test_review_8_after_is_ignored_in_a_run_with_nothing_attached(tmp_path: Path) -> None:
    """Finding 8: a run made from a manifest keeps no instants; a lease that says ``after`` is
    taken as before, and no answer is logged."""
    host = EngineHost(runs_dir=tmp_path, record_backend=MemoryBackend())
    control = ControlFace(host, content_dir=FIXTURES)
    made = control.handle("run_create", {"caller": OPERATOR, "manifest": "fixture", "seed": 1})
    assert made["status"] == "ok", made
    assert host.instants is None
    # A note whose detail names a key the entry itself uses is taken, not an error.
    noted = control.handle("note", {"caller": OPERATOR, "note": "n", "event": "x", "label": "s"})
    assert noted["status"] == "ok", noted
    control.handle("settings", {"caller": OPERATOR})
    assert control.handle("start", {"caller": OPERATOR})["status"] == "ok"
    dev = {"id": "dev", "role": "agent"}
    taken = control.handle("work_start", {"caller": dev, "id": "w", "ttlSeconds": 5, "after": 1})
    assert taken["status"] == "ok", taken
    control.handle("work_finish", {"caller": dev, "id": "w"})
    wait_until(lambda: host.state is RunState.COMPLETED and host.bundle is None)


def test_review_the_instant_is_known_before_the_event_is_published(tmp_path: Path) -> None:
    """Found on the stack: the instant tracker hears an entry before the publisher does, so an
    agent answering an event at once is never told it is not yet published."""
    seen: list[bool] = []

    def publisher(host: EngineHost, entry: LogEntry) -> None:
        if host.instants is not None:
            seen.append(host.instants.time_of(entry.seq) is not None)

    host, control = make(tmp_path, follows=[FOLLOWED], listener=publisher)
    finish(host, control)
    assert len(seen) > 100 and all(seen)


def test_review_an_instant_is_counted_once_however_often_it_is_asked() -> None:
    """Code review: ``take`` is asked by the timer path and by the record flush in one instant."""
    from wardsim_engine.following import Following

    following = Following(lambda e: "wardsim.event.record.Task.created.x")
    following.follow("declared:sys", ["wardsim.event.record.Task.>"])

    def entry(seq: int, at: float) -> LogEntry:
        return LogEntry(seq, at, 0.0, EntryKind.RECORD, Visibility.OBSERVABLE, "w", None, {})

    following.see(entry(1, 10.0))
    assert following.take()
    following.see(entry(2, 10.0))
    assert following.take()
    following.see(entry(3, 11.0))
    assert following.take() and not following.take()
    assert following.followed_instants == 2
