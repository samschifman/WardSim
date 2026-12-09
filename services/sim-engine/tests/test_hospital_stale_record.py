# SPDX-License-Identifier: Apache-2.0
"""Hidden truth: a record that lags the world (phase H24).

What is written is correct, but some of it is written late. At level zero the record is always
true. Above zero a lag appears at the rate the setting says. An agent, reading only the record,
cannot tell which it is looking at.
"""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Any

import pytest
from wardsim_engine.control import ControlFace
from wardsim_engine.host import EngineHost
from wardsim_engine.observer import ObserverFace
from wardsim_kernel.testing import ListSink
from wardsim_plugins.defaults import AtOnceAndCorrect, WrittenLate
from wardsim_world.bench import install_stop, run
from wardsim_world.testing import make_world

from wardsim_content import ContentLibrary, PackageKind
from wardsim_kernel import EntryKind
from wardsim_plugins import default_registry
from wardsim_record import Documenter, MemoryBackend, RecordView, RecordWriter, base
from wardsim_world import Person, Place, StepState, World

FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"
START = datetime(2027, 3, 1, tzinfo=UTC)
HOUR, DAY = 3600.0, 86400.0
OPERATOR = {"id": "sam", "role": "operator"}
AGENT = {"id": "agent-7", "role": "agent"}


class Rig:
    """A fixture hospital with a record kept beside it, and everything that was logged."""

    def __init__(self, content: Path, behaviour: str, *, documentation: Any = None) -> None:
        binds = dict(
            ContentLibrary(content).package(PackageKind.BEHAVIOUR, behaviour).manifest.plugins.binds
        )
        plugins = default_registry().resolve(binds)
        self.sink = ListSink()
        self.world: World = make_world(
            content, "fixture-a", "fixture-pop", behaviour, seed=3, sink=self.sink, plugins=plugins,
            build=False,
        )  # fmt: skip
        self.delays: list[tuple[str, float]] = []
        if documentation is not None:
            self._count(documentation)
        install_stop(self.world)
        self.record = RecordView()
        self.documenter = Documenter(
            self.world, self.record, lambda s: START + timedelta(seconds=s)
        )
        self.backend = MemoryBackend()
        writer = RecordWriter(self.record, self.backend, self.world.kernel.recorder)
        self.world.clock.add_settle_hook(writer.flush)
        self.documenter.write_static()
        self.world.build()

    def _count(self, kind: type) -> None:
        plugin = self.world.plugins.documentation
        assert isinstance(plugin, kind)
        document = plugin.document

        def counted(change: Any, rng: Any) -> Any:
            writes = document(change, rng)
            self.delays.extend((change.change, w.delay) for w in writes)
            return writes

        plugin.document = counted  # type: ignore[method-assign]

    def record_log(self) -> list[tuple[float, str, str, str]]:
        out = []
        for entry in self.sink.entries:
            if entry.kind is EntryKind.RECORD:
                payload = entry.payload
                body = json.dumps(payload["resource"], sort_keys=True)
                out.append((entry.sim_time, payload["resourceType"], payload["id"], body))
        return out


def state_in(resource: dict[str, Any]) -> str | None:
    """The state a record resource shows for a place or a piece of equipment."""
    for extension in resource.get("extension", []):
        if extension["url"] == base.EXT_STATE:
            return str(extension["valueString"])
    return None


def with_share(tmp_path: Path, share: float) -> Path:
    content = tmp_path / f"content-{share}"
    shutil.copytree(FIXTURES, content)
    parameters = content / "behaviours" / "fixture-late" / "parameters.yaml"
    text = parameters.read_text()
    assert "value: 0.5, unit: share" in text
    parameters.write_text(text.replace("value: 0.5, unit: share", f"value: {share}, unit: share"))
    return content


@pytest.fixture(scope="module")
def late() -> Rig:
    rig = Rig(FIXTURES, "fixture-late", documentation=WrittenLate)
    run(rig.world, 2 * DAY)
    return rig


# ================================================================ level zero


def test_at_level_zero_the_record_and_the_truth_agree_at_every_instant(tmp_path: Path) -> None:
    zero = Rig(with_share(tmp_path, 0.0), "fixture-late", documentation=WrittenLate)
    for hour in range(1, 25):
        run(zero.world, hour * HOUR)
        assert zero.documenter.divergence() == [], hour
        assert zero.documenter.pending == 0
    assert all(delay == 0.0 for _, delay in zero.delays) and len(zero.delays) > 500


