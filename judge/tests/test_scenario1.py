# SPDX-License-Identifier: Apache-2.0
"""Part 5, H96: scenario 1's measures agree with a hand count on a small log written by hand; a
comparison lists the cases that differ; a measure that cannot be computed says so."""

from __future__ import annotations

from typing import Any

from wardsim_judge.scenario1 import differing_cases, load_scenario, measure, report

HOUR = 3600.0
SCENARIO = load_scenario()
ON = ("clinical",)


def note(t: float, event: str, **detail: Any) -> dict[str, Any]:
    return {"simTime": t, "kind": "truth", "payload": {"event": event, **detail}}


def change(t: float, kind: str, entity: str, **after: Any) -> dict[str, Any]:
    return {
        "simTime": t,
        "kind": "truth",
        "payload": {
            "change": "create" if kind != "step" else "update",
            "entityKind": kind,
            "entityId": entity,
            "after": after,
        },
    }


def log(*, late: bool) -> list[dict[str, Any]]:
    """Three patients admitted. A is serious from hour 1, first scores 5 at hour 2; B has a raise
    that settles; C is serious and needs intensive care. The team is called for A (in time, or
    late) and for B (needlessly), and is asked to look at B once."""
    respond = 6 * HOUR if late else 2.5 * HOUR
    out = [
        *(note(0.0, "point", point="admitted-to-ward", subject=s) for s in ("A", "B", "C")),
        note(1 * HOUR, "episode_began", subject="A", episode="breathing-fails"),
        note(1 * HOUR, "episode_began", subject="B", episode="settles"),
        note(1.5 * HOUR, "episode_began", subject="C", episode="sudden-collapse"),
        note(1.5 * HOUR, "measured", subject="A", score=3, why="due"),
        note(2 * HOUR, "measured", subject="A", score=5, why="due"),
        note(2 * HOUR, "measured", subject="B", score=6, why="due"),
        note(2.1 * HOUR, "measured", subject="B", score=6, why="asked"),
        change(
            2.2 * HOUR,
            "request",
            "request/A/1",
            service="rapid-response",
            subject="A",
            from_unit="w1",
        ),
        change(
            2.2 * HOUR,
            "request",
            "request/B/1",
            service="rapid-response",
            subject="B",
            from_unit=None,
        ),
        change(2.2 * HOUR, "case", "case/A/9", request="request/A/1"),
        change(2.3 * HOUR, "step", "case/A/9/attend", case="case/A/9", status="in_progress"),
        change(2.8 * HOUR, "step", "case/A/9/attend", case="case/A/9", status="done"),
        note(respond, "effect", subject="A", episode="breathing-fails", how="end"),
        note(2.0 * HOUR, "unplanned_critical_care", subject="C"),
        note(2.5 * HOUR, "came_to_harm_assumed", subject="C"),
    ]
    if late:
        out.append(note(7 * HOUR, "unplanned_critical_care", subject="A"))
    return sorted(out, key=lambda e: e["simTime"])


def by_name(measured: list[Any]) -> dict[str, Any]:
    return {m.name: m for m in measured}


def test_each_measure_agrees_with_a_hand_count() -> None:
    m = by_name(measure(log(late=False), SCENARIO, mechanisms=ON))
    assert m["ward-admissions"].value == 3
    assert m["serious-episodes"].value == 2 * 1000 / 3  # A and C; B's settles
    assert m["sign-to-response"].value == 0.5  # A: first 5 at 2 h, response at 2.5 h
    assert [c.subject for c in m["sign-to-response"].cases] == ["A"]  # C had no sign
    assert m["unplanned-critical-care"].value == 1000 / 3
    assert [(c.subject, c.at) for c in m["unplanned-critical-care"].cases] == [("C", 2 * HOUR)]
    assert m["harm-assumed"].assumed and m["harm-assumed"].value == 1000 / 3
    assert m["team-calls"].value == 2 * 1000 / 3
    assert m["team-calls-needless"].value == 0.5
    assert [c.subject for c in m["team-calls-needless"].cases] == ["B"]
    assert abs(m["team-busy"].value - 0.5) < 1e-9
    assert m["looks-asked"].value == 1 and m["looks-asked"].cases[0].subject == "B"


def test_a_comparison_lists_the_cases_that_differ_between_the_arms() -> None:
    timely = measure(log(late=False), SCENARIO, mechanisms=ON)
    late = measure(log(late=True), SCENARIO, mechanisms=ON)
    differ = differing_cases(timely, late)
    assert differ["unplanned-critical-care"]["only_in_test"][0]["subject"] == "A"
    assert differ["unplanned-critical-care"]["only_in_baseline"] == []
    assert by_name(late)["sign-to-response"].value == 4.0


def test_the_report_says_which_figures_rest_on_assumed_harm_and_that_nothing_is_reviewed() -> None:
    text = report({"baseline": measure(log(late=True), SCENARIO, mechanisms=ON)}, SCENARIO)
    assert "(assumed)" in text.split("harm-assumed")[1].split("\n")[0]
    assert "not clinically reviewed" in text and "decision 419" in text


def test_a_measure_that_cannot_be_computed_is_reported_missing_never_left_out() -> None:
    off = measure(log(late=False), SCENARIO, mechanisms=())
    assert len(off) == 10 and all(m.status == "missing" and m.reason for m in off)
    no_calls = [e for e in log(late=False) if e["payload"].get("entityKind") != "request"]
    m = by_name(measure(no_calls, SCENARIO, mechanisms=ON))
    assert m["team-calls-needless"].status == "missing" and m["team-calls"].value == 0
