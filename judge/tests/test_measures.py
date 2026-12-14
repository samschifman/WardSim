# SPDX-License-Identifier: Apache-2.0
"""Part 3, H66: each form of measure on a hand-written log with known answers, and the rules for
what was under way when the window opened and what is still in care when it closes."""

from __future__ import annotations

from typing import Any

import pytest
from wardsim_contracts.standard import MeasureSpec

from wardsim_judge.judging import mechanism_on, summarise
from wardsim_judge.measures import (
    Binding,
    Definitions,
    MeasureDefinition,
    Setting,
    measure_entries,
)

H = 3600.0
DAY = 86400.0


def entry(t: float, payload: dict[str, Any]) -> dict[str, Any]:
    return {"simTime": t, "kind": "truth", "payload": payload}


def patient(t: float, pid: str, **fields: Any) -> dict[str, Any]:
    after = {"id": pid, "source": "walk-in", "journey": "j", "acuity": "2", "needs": {}, **fields}
    return entry(t, {"change": "create", "entityKind": "patient", "entityId": pid, "after": after})


def gone(t: float, pid: str) -> dict[str, Any]:
    return entry(t, {"change": "remove", "entityKind": "patient", "entityId": pid, "after": None})


def case(
    t: float, cid: str, pid: str, unit: str = "u-1", booking: str | None = None
) -> dict[str, Any]:
    after = {"id": cid, "subject": pid, "unit": unit, "booking": booking, "path": None}
    return entry(t, {"change": "create", "entityKind": "case", "entityId": cid, "after": after})


def point(t: float, name: str, pid: str, cid: str, unit: str = "u-1") -> dict[str, Any]:
    return entry(t, {"event": "point", "point": name, "subject": pid, "case": cid, "unit": unit})


def place(t: float, pid: str, status: str, kind: str = "room") -> dict[str, Any]:
    after = {"id": pid, "place_kind": kind, "unit": "u-1", "status": status}
    return entry(t, {"change": "update", "entityKind": "place", "entityId": pid, "after": after})


def define(
    name: str, binding: dict[str, Any] | None = None, mechanism: str | None = None, **spec: Any
) -> MeasureDefinition:
    return MeasureDefinition(
        name=name,
        description=name,
        spec=MeasureSpec.model_validate(spec),
        binding=Binding.model_validate(binding or {}),
        mechanism=mechanism,
    )


def run(
    entries: list[dict[str, Any]],
    *defs: MeasureDefinition,
    window: tuple[float, float | None] = (0.0, DAY),
) -> dict[str, Any]:
    found = measure_entries(
        iter(entries), Definitions(setting=Setting(acuity_need="urgency"), measures=defs), window
    )
    return {k: (v.value, v.cases) for k, v in found.items()}


WAIT = dict(
    form="duration",
    start="in",
    stop="seen",
    statistic="median",
    unit="minutes",
    still_in_care="excluded",
    open_at_start="excluded",
)


def three_patients() -> list[dict[str, Any]]:
    log = []
    for i, (came, seen) in enumerate([(1 * H, 1.5 * H), (2 * H, 3 * H), (3 * H, None)]):
        p, c = f"p{i}", f"c{i}"
        log += [patient(came, p), case(came, c, p), point(came, "in", p, c)]
        if seen is not None:
            log.append(point(seen, "seen", p, c))
    return sorted(log, key=lambda e: e["simTime"])


def test_a_duration_counts_only_cases_with_both_ends_unless_told_to_count_to_the_end() -> None:
    log = three_patients()
    found = run(
        log,
        define("w", **WAIT),
        define("w-end", **{**WAIT, "still_in_care": "counted-to-end"}),
        define("w-mean", **{**WAIT, "statistic": "mean"}),
        window=(0.0, 5 * H),
    )
    assert found["w"] == (45.0, 2)  # 30 and 60 minutes
    assert found["w-mean"] == (45.0, 2)
    # The third is still waiting at 5 h: counted as two hours.
    assert found["w-end"] == (60.0, 3)


def test_an_empty_window_has_nothing_to_compute_from() -> None:
    found = run(three_patients(), define("w", **WAIT), window=(10 * H, 12 * H))
    assert found["w"] == (None, 0)


def test_a_quantile() -> None:
    log = []
    for i in range(11):
        p, c = f"p{i}", f"c{i}"
        log += [patient(i, p), case(i, c, p), point(i, "in", p, c), point(i + 60 * i, "seen", p, c)]
    found = run(log, define("q", **{**WAIT, "quantile": 0.9}))
    assert found["q"] == (9.0, 11)


def test_a_bed_occupied_for_the_whole_window_with_no_event_in_it_is_full() -> None:
    opening = [place(0.0, "r-1", "held"), place(0.0, "r-2", "free")]
    found = run(
        opening,
        define(
            "level",
            form="level",
            statistic="level",
            unit="share",
            open_at_start="counted-from-start",
            cohort={"place_kind": "room"},
        ),
        window=(10 * H, 20 * H),
    )
    assert found["level"] == (0.5, 2)
    full = run(
        [place(0.0, "r-1", "held")],
        define(
            "level",
            form="level",
            statistic="level",
            unit="share",
            open_at_start="counted-from-start",
            cohort={"place_kind": "room"},
        ),
        window=(10 * H, 20 * H),
    )
    assert full["level"] == (1.0, 1)