def test_the_mechanism_adds_nothing_by_itself(tmp_path: Path) -> None:
    """At level zero the late-writing plug-in gives the very record the default gives."""
    zero = Rig(with_share(tmp_path, 0.0), "fixture-late")
    plain = Rig(FIXTURES, "fixture-late")
    # The same staff rules, with the default documentation in place of the late one.
    object.__setattr__(plain.world.plugins, "documentation", AtOnceAndCorrect())
    plain.documenter._plugin = plain.world.plugins.documentation
    for rig in (zero, plain):
        run(rig.world, DAY)
    assert zero.record_log() == plain.record_log() and len(zero.record_log()) > 300


# ================================================================ above zero


def test_above_zero_a_lag_appears_at_the_rate_the_setting_says(late: Rig) -> None:
    changes = [delay for change, delay in late.delays if change != "create"]
    new = [delay for change, delay in late.delays if change == "create"]
    assert len(changes) > 1000
    assert all(delay == 0.0 for delay in new)  # what is new is in the record at once
    lagged = [d for d in changes if d > 0]
    assert abs(len(lagged) / len(changes) - 0.5) < 0.05  # the share the package sets
    assert 17 * 60 < median(lagged) < 23 * 60  # and the lag it sets: a median of twenty minutes


def test_what_is_written_late_is_still_what_was_true(late: Rig) -> None:
    """Delay only: nothing in the record was ever false when it was true in the world."""
    truth_states: dict[str, list[str]] = {}
    for entry in late.sink.entries:
        payload = entry.payload
        if entry.kind is EntryKind.TRUTH and payload.get("entityKind") == "place":
            after = payload.get("after")
            if after is not None:
                seen = truth_states.setdefault(after["id"], [])
                if not seen or seen[-1] != after["state"]:
                    seen.append(after["state"])
    record_states: dict[str, list[str]] = {}
    for entry in late.sink.entries:
        if entry.kind is EntryKind.RECORD and entry.payload["resourceType"] == "Location":
            resource = entry.payload["resource"]
            state = state_in(resource)
            if state is not None:
                seen = record_states.setdefault(resource["name"], [])
                if not seen or seen[-1] != state:
                    seen.append(state)
    assert record_states
    for place, states in record_states.items():
        # Every state the record went through is one the place went through, in the same order.
        remaining = iter(truth_states[place])
        assert all(any(state == s for s in remaining) for state in states), place


def test_the_record_can_be_seen_against_the_truth_on_the_observer_side(late: Rig) -> None:
    rig = Rig(FIXTURES, "fixture-late")
    found = None
    for step in range(1, 400):
        run(rig.world, step * 300.0)
        differences = [
            d
            for d in rig.documenter.divergence()
            if d["entityKind"] == "place" and "/room-" in d["entity"]
        ]
        if differences:
            found = differences[0]
            break
    assert found is not None, "the record never fell behind"
    assert rig.documenter.pending > 0
    place = rig.world.truth.require(Place, found["entity"])
    assert found["resource"] == f"Location/{place.id.replace('/', '-')}" and found["inRecord"]
    said = rig.documenter.says(place.id)
    assert said is not None
    # The board says one thing and the room is another.
    assert (said.get("state"), said.get("status")) != (place.state, place.status)
    assert set(found["differs"]) <= {"extension", "operationalStatus"}
    # Someone who works there knows what is true, whatever the board says.
    mover = next(p for p in rig.world.truth.all(Person) if "mover" in p.roles and p.on_shift)
    knows = rig.world.conversation_view(mover).knowledge[place.id]
    assert knows["state"] == place.state


def test_the_record_catches_up_when_the_world_goes_quiet(tmp_path: Path) -> None:
    rig = Rig(with_share(tmp_path, 1.0), "fixture-late")
    run(rig.world, 6 * HOUR)
    assert rig.documenter.pending > 0
    # Stop the door: nobody else arrives, and what is in hand finishes.
    rig.world.apply_change({"change": "scale_source", "source": "walk-in", "factor": 0.0})
    run(rig.world, 6 * HOUR + 3 * DAY)
    places = [d for d in rig.documenter.divergence() if d["entityKind"] in ("place", "equipment")]
    assert places == [] and rig.documenter.pending == 0


# ============================================================ the agent's side


