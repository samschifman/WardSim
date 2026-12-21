# SPDX-License-Identifier: Apache-2.0
"""What is so, what is recorded, and who knows it; work sent on and passed on (part 2.5, M5)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.testing import ListSink
from wardsim_record.templates import render
from wardsim_world.bench import bench, fixed, install_stop, run
from wardsim_world.harness import RunLog, gaps, occurrences, trial

from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import Case, Person, StepState

MIN, HOUR, DAY = 60.0, 3600.0, 86400.0


def share(name: str, value: float, keyed: dict[str, float] | None = None) -> dict[str, Any]:
    if keyed is not None:
        return {
            "name": name,
            "kind": "setting",
            "keyed_by": "how",
            "by_key": {k: {"value": v} for k, v in keyed.items()},
            "traces_to": [],
            "confidence": "Assumed",
        }
    return {
        "name": name,
        "kind": "setting",
        "value": {"dist": "fixed", "value": value, "unit": "share"},
        "traces_to": [],
        "confidence": "Assumed",
    }


def unit(
    *,
    facts: bool = True,
    write: bool = False,
    stay: bool = False,
    tell: list[str] | None = None,
    present: bool = False,
) -> dict[str, Any]:
    steps: list[dict[str, Any]] = [
        {"step": "see", "who": ["r1"], "how_long": "param:t", "point": "p1"}
    ]
    last = "see"
    if write:
        steps.append(
            {
                "step": "write",
                "who": ["r2"],
                "after": ["see"],
                "how_long": "param:write",
                "records": ["ready"],
            }
        )
    if stay:
        steps.append({"step": "stay", "after": ["see"], "how_long": "param:stay"})
        last = "stay"
    act: dict[str, Any] = {"step": "act", "who": ["r1"], "after": [last], "how_long": "param:t"}
    if facts:
        act["needs_known"] = {"ready": "r1"}
    steps.append(act)
    if tell:
        steps.append(
            {
                "step": "inform",
                "who": ["r2"],
                "after": ["see"],
                "tells": [{"fact": "ready", "to": tell}],
            }
        )
    definition: dict[str, Any] = {
        "offers": ["s1"],
        "roles": ["r1", "r2", "r3"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [{"chain": "c", "steps": steps}],
        "templates": {"ready-note": {"resourceType": "Observation", "status": "final"}},
    }
    if facts or tell:
        definition["facts"] = [
            {
                "fact": "ready",
                "becomes_true": "point:p1",
                "known_by_present": present,
                "documents_as": "ready-note",
            }
        ]
    return definition


def build(
    root: Path,
    seed: int,
    *,
    knowing: str = "default",
    behaviour: list[Any] | None = None,
    staff: dict[str, Any] | None = None,
    shifts: dict[str, Any] | None = None,
    per_day: float = 30,
    sink: ListSink | None = None,
    **kw: Any,
) -> Any:
    return bench(
        root,
        {"u": unit(**kw)},
        [
            {
                "id": "u1",
                "definition": "u",
                "staff": staff or {"r1": {"always": 2}, "r2": {"always": 1}, "r3": {"always": 1}},
            }
        ],
        [fixed("t", 5), fixed("write", 30), fixed("stay", 10 * 60)],
        behaviour=behaviour or [],
        shifts=shifts,
        per_day=per_day,
        seed=seed,
        sink=sink,
        plugins=default_registry().resolve({"knowing": knowing}),
    )


def runs(tmp_path: Path, seeds: range, until: float = DAY, **kw: Any) -> list[RunLog]:
    def make(root: Path, seed: int) -> tuple[Any, ListSink]:
        sink = ListSink()
        return build(root, seed, sink=sink, **kw), sink

    return trial(make, seeds=seeds, until=until, root=tmp_path)


def act_starts(log: RunLog) -> dict[str, float]:
    found = {}
    for entry in log.entries:
        after = entry.get("after") if entry.get("entityKind") == "step" else None
        if after and after["id"].endswith("/act") and after["status"] == "in_progress":
            found.setdefault(after["case"], entry["at"])
    return found


def test_a_fact_true_then_recorded_then_known_and_only_then_acted_on(tmp_path: Path) -> None:
    late = runs(
        tmp_path / "late",
        range(2),
        knowing="imperfect",
        write=True,
        behaviour=[fixed("fact-read-delay", 20, "setting")],
    )
    to_record = gaps(late, "fact_true", "fact_recorded")
    to_known = gaps(late, "fact_recorded", "came_to_know", end_where={"how": "read"})
    # Recorded by a step that takes half an hour, done when its one clerk is free.
    assert to_record and all(g >= 30 * MIN - 1 for g in to_record)
    # Read twenty minutes after someone who would do it next looks: never sooner.
    assert to_known and all(g >= 20 * MIN - 1 for g in to_known)
    assert sorted(to_known)[len(to_known) // 2] < 21 * MIN
    for log in late:
        known = {e["subject"]: e["at"] for e in log.events("came_to_know")}
        for case, at in act_starts(log).items():
            subject = "/".join(case.split("/")[1:4])
            assert at >= known[subject]  # acted on only by someone who knows
    # Recorded at once and read at once: no gaps, and the run goes as one without facts.
    at_once = runs(tmp_path / "once", range(2))
    assert set(gaps(at_once, "fact_true", "fact_recorded")) == {0.0}
    assert set(gaps(at_once, "fact_recorded", "came_to_know")) == {0.0}
    without = runs(tmp_path / "none", range(2), facts=False)
    for a, b in zip(at_once, without, strict=True):
        assert act_starts(a) == act_starts(b)


def test_handover_loses_facts_at_the_rate_set_and_they_are_found_again_later(
    tmp_path: Path,
) -> None:
    logs = runs(
        tmp_path,
        range(6),
        until=3 * DAY,
        knowing="imperfect",
        stay=True,
        present=True,
        staff={"r1": {"day": 1, "night": 1}, "r2": {"always": 1}, "r3": {"always": 1}},
        shifts={
            "always": {"start": "00:00", "end": "24:00"},
            "day": {"start": "08:00", "end": "20:00"},
            "night": {"start": "20:00", "end": "08:00"},
        },
        behaviour=[
            fixed("handover-per-patient", 1, "staff_time"),
            share("handover-pass-share", 0.0, {"handover": 0.6, "default": 1.0}),
            fixed("fact-record-delay", 16 * 60, "setting"),
        ],
    )
    passed = occurrences(logs, "passed_on", how="handover").total
    lost = occurrences(logs, "lost_at_handover", how="handover").total
    assert passed + lost > 100
    assert abs(passed / (passed + lost) - 0.6) < 0.08, (passed, lost)
    # A fact lost at handover is found again only once the record shows it.
    found_again = 0
    for log in logs:
        for entry in log.events("lost_at_handover"):
            later = [
                e
                for e in log.events(
                    "came_to_know", subject=entry["subject"], person=entry["person"]
                )
                if e["at"] > entry["at"]
            ]
            if later:
                assert later[0]["how"] in ("read", "handover", "present")
                found_again += 1
    assert found_again > 0


def test_a_step_taken_over_part_way_passes_on_what_the_first_knew_by_the_setting(
    tmp_path: Path,
) -> None:
    def taken_over(root: Path, share_mid: float) -> Any:
        world = build(
            root,
            1,
            knowing="imperfect",
            present=True,
            per_day=0,
            behaviour=[
                share("handover-pass-share", 0.0, {"mid_task": share_mid, "default": 1.0}),
                share("fact-record-share", 0.0),  # never written: only those told know
            ],
        )
        install_stop(world)
        subject = world.admit("door", 0)
        case = f"case/{subject}/1"
        run(world, 7 * MIN)  # seen, and the act begun by whoever saw
        act = world.truth.require(StepState, f"{case}/act")
        first = act.workers[0]
        # The first stops part-way and will not take it up again: someone else must.
        world._set(act, declined_by=(first,))
        assert world.interrupt(act.id)
        run(world, HOUR)
        return world.truth.require(StepState, f"{case}/act"), first

    act, first = taken_over(tmp_path / "pass", 1.0)
    assert act.status == "done" and first not in act.workers
    act, _ = taken_over(tmp_path / "lose", 0.0)
    assert act.status != "done"  # the other does not know, and waits


def test_work_sent_to_two_is_acted_on_less_often_than_work_sent_to_one(tmp_path: Path) -> None:
    behaviour = [share("shared-act-share", 0.5)]

    def told_share(logs: list[RunLog]) -> float:
        sent = occurrences(logs, "sent").total
        told = occurrences(logs, "came_to_know", how="told").total
        return told / sent

    one = runs(
        tmp_path / "one",
        range(3),
        knowing="imperfect",
        facts=False,
        tell=["r1"],
        behaviour=behaviour,
    )
    two = runs(
        tmp_path / "two",
        range(3),
        knowing="imperfect",
        facts=False,
        tell=["r1", "r3"],
        behaviour=behaviour,
    )
    assert told_share(one) == 1.0
    assert abs(told_share(two) - 0.5) < 0.12, told_share(two)
    assert (
        occurrences(two, "not_acted").occurred and occurrences(two, "sent", recipients=2).occurred
    )


def test_the_record_holds_the_fact_once_recorded_and_nothing_of_who_knows(tmp_path: Path) -> None:
    logs = runs(
        tmp_path,
        range(1),
        knowing="imperfect",
        write=True,
        behaviour=[fixed("fact-read-delay", 20, "setting")],
    )
    log = logs[0]
    recorded = {e["subject"]: e["at"] for e in log.events("fact_recorded")}
    written = log.events("documents", template="ready-note")
    assert written and len(written) == len(recorded)
    for entry in written:
        assert entry["at"] == recorded[entry["subject"]]
    # Nothing written to the record says who knows: only the world's log does.
    assert not any("know" in str(e.get("template", "")) for e in log.events("documents"))


START = datetime(2027, 3, 1, tzinfo=UTC)


def documented(world: Any) -> RecordView:
    view = RecordView()
    Documenter(world, view, lambda s: START + timedelta(seconds=s))
    return view


def setting(name: str, value: float, kind: str = "setting") -> dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": value},
        "traces_to": [],
        "confidence": "Assumed",
    }


def test_a_template_is_given_the_details_the_world_writes_it_with(tmp_path: Path) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "see",
                        "who": ["r1"],
                        "how_long": "param:t",
                        "intends": [{"intention": "later", "documents_as": "item"}],
                    }
                ],
            }
        ],
        "templates": {
            "item": {
                "resource": "Task",
                "id": "intention-{intention}",
                "body": {"status": "requested", "for": {"reference": "Patient/{subject}"}},
            }
        },
    }
    world = bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 2}}}],
        [fixed("t", 5)],
    )
    install_stop(world)
    view = documented(world)
    for n in range(3):
        world.admit("door", n)
    run(world, HOUR)
    tasks = view.all("Task")
    assert len(tasks) == 3  # one each, not one written over three times
    assert len({t["id"] for t in tasks}) == 3
    assert all(t["id"].startswith("intention-intention-p-door-") for t in tasks)


def test_a_filled_in_id_is_never_longer_than_fhir_allows() -> None:
    long_case = "case-" + "x" * 60
    [(resource, _)] = render(
        {"resource": "Encounter", "id": "response-{case}"}, {"case": long_case}
    )
    assert len(resource["id"]) <= 64
    # Two long ids stay apart.
    [(other, _)] = render(
        {"resource": "Encounter", "id": "response-{case}"}, {"case": long_case + "y"}
    )
    assert other["id"] != resource["id"] and len(other["id"]) <= 64


def caseload_ward(tmp_path: Path, sink: ListSink) -> Any:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "places": [{"kind": "nook"}],
        "caseload": [{"role": "r1", "limit": "param:limit", "places": ["nook"]}],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {
                        "step": "admit",
                        "who": ["r1"],
                        "where": "nook",
                        "how_long": "param:t",
                        "holds": {"acquire": ["place:nook"]},
                    },
                    {"step": "stay", "after": ["admit"], "how_long": "param:hour", "point": "p1"},
                    {
                        "step": "leave",
                        "who": ["r1"],
                        "after": ["stay"],
                        "how_long": "param:t",
                        "needs_known": {"f": "r1"},
                        "holds": {"release": ["place:nook"]},
                    },
                ],
            }
        ],
        "facts": [{"fact": "f", "becomes_true": "point:p1", "known_by_present": False}],
    }
    return bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "places": {"nook": 2}, "staff": {"r1": {"always": 2}}}],
        [
            fixed("t", 5),
            fixed("hour", 60),
            {
                "name": "limit",
                "kind": "staffing_limit",
                "value": {"dist": "fixed", "value": 1},
                "traces_to": [],
                "confidence": "Assumed",
            },
        ],
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
        sink=sink,
    )


def test_a_recorded_fact_known_to_someone_who_may_not_act_is_read_by_who_may(
    tmp_path: Path,
) -> None:
    sink = ListSink()
    world = caseload_ward(tmp_path, sink)
    install_stop(world)
    subject = world.admit("door", 0)
    run(world, 30 * MIN)
    case = world.truth.require(Case, f"case/{subject}/1")
    carer = case.carers["r1"]
    other = next(p for p in world.truth.all(Person) if p.id != carer)
    # The nurse who is not responsible for the patient knows already; the one who is does not.
    world._set(other, knows=(f"{subject}|f",))
    run(world, 3 * HOUR)
    leave = world.truth.require(StepState, f"case/{subject}/1/leave")
    # Recorded at once when it became true at 65 minutes; read by the patient's nurse in 15.
    assert leave.started is not None and abs(leave.started - (65 + 15) * MIN) < 1, leave.started
    assert carer in leave.workers


def test_a_reference_to_a_shortened_id_is_shortened_the_same_way() -> None:
    long_case = "case-" + "x" * 70
    template = [
        {"resource": "Encounter", "id": "{case}", "body": {"status": "finished"}},
        {
            "resource": "Procedure",
            "id": "op-{case}",
            "body": {
                "encounter": {"reference": "Encounter/{case}"},
                "subject": {"reference": "Patient/short"},
            },
        },
    ]
    (encounter, _), (procedure, _) = render(template, {"case": long_case})
    assert len(encounter["id"]) <= 64 and len(procedure["id"]) <= 64
    assert procedure["encounter"]["reference"] == f"Encounter/{encounter['id']}"
    assert procedure["subject"]["reference"] == "Patient/short"


def test_a_step_needing_two_facts_is_not_held_by_two_people_knowing_one_each(
    tmp_path: Path,
) -> None:
    unit = {
        "offers": ["s1"],
        "roles": ["r1"],
        "demand": [{"source": "arrival", "service": "s1", "chain": "c"}],
        "chains": [
            {
                "chain": "c",
                "steps": [
                    {"step": "find", "how_long": "param:five", "point": "p1"},
                    {
                        "step": "go",
                        "who": ["r1"],
                        "after": ["find"],
                        "how_long": "param:five",
                        "needs_known": {"a": "r1", "b": "r1"},
                    },
                ],
            }
        ],
        "facts": [
            {"fact": "a", "becomes_true": "point:p1", "known_by_present": False},
            {"fact": "b", "becomes_true": "point:p1", "known_by_present": False},
        ],
    }
    world = bench(
        tmp_path,
        {"u": unit},
        [{"id": "u1", "definition": "u", "staff": {"r1": {"always": 2}}}],
        [fixed("five", 5)],
        behaviour=[fixed("fact-read-delay", 15, "setting")],
        plugins=default_registry().resolve({"knowing": "imperfect"}),
    )
    install_stop(world)
    subject = world.admit("door", 0)
    one, two = sorted(world.truth.all(Person), key=lambda p: p.id)
    world._set(one, knows=(f"{subject}|a",))
    world._set(two, knows=(f"{subject}|b",))
    run(world, DAY)
    go = world.truth.require(StepState, f"case/{subject}/1/go")
    # Recorded at once at five minutes; whoever does it reads what they lack, fifteen minutes on.
    assert go.started is not None and abs(go.started - 20 * MIN) < 1, go.started


def test_units_told_of_a_fact_are_dispatched_in_one_order_whatever_the_hash_seed() -> None:
    """Regression (CHANGES_NEEDED 33.15): after a fact was learnt or recorded, its units were
    dispatched in a set's order, which follows the process's string-hash seed; where two units
    had work at that instant, who started first, and so the simulation digest, changed from one
    execution of a seed to the next. Units whose set order here is not sorted are chosen, so the
    test fails if the loop follows the set."""
    from itertools import combinations
    from types import SimpleNamespace

    from wardsim_world.knowing import Knowledge

    names = [f"unit-{c}" for c in "abcdefghijklmnop"]
    units = next(
        list(trio)
        for trio in combinations(names, 3)
        if list({*trio[:2], trio[2]}) != sorted(trio) and list(set(trio[:2])) != sorted(trio[:2])
    )
    dispatched: list[str] = []
    person = SimpleNamespace(id="p1", knows=(), reading=(), unit=units[2])
    patient = SimpleNamespace(id="s1", facts={"f": {"true": 0.0}})
    world = SimpleNamespace(
        truth=SimpleNamespace(get=lambda kind, key: {"p1": person, "s1": patient}.get(key)),
        _set=lambda thing, **fields: [setattr(thing, k, v) for k, v in fields.items()],
        note=lambda *a, **k: None,
        _dispatch=dispatched.append,
        clock=SimpleNamespace(now=1.0),
    )
    knowing = Knowledge.__new__(Knowledge)
    knowing.world = world  # type: ignore[assignment]
    knowing.templates, knowing.facts = {}, {}
    knowing._units_of = lambda subject: set(units[:2])  # type: ignore[method-assign]
    knowing.learn("p1", "s1", "f", "told")
    assert dispatched == sorted(units)
    dispatched.clear()
    knowing.record("s1", "f", by="", case=None)
    assert dispatched == sorted(units[:2])