def test_a_stay_begun_before_the_window_counts_toward_occupancy_but_not_its_duration() -> None:
    log = [
        patient(1 * H, "p"),
        case(1 * H, "c", "p"),
        point(1 * H, "in", "p", "c"),
        place(1 * H, "r-1", "held"),
        point(15 * H, "seen", "p", "c"),
        place(15 * H, "r-1", "free"),
    ]
    found = run(
        log,
        define("w", **WAIT),
        define(
            "level",
            form="level",
            statistic="level",
            unit="share",
            open_at_start="counted-from-start",
            cohort={"place_kind": "room"},
        ),
        window=(10 * H, 20 * H),
    )
    assert found["w"] == (None, 0)
    assert found["level"] == (0.5, 1)


def test_an_intention_open_before_the_window_and_never_closed_is_counted_open() -> None:
    def intention(t: float, status: str) -> dict[str, Any]:
        after = {"id": "i-1", "status": status, "subject": "p"}
        return entry(
            t, {"change": "create", "entityKind": "intention", "entityId": "i-1", "after": after}
        )

    found = run(
        [intention(1 * H, "open")],
        define(
            "open",
            {"entity": "intention", "held": ["open"]},
            form="level",
            statistic="count",
            unit="count",
            open_at_start="counted-from-start",
            cohort={"place_kind": "intention"},
        ),
        window=(10 * H, 20 * H),
    )
    assert found["open"] == (1.0, 1)


def test_shares_rates_counts_and_cohorts() -> None:
    log = three_patients() + [
        entry(2 * H, {"event": "dropped", "unit": "u-1"}),
        entry(4 * H, {"event": "dropped", "unit": "u-2"}),
    ]
    log.append(patient(4 * H, "p9", acuity="1"))
    log += [case(4 * H, "c9", "p9"), point(4 * H, "in", "p9", "c9")]
    found = run(
        sorted(log, key=lambda e: e["simTime"]),
        define(
            "seen-share",
            form="share",
            start="in",
            numerator="seen",
            statistic="share",
            unit="share",
        ),
        define("arrivals", form="rate", start="in", statistic="rate", unit="per_day"),
        define(
            "urgent",
            form="count",
            start="in",
            statistic="count",
            unit="count",
            cohort={"needs": {"urgency": ["1"]}},
        ),
        define(
            "dropped-u1",
            {"units": ["u-1"]},
            form="count",
            start="event:dropped",
            statistic="count",
            unit="count",
        ),
        define("dropped", form="rate", start="event:dropped", statistic="rate", unit="per_day"),
    )
    assert found["seen-share"] == (0.5, 4)
    assert found["arrivals"] == (4.0, 4)
    assert found["urgent"] == (1.0, 1)
    assert found["dropped-u1"] == (1.0, 1)
    assert found["dropped"] == (2.0, 2)


def test_bookings_thresholds_and_days() -> None:
    def booking(t: float, bid: str, start: float, status: str) -> dict[str, Any]:
        after = {"id": bid, "start": start, "status": status, "service": "s", "unit": "u-1"}
        return entry(
            t, {"change": "create", "entityKind": "booking", "entityId": bid, "after": after}
        )

    log = [
        booking(0, "b1", 7 * H, "done"),
        booking(0, "b2", 9 * H, "cancelled"),
        patient(6 * H, "p1"),
        case(6 * H, "c1", "p1", booking="b1"),
        point(7 * H + 240, "in-room", "p1", "c1"),
        point(16 * H, "out", "p1", "c1"),
    ]
    found = run(
        log,
        define(
            "on-time",
            {"booked_before": "07:45", "anchor": "booked-start"},
            form="share",
            start="booked-start",
            stop="in-room",
            statistic="share",
            unit="share",
            at_most=5,
            threshold_unit="minutes",
        ),
        define(
            "late-days",
            form="day-share",
            stop="out",
            statistic="share",
            unit="share",
            after_time_of_day="15:30",
        ),
        define(
            "cancelled",
            form="share",
            statistic="share",
            unit="share",
            booking_status="cancelled",
            cohort={"service": "s"},
        ),
    )
    assert found["on-time"] == (1.0, 1)
    assert found["late-days"] == (1.0, 1)
    assert found["cancelled"] == (0.5, 2)


def test_a_measure_whose_mechanism_is_off_is_inactive_not_zero() -> None:
    d = define(
        "dropped",
        mechanism="dues",
        form="rate",
        start="event:dropped",
        statistic="rate",
        unit="per_day",
    )
    results = {1: run([], d), 2: run([], d)}
    from wardsim_judge.measures import Result

    as_results = {s: {k: Result(*v) for k, v in r.items()} for s, r in results.items()}
    judged = summarise(d, as_results, ["plugin:x=default"], 1)
    assert judged.status == "inactive"
    # None happened, with the mechanism on: a value of zero, compared.
    on = summarise(d, as_results, ["dues"], 5)
    assert on.status == "compared" and on.mean == 0.0
    w = define("w", **WAIT)
    waits = {s: {"w": Result(*run(three_patients(), w)["w"])} for s in (1, 2)}
    assert summarise(w, waits, [], 3).status == "too_few"
    assert summarise(w, waits, [], 2).status == "compared"
    assert mechanism_on("plugin:p!=default", ["plugin:p=after_wait"])
    assert not mechanism_on("plugin:p!=default", ["plugin:p=default"])


@pytest.mark.parametrize("missing", ["start", "still_in_care"])
def test_an_incomplete_duration_is_refused(missing: str) -> None:
    spec = {**WAIT}
    spec.pop(missing)
    with pytest.raises(ValueError):
        MeasureSpec.model_validate(spec)
