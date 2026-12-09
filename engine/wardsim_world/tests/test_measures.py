# SPDX-License-Identifier: Apache-2.0
"""Measures: neutral counts, times and durations, computed from the run log (phase H16)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from wardsim_content.schema import Measure
from wardsim_kernel.testing import ListSink
from wardsim_world.measures import summarise
from wardsim_world.testing import make_world

from wardsim_world import Case, Patient, World

FIXTURES = (
    Path(__file__).resolve().parents[2] / "wardsim_content" / "tests" / "fixtures" / "content"
)
DAY = 86400.0


@pytest.fixture(scope="module")
def run() -> tuple[World, dict[str, Any]]:
    sink = ListSink()
    world = make_world(FIXTURES, "fixture-a", "fixture-pop", "fixture-plain", seed=3, sink=sink)
    world.clock.set_horizon(3 * DAY)
    world.kernel.run_to_end()
    return world, world.measures([e.to_dict() for e in sink.entries])


def test_the_measures_are_the_ones_each_unit_definition_names(run: Any) -> None:
    _, measures = run
    assert set(measures) == {"front-1", "back-1"}
    assert set(measures["front-1"]) == {"arrivals", "wait-to-be-seen", "arrivals-by-hour"}
    assert set(measures["back-1"]) == {"rooms-in-use", "gave-up", "room-turnaround", "fixers-queue"}


def test_a_count_is_the_number_of_cases_reaching_a_point(run: Any) -> None:
    world, measures = run
    assert measures["front-1"]["arrivals"] == {
        "form": "count",
        "count": len(world.truth.all(Patient)),
    }
    gave_up = sum(1 for c in world.truth.all(Case) if c.path == "gave-up")
    assert measures["back-1"]["gave-up"] == {"form": "count", "count": gave_up}


def test_a_duration_is_the_time_between_two_points_for_each_subject(run: Any) -> None:
    _, measures = run
    wait = measures["front-1"]["wait-to-be-seen"]["seconds"]
    assert wait["n"] > 100
    # Greeting takes about five minutes; nobody is seen before they arrive.
    assert 0 < wait["min"] <= wait["median"] <= wait["p90"] <= wait["max"]
    assert 150 < wait["median"] < 600


def test_a_count_by_hour_follows_the_time_of_day(run: Any) -> None:
    world, measures = run
    by_hour = measures["front-1"]["arrivals-by-hour"]["by_hour"]
    assert len(by_hour) == 24 and sum(by_hour) == len(world.truth.all(Patient))
    assert sum(by_hour[9:18]) > 3 * sum(by_hour[0:6])


def test_occupancy_and_queue_are_averages_and_peaks_over_time(run: Any) -> None:
    _, measures = run
    rooms = measures["back-1"]["rooms-in-use"]
    assert rooms["places"] == 3 and 0 < rooms["in_use"]["mean"] <= rooms["in_use"]["max"] <= 3
    queue = measures["back-1"]["fixers-queue"]["waiting"]
    assert queue["max"] >= 1 and 0 <= queue["mean"] <= queue["max"]


def test_the_gap_between_uses_of_a_place_is_measured_per_place(run: Any) -> None:
    _, measures = run
    turnaround = measures["back-1"]["room-turnaround"]["seconds"]
    # From one patient leaving a room to the next being treated in it: at least the ten-minute
    # clean and the four-minute preparation.
    assert turnaround["n"] > 50 and turnaround["min"] >= 14 * 60


def test_measures_carry_no_threshold_target_or_judgement(run: Any) -> None:
    _, measures = run
    text = json.dumps(measures).lower()
    for word in (
        "target",
        "threshold",
        "score",
        "good",
        "bad",
        "breach",
        "late",
        "on_time",
        "benchmark",
    ):
        assert word not in text, word
    allowed = {
        "form",
        "count",
        "by_hour",
        "seconds",
        "places",
        "in_use",
        "waiting",
        "n",
        "mean",
        "median",
        "p90",
        "min",
        "max",
    }

    def keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            return set(value) | {k for v in value.values() for k in keys(v)}
        return set()

    names = {name for unit in measures.values() for name in unit}
    assert keys(measures) - names - set(measures) <= allowed


def test_a_run_manifest_can_ask_for_more_measures_with_a_filter(run: Any) -> None:
    world, _ = run
    sink_entries = None
    # Recompute from the same world with extra measures: a shared duration across units, split
    # by a patient need, and the first use of each room each day.
    sink = ListSink()
    again = make_world(FIXTURES, "fixture-a", "fixture-pop", "fixture-plain", seed=3, sink=sink)
    again.clock.set_horizon(3 * DAY)
    again.kernel.run_to_end()
    sink_entries = [e.to_dict() for e in sink.entries]
    extra = [
        Measure.model_validate(
            {"name": "whole-visit", "form": "duration", "from": "arrived", "to": "left"}
        ),
        Measure.model_validate(
            {
                "name": "stayers",
                "form": "duration",
                "from": "arrived",
                "to": "left",
                "where": "need:outcome=stay",
            }
        ),
        Measure.model_validate(
            {
                "name": "first-of-day",
                "form": "duration",
                "from": "arrived",
                "to": "treated",
                "where": "first_of_day_in_place",
            }
        ),
    ]
    measures = again.measures(sink_entries, extra)["back-1"]
    whole, stayers, first = (
        measures[n]["seconds"] for n in ("whole-visit", "stayers", "first-of-day")
    )
    # "arrived" is reached in the front unit and "left" in the back: a shared point means the
    # same thing wherever the work is done.
    assert whole["n"] > 100 and whole["min"] > 0
    assert 0 < stayers["n"] < whole["n"]
    assert first["n"] <= 3 * 3  # at most one per room per day


def test_summaries_of_nothing_and_of_something() -> None:
    assert summarise([]) == {"n": 0}
    s = summarise([10.0, 20.0, 30.0, 40.0])
    assert (s["n"], s["mean"], s["median"], s["min"], s["max"]) == (4, 25.0, 25.0, 10.0, 40.0)
