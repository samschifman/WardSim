# SPDX-License-Identifier: Apache-2.0
"""Part 5, H96: scenario 1's measures agree with a hand count on a small log written by hand; a
comparison lists the cases that differ; a measure that cannot be computed says so."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from wardsim_judge.scenarios.scenario_1 import differing_cases, load_scenario, measure, report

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


def to_critical_care(need: float, admitted: float | None, who: str) -> list[dict[str, Any]]:
    """The need noted, the move asked for, and — if it came — the admission there."""
    out = [
        note(need, "unplanned_critical_care", subject=who),
        change(need, "request", f"request/{who}/icu", service="critical-care-stay", subject=who),
        change(need, "case", f"case/{who}/icu", request=f"request/{who}/icu"),
    ]
    if admitted is not None:
        out.append(
            note(
                admitted,
                "point",
                point="admitted-to-critical-care",
                subject=who,
                case=f"case/{who}/icu",
            )
        )
    return out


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
        *to_critical_care(2.0 * HOUR, 2.4 * HOUR, "C"),
        note(2.0 * HOUR, "came_to_harm_assumed", subject="C"),
    ]
    if late:
        out += to_critical_care(7 * HOUR, 7.5 * HOUR, "A")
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
    assert len(off) == 11 and all(m.status == "missing" and m.reason for m in off)
    no_calls = [e for e in log(late=False) if e["payload"].get("entityKind") != "request"]
    m = by_name(measure(no_calls, SCENARIO, mechanisms=ON))
    assert m["team-calls-needless"].status == "missing" and m["team-calls"].value == 0


# ---------------------------------------------------- regressions from the review of part 5


def opening_patient(who: str, onset: float, kind: str) -> dict[str, Any]:
    return {
        "simTime": 10 * HOUR,
        "kind": "truth",
        "actor": "opening",
        "payload": {
            "change": "create",
            "entityKind": "patient",
            "entityId": who,
            "after": {"id": who, "clinical": {"episodes": [{"kind": kind, "onset": onset}]}},
        },
    }


def test_a_need_for_intensive_care_counts_as_a_move_only_once_the_patient_is_admitted() -> None:
    entries = [
        note(0.0, "point", point="admitted-to-ward", subject="A"),
        note(0.0, "point", point="admitted-to-ward", subject="B"),
        *to_critical_care(1 * HOUR, 1.5 * HOUR, "A"),
        *to_critical_care(2 * HOUR, None, "B"),  # no bed by the end of the run
    ]
    m = by_name(measure(sorted(entries, key=lambda e: e["simTime"]), SCENARIO, mechanisms=ON))
    assert [(c.subject, c.at) for c in m["unplanned-critical-care"].cases] == [("A", HOUR)]
    assert [c.subject for c in m["critical-care-needed"].cases] == ["A", "B"]


def test_an_episode_begun_in_warm_up_is_read_from_the_opening_state() -> None:
    """A call for a patient whose serious episode began before the measured period is not
    needless, and their sign is matched to that episode."""
    entries = [
        opening_patient("A", 8 * HOUR, "breathing-fails"),
        note(11 * HOUR, "point", point="admitted-to-ward", subject="A"),
        note(12 * HOUR, "measured", subject="A", score=6, why="due"),
        change(12 * HOUR, "request", "request/A/1", service="rapid-response", subject="A"),
        note(13 * HOUR, "effect", subject="A"),
    ]
    m = by_name(measure(entries, SCENARIO, (10 * HOUR, None), mechanisms=ON))
    assert m["team-calls-needless"].value == 0
    assert m["sign-to-response"].value == 1.0
    assert m["serious-episodes"].value == 0  # begun before the period: not counted as begun in it


def test_a_response_before_the_sign_does_not_drop_the_patient_from_the_timing() -> None:
    entries = [
        note(0.0, "point", point="admitted-to-ward", subject="A"),
        note(0.0, "point", point="admitted-to-ward", subject="B"),
        note(1 * HOUR, "episode_began", subject="A", episode="breathing-fails"),
        note(1 * HOUR, "episode_began", subject="B", episode="breathing-fails"),
        note(1.5 * HOUR, "effect", subject="A"),
        note(1.5 * HOUR, "effect", subject="B"),
        note(2 * HOUR, "measured", subject="A", score=5, why="due"),
        note(2 * HOUR, "measured", subject="B", score=5, why="due"),
        note(3 * HOUR, "effect", subject="A"),
    ]
    m = by_name(measure(entries, SCENARIO, mechanisms=ON))["sign-to-response"]
    assert m.value == 1.0  # A: timed from the sign to the response after it
    details = {c.subject: c.detail for c in m.cases}
    assert "before the sign too" in details["A"]
    assert details["B"] == "responded before the sign; none after"


def test_the_treatment_a_stay_in_intensive_care_is_is_no_response() -> None:
    """Part 6's wards declare intensive care's treatment as an effect: a patient nobody came to
    must not be counted as answered, days later, by having been admitted there."""
    entries = [
        note(0.0, "point", point="admitted-to-ward", subject="A"),
        note(1 * HOUR, "episode_began", subject="A", episode="breathing-fails"),
        note(2 * HOUR, "measured", subject="A", score=5, why="due"),
        note(60 * HOUR, "effect", subject="A", effect="full-treatment", how="end"),
    ]
    m = by_name(measure(entries, SCENARIO, mechanisms=ON))["sign-to-response"]
    assert m.value is None
    assert [c.detail for c in m.cases] == ["no response"]


def test_each_serious_episode_is_its_own_case_even_in_one_patient() -> None:
    entries = [
        note(0.0, "point", point="admitted-to-ward", subject="A"),
        note(1 * HOUR, "episode_began", subject="A", episode="breathing-fails"),
        note(5 * HOUR, "episode_began", subject="A", episode="infection-acquired"),
    ]
    m = by_name(measure(entries, SCENARIO, mechanisms=ON))
    assert m["serious-episodes"].value == 2000 and len(m["serious-episodes"].cases) == 2


def test_staff_time_is_the_part_of_each_stretch_inside_the_measured_period() -> None:
    entries = [
        change(9 * HOUR, "request", "request/A/1", service="rapid-response", subject="A"),
        change(9 * HOUR, "case", "case/A/1", request="request/A/1"),
        change(9 * HOUR, "step", "s1", case="case/A/1", status="in_progress", started=9 * HOUR),
        change(11 * HOUR, "step", "s1", case="case/A/1", status="done"),
        change(19 * HOUR, "request", "request/A/2", service="rapid-response", subject="A"),
        change(19 * HOUR, "case", "case/A/2", request="request/A/2"),
        change(19 * HOUR, "step", "s2", case="case/A/2", status="in_progress", started=19 * HOUR),
    ]
    m = by_name(measure(entries, SCENARIO, (10 * HOUR, 20 * HOUR), mechanisms=ON))
    assert (
        abs(m["team-busy"].value - 2.0) < 1e-9
    )  # an hour of each: before 10 h, after 20 h left out


def test_the_scenario_definition_ships_inside_the_judge_package() -> None:
    import wardsim_judge
    from wardsim_judge.scenarios.scenario_1 import DEFINITION

    assert Path(wardsim_judge.__file__).parent in DEFINITION.parents and DEFINITION.is_file()


# ---------------------------------------------------- regressions from the second review of part 5


def test_rates_count_the_patients_of_the_denominator_and_only_them() -> None:
    """A patient admitted in warm-up and still in care at the opening is on a ward in the
    period: counted in the denominator and in the counts. A patient never on a ward is in
    neither."""
    entries = [
        note(2 * HOUR, "point", point="admitted-to-ward", subject="A"),  # in warm-up
        opening_patient("A", 9 * HOUR, "breathing-fails"),
        note(11 * HOUR, "point", point="admitted-to-ward", subject="B"),
        *to_critical_care(12 * HOUR, 12.5 * HOUR, "A"),
        *to_critical_care(12 * HOUR, 12.5 * HOUR, "C"),  # never on a ward: in theatre, say
    ]
    m = by_name(measure(entries, SCENARIO, (10 * HOUR, None), mechanisms=ON))
    assert m["ward-admissions"].value == 2
    assert [c.subject for c in m["unplanned-critical-care"].cases] == ["A"]
    assert m["unplanned-critical-care"].value == 500
