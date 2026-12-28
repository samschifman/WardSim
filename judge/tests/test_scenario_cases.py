# SPDX-License-Identifier: Apache-2.0
"""What a scenario's cases say (part 6, H100): when the trouble began, what the record then held,
what was asked and by whom, what a request's taker was doing while it waited, how it ended. None
of it changes a measure, and a scenario is a module the judge finds by its name."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from wardsim_contracts.scenario_judgement import ScenarioCase, ScenarioJudgement

from wardsim_judge import scenarios
from wardsim_judge.scenario_judging import described, judge_scenario
from wardsim_judge.scenarios.scenario_1 import Scenario, load_scenario, measure


def _sibling(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(
        f"judge_cases_{name}", Path(__file__).with_name(f"{name}.py")
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_hand = _sibling("test_scenario1")
_sets = _sibling("test_scenario_judgement")
note, change = _hand.note, _hand.change
HOUR = 3600.0
EPOCH = datetime(2027, 3, 1, tzinfo=UTC).timestamp()
ROOT = Path(__file__).resolve().parents[2]
BEFORE = Path(__file__).parent / "fixtures" / "scenario-1-by-0.10.2.json"


def score(t: float, who: str, value: int, n: int, taken: float | None = None) -> dict[str, Any]:
    """A score in the record at ``t`` (taken then, unless said)."""
    when = datetime.fromtimestamp(EPOCH + (t if taken is None else taken), UTC)
    return {
        "simTime": t,
        "kind": "record",
        "payload": {
            "resource": {
                "resourceType": "Observation",
                "id": f"score-{n}",
                "code": {"coding": [{"code": "115635-5"}]},
                "subject": {"reference": f"Patient/{who.replace('/', '-')}"},
                "effectiveDateTime": when.isoformat(),
                "valueInteger": value,
            }
        },
    }


def write(t: float, seq: int, who: str, task: str) -> dict[str, Any]:
    """An attached system's write of a Task."""
    return {
        "simTime": t,
        "seq": seq,
        "kind": "agent_request",
        "actor": who,
        "payload": {"kind": "write", "changes": [{"type": "Task", "id": task, "before": None}]},
    }


def work(
    request: str, who: str, service: str, step: str, taker: str, *, opened: float,
    began: float, done: float, origin: str | None = None, cause: int | None = None,
) -> list[dict[str, Any]]:  # fmt: skip
    """A request, its case, and its one step from ready to done."""
    case = request.replace("request", "case")
    asked = change(opened, "request", request, service=service, subject=who, opened=opened,
                   origin=origin, from_unit=None if origin else "w1")  # fmt: skip
    asked["cause"] = cause
    common = {"case": case, "name": step, "ready_since": opened}
    return [
        asked,
        change(opened, "case", case, request=request, subject=who),
        change(opened, "step", f"{case}/{step}", status="ready", **common),
        change(
            began,
            "step",
            f"{case}/{step}",
            status="in_progress",
            started=began,
            workers=[taker],
            **common,
        ),  # fmt: skip
        change(
            done,
            "step",
            f"{case}/{step}",
            status="done",
            started=began,
            finished=done,
            workers=[taker],
            **common,
        ),  # fmt: skip
    ]


def story() -> list[dict[str, Any]]:
    """``p/1`` worsens at hour 1; the record's score rises at hour 2 and reaches 5 at hour 3. An
    attached watcher calls the team at 3.1 h; its nurse is with ``p/2``, for whom an attached
    watcher had called too and nothing was wrong, and comes at 3.5 h."""
    team, by = "team/nurse-1", "sys:watcher"
    return sorted(
        [
            *(note(0.0, "point", point="admitted-to-ward", subject=s) for s in ("p/1", "p/2")),
            score(0.5 * HOUR, "p/1", 1, 1),
            note(1 * HOUR, "episode_began", subject="p/1", episode="breathing-fails"),
            score(2 * HOUR, "p/1", 3, 2),
            write(2.9 * HOUR, 70, by, "t2"),
            *work("request/p/2/1", "p/2", "rapid-response", "attend", team, opened=2.9 * HOUR,
                  began=3 * HOUR, done=3.5 * HOUR, origin="Task/t2", cause=70),
            score(3 * HOUR, "p/1", 5, 3),
            write(3.1 * HOUR, 80, by, "t1"),
            *work("request/p/1/1", "p/1", "rapid-response", "attend", team, opened=3.1 * HOUR,
                  began=3.5 * HOUR, done=4 * HOUR, origin="Task/t1", cause=80),
            note(4 * HOUR, "effect", subject="p/1", episode="breathing-fails", how="end"),
        ],
        key=lambda e: e["simTime"],
    )  # fmt: skip


def measured(entries: list[dict[str, Any]], **window: Any) -> dict[str, Any]:
    found = measure(entries, load_scenario(), mechanisms=("clinical",), epoch=EPOCH, **window)
    return {m.name: m for m in found}