def test_an_agent_cannot_tell_a_late_record_from_a_prompt_one(late: Rig) -> None:
    observable = [e for e in late.sink.entries if e.visibility.value == "observable"]
    assert observable and {e.kind for e in observable} == {EntryKind.RECORD}
    text = json.dumps([e.to_dict() for e in observable]).lower()
    for word in ("delay", "lag", "late", "stale", "pending", "divergence", "truth"):
        assert f'"{word}' not in text, word
    # Nothing of the truth is observable: every truth entry is internal.
    truth = [e for e in late.sink.entries if e.kind is EntryKind.TRUTH]
    assert truth and all(e.visibility.value == "internal" for e in truth)
    # A late write looks exactly like a prompt one: a room is the same resource with the same
    # fields whenever it was written.
    rooms = {
        tuple(sorted(e.payload["resource"]))
        for e in observable
        if e.payload["resourceType"] == "Location" and state_in(e.payload["resource"])
    }
    assert len(rooms) == 1


def test_the_truth_never_reaches_the_open_read_path_or_the_agents_observer(tmp_path: Path) -> None:
    host = EngineHost(record_backend=MemoryBackend())
    face = ControlFace(host, content_dir=FIXTURES)
    try:
        manifest = (FIXTURES / "runs" / "fixture.yaml").read_text()
        late_run = tmp_path / "content"
        shutil.copytree(FIXTURES, late_run)
        (late_run / "runs" / "late.yaml").write_text(
            manifest.replace("run: fixture", "run: late")
            .replace("{id: fixture-plain}", "{id: fixture-late}")
            .replace("disruptions: [fixture-rush]\n", "")
        )
        face = ControlFace(host, content_dir=late_run)
        created = face.handle("run_create", {"caller": OPERATOR, "manifest": "late", "seed": 3})
        assert created["status"] == "ok", created
        assert isinstance(host.world.plugins.documentation, WrittenLate)  # type: ignore[union-attr]
        observer = ObserverFace(host)
        seen = observer.handle("divergence", {"caller": OPERATOR})
        assert seen["status"] == "ok" and "differences" in seen and "writesToCome" in seen
        refused = observer.handle("divergence", {"caller": AGENT})
        assert refused["status"] == "error" and refused["code"] == "forbidden"
        events = face.query("events", {"since": 0, "limit": 100000})["events"]
        assert events and {e["visibility"] for e in events} == {"observable"}
    finally:
        if host.clock is not None:
            host.clock.stop()


# =============================================== acting on a record that is behind


def test_staff_who_go_by_the_board_pass_over_work_the_truth_would_allow(late: Rig) -> None:
    notes = [e for e in late.sink.entries if e.payload.get("event") == "passed_over_on_record"]
    assert notes, "nobody was ever misled by the record"
    note = notes[0]
    assert note.visibility.value == "internal"  # the log shows it; no agent does
    assert note.payload["record"] == "shows none free" and note.payload["truth"] == "one is free"
    # Either way round: work needing a clean room while the board still says dirty, or the
    # tidying of a dirty room while the board still says clean.
    assert {n.payload["needs"] for n in notes} <= {"room in state clean", "room in state dirty"}
    # The step did start in the end — later than the moment it could have.
    state = late.world.truth.require(StepState, note.payload["step"])
    if state.started is not None:
        assert state.started > note.sim_time
    waited = [
        late.world.truth.require(StepState, n.payload["step"]).started - n.sim_time
        for n in notes
        if late.world.truth.require(StepState, n.payload["step"]).started is not None
    ]
    assert waited and max(waited) > 5 * 60  # minutes lost to a board that was behind


def test_with_a_true_record_nobody_is_misled(tmp_path: Path) -> None:
    zero = Rig(with_share(tmp_path, 0.0), "fixture-late")
    run(zero.world, 2 * DAY)
    assert not [e for e in zero.sink.entries if e.payload.get("event") == "passed_over_on_record"]


def test_the_simple_staff_rules_do_not_consult_the_record(tmp_path: Path) -> None:
    """Ideal workers walk in and look. Only staff with human limits go by the board."""
    content = with_share(tmp_path, 1.0)
    package = content / "behaviours" / "fixture-late" / "package.yaml"
    package.write_text(package.read_text().replace("staff_rules: human_limits, ", ""))
    rig = Rig(content, "fixture-late", documentation=WrittenLate)
    run(rig.world, DAY)
    assert any(delay > 0 for _, delay in rig.delays)
    assert not [e for e in rig.sink.entries if e.payload.get("event") == "passed_over_on_record"]


# ================================================================== snapshots


def test_a_snapshot_holds_the_writes_still_to_come(late: Rig) -> None:
    rig = Rig(FIXTURES, "fixture-late")
    step = 0
    while rig.documenter.pending == 0:
        step += 1
        run(rig.world, step * 600.0)
    snapshot = rig.world.kernel.snapshot()
    assert snapshot["parts"]["record_writes"]
    assert any(e["kind"] == "record.write" for e in snapshot["events"])