def test_a_case_says_when_trouble_began_what_the_record_held_who_acted_and_how_it_ended() -> None:
    (case,) = measured(story())["serious-episodes"].cases
    assert (case.trouble_began.at, case.trouble_began.kind) == (1 * HOUR, "breathing-fails")
    assert [(m.at, m.kind, m.reference) for m in case.record_held] == [
        (2 * HOUR, "score-rose", "Observation/score-2"),
        (3 * HOUR, "score-at-sign", "Observation/score-3"),
    ]
    (act,) = case.acts
    assert (act.asked_by.kind, act.asked_by.identity) == ("attached", "sys:watcher")
    assert (act.at, act.started, act.finished) == (3.1 * HOUR, 3.5 * HOUR, 4 * HOUR)
    assert act.outcome == "ended 'breathing-fails'"
    assert (case.ended.at, case.ended.kind) == (4 * HOUR, "turned-back")


def test_a_needless_act_is_a_case_with_no_trouble_named_in_the_same_way() -> None:
    (case,) = measured(story())["team-calls-needless"].cases
    assert case.subject == "p/2" and case.trouble_began is None and case.record_held == ()
    (act,) = case.acts
    assert act.asked_by.identity == "sys:watcher" and "nothing in progress" in act.outcome
    assert (case.ended.at, case.ended.kind) == (3.5 * HOUR, "done")


def test_a_request_that_waited_says_what_its_taker_was_doing_and_who_had_asked_for_that() -> None:
    (case,) = measured(story())["serious-episodes"].cases
    (busy,) = case.acts[0].meanwhile
    assert (busy.what, busy.subject, busy.finished) == ("attend", "p/2", 3.5 * HOUR)
    assert busy.asked_by.identity == "sys:watcher"


def test_work_the_hospital_asks_for_itself_is_the_hospitals() -> None:
    own = [
        note(0.0, "point", point="admitted-to-ward", subject="p/1"),
        *work("request/p/1/1", "p/1", "rapid-response", "attend", "team/nurse-1",
              opened=1 * HOUR, began=1 * HOUR, done=2 * HOUR),
    ]  # fmt: skip
    (case,) = measured(own)["team-calls"].cases
    assert case.acts[0].asked_by.kind == "hospital" and case.acts[0].asked_by.identity is None
    assert case.acts[0].meanwhile == ()  # it did not wait


def test_a_writer_is_known_by_the_writes_cause_where_a_request_names_no_origin() -> None:
    entries = [
        note(0.0, "point", point="admitted-to-ward", subject="p/1"),
        write(1 * HOUR, 9, "sys:caller", "t"),
        *work("request/p/1/1", "p/1", "rapid-response", "attend", "n", opened=1 * HOUR,
              began=1 * HOUR, done=2 * HOUR, cause=9),
    ]  # fmt: skip
    (case,) = measured(entries)["team-calls"].cases
    assert case.acts[0].asked_by.identity == "sys:caller"


def two_steps(second: str) -> list[dict[str, Any]]:
    """A call answered by a case of two steps: the first is done at 2 h, when the second becomes
    ready. Then the second is left ``ready``, ``cancelled`` at 3 h, or ``done`` from 3 h to 4 h."""
    who, case = "p/1", "case/p/1/1"
    entries = [
        note(0.0, "point", point="admitted-to-ward", subject=who),
        *work("request/p/1/1", who, "rapid-response", "attend", "n", opened=1 * HOUR,
              began=1 * HOUR, done=2 * HOUR),
    ]  # fmt: skip
    common = {"case": case, "name": "hand-over"}

    def step(t: float, status: str, **more: Any) -> dict[str, Any]:
        return change(t, "step", f"{case}/hand-over", status=status, **common, **more)

    # Every step of a case is in the log from the start, waiting.
    entries.insert(3, step(1 * HOUR, "waiting"))
    entries.append(step(2 * HOUR, "ready", ready_since=2 * HOUR))
    if second == "cancelled":
        entries.append(step(3 * HOUR, "cancelled", ready_since=2 * HOUR))
    elif second == "done":
        began = {"ready_since": 2 * HOUR, "started": 3 * HOUR, "workers": ["n"]}
        entries.append(step(3 * HOUR, "in_progress", **began))
        entries.append(step(4 * HOUR, "done", finished=4 * HOUR, **began))
    entries.append(note(5 * HOUR, "point", point="elsewhere", subject="p/2"))  # the log goes on
    return entries


@pytest.mark.parametrize(
    ("second", "finished", "ended"),
    [
        ("ready", None, (5 * HOUR, "open")),
        ("cancelled", 2 * HOUR, (2 * HOUR, "done")),  # never begun: it holds nothing open
        ("done", 4 * HOUR, (4 * HOUR, "done")),
    ],
)
def test_an_act_is_finished_when_no_step_of_it_is_left_to_do(
    second: str, finished: float | None, ended: tuple[float, str]
) -> None:
    (case,) = measured(two_steps(second))["team-calls"].cases
    (act,) = case.acts
    assert (act.started, act.finished) == (1 * HOUR, finished)
    assert (case.ended.at, case.ended.kind) == ended
    assert (act.outcome == "under way at the end of the run") == (finished is None)


@pytest.mark.parametrize("field", ["response_service", "request_service"])
def test_a_scenarios_data_must_say_what_each_service_it_measures_is(field: str) -> None:
    data = load_scenario().model_dump()
    del data["acts"][data[field]]
    with pytest.raises(ValidationError, match=rf"acts.*{field}"):
        Scenario.model_validate(data)


def test_what_the_record_already_held_as_the_period_opened_keeps_its_own_time() -> None:
    """The log gives the whole record as the measured period opens; a score taken before that is
    not a sign seen at the opening."""
    entries = [
        _hand.opening_patient("p/1", 8 * HOUR, "breathing-fails"),
        note(5 * HOUR, "point", point="admitted-to-ward", subject="p/1"),
        score(10 * HOUR, "p/1", 6, 1, taken=9 * HOUR),
        *_hand.to_critical_care(11 * HOUR, 12 * HOUR, "p/1"),
    ]
    entries[0]["payload"]["after"]["id"] = "p/1"
    (case,) = measured(entries, window=(10 * HOUR, None))["unplanned-critical-care"].cases
    assert case.record_held[0].at == 9 * HOUR
    assert (case.ended.at, case.ended.kind) == (12 * HOUR, "critical-care")


# ------------------------------------------------------------------ the contract, before and after


def as_before(judgement: dict[str, Any]) -> dict[str, Any]:
    """The measures with a case's four 0.10.2 fields only."""

    def old(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{k: c[k] for k in ("subject", "at", "detail", "repeat")} for c in cases]

    out = {}
    for m in judgement["measures"]:
        cases = {side: {s: old(c) for s, c in by.items()} for side, by in m["cases"].items()}
        differing = {s: {k: old(v) for k, v in d.items()} for s, d in m["differing"].items()}
        out[m["name"]] = {**m, "cases": cases, "differing": differing}
    return out


def test_every_measure_is_what_the_0_10_2_judge_made_of_the_same_runs(tmp_path: Path) -> None:
    """``BEFORE`` was written by the judge at the tag v0.10.2 from these same two run sets."""
    log = _hand.log
    late = _sets.run_set(tmp_path, "late", {s: [log(late=True)] for s in (1, 2)})
    soon = _sets.run_set(tmp_path, "soon", {s: [log(late=False)] for s in (1, 2)}, attached=True)
    now = judge_scenario("scenario-1", late, soon).model_dump(mode="json", by_alias=True)
    assert as_before(now) == as_before(json.loads(BEFORE.read_text()))


def test_a_judgement_written_before_cases_had_their_story_still_loads() -> None:
    before = ScenarioJudgement.model_validate_json(BEFORE.read_text())
    assert before.judge.version == "0.10.2"
    cases = [c for m in before.measures for by in m.cases.values() for s in by.values() for c in s]
    assert cases and all(c.trouble_began is None and c.acts == () for c in cases)


# ----------------------------------------------------------------------- a scenario is a module


MODULE = """
from wardsim_judge.scenarios import Case, Measured, ScenarioData

DESCRIPTIONS = {"entries": "Entries in the log"}
ASSUMED = frozenset()

def load_scenario():
    return ScenarioData(name="invented", description="An invented question",
                        measures={"entries": {"unit": "count", "worse": "neither"}})

def measure_bundle(bundle, scenario):
    n = sum(1 for _ in bundle.log())
    return [Measured("entries", DESCRIPTIONS["entries"], n, "count", [Case("p/1", 0.0)])]
"""


def test_a_second_scenario_is_a_module_and_nothing_else_names_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "modules").mkdir()
    (tmp_path / "modules" / "scenario_invented.py").write_text(MODULE)
    monkeypatch.setattr(scenarios, "__path__", [*scenarios.__path__, str(tmp_path / "modules")])
    try:
        assert {"invented", "scenario-1"} <= {s.name for s in described()}
        one = _sets.run_set(tmp_path, "one", {1: [story()]})
        (m,) = judge_scenario("invented", one).measures
        assert m.by_seed == {"1": len(story())} and m.cases["run"]["1"][0].subject == "p/1"
    finally:
        sys.modules.pop("wardsim_judge.scenarios.scenario_invented", None)


# -------------------------------------------------------------------------------- the guide


def test_the_guides_example_case_is_what_the_judge_writes() -> None:
    text = (ROOT / "docs" / "guides" / "JUDGE.md").read_text()
    found = re.search(r"<!-- example: scenario-case -->\n```json\n(.*?)```", text, re.DOTALL)
    assert found is not None
    (case,) = measured(story())["serious-episodes"].cases
    assert ScenarioCase.model_validate_json(found.group(1)) == ScenarioCase(
        subject=case.subject, at=case.at, detail=case.detail, trouble_began=case.trouble_began,
        record_held=case.record_held, acts=case.acts, ended=case.ended,
    )  # fmt: skip


if __name__ == "__main__":  # the guide's example, written again
    (example,) = measured(story())["serious-episodes"].cases
    said = {k: getattr(example, k) for k in ("subject", "at", "detail", "trouble_began",
                                             "record_held", "acts", "ended")}  # fmt: skip
    print(ScenarioCase(**said).model_dump_json(by_alias=True, indent=2, exclude_none=True))
