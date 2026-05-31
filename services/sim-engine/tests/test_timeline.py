# SPDX-License-Identifier: Apache-2.0
"""Tests for the timeline offset parser and resolver."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from wardsim_contracts.scenario import TimelineEntry
from wardsim_sim.timeline import (
    compute_sim_start,
    parse_offset,
    resolve_offset,
    resolve_timeline,
)


class TestParseOffset:
    def test_zero(self) -> None:
        assert parse_offset("T-0") == timedelta(0)

    def test_days(self) -> None:
        assert parse_offset("T-7d") == timedelta(days=-7)

    def test_hours(self) -> None:
        assert parse_offset("T-2h") == timedelta(hours=-2)

    def test_minutes(self) -> None:
        assert parse_offset("T-30m") == timedelta(minutes=-30)

    def test_parameterized_raises(self) -> None:
        with pytest.raises(ValueError, match="requires resolve_offset"):
            parse_offset("T-{rep_delay_hours}h")

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid"):
            parse_offset("not-an-offset")

    def test_invalid_missing_unit(self) -> None:
        with pytest.raises(ValueError, match="Invalid"):
            parse_offset("T-7")


class TestResolveOffset:
    def test_fixed(self) -> None:
        assert resolve_offset("T-14d", {}) == timedelta(days=-14)

    def test_parameterized(self) -> None:
        result = resolve_offset(
            "T-{rep_delay_hours}h", {"rep_delay_hours": 14}
        )
        assert result == timedelta(hours=-14)

    def test_parameterized_minutes(self) -> None:
        result = resolve_offset("T-{wait}m", {"wait": 45})
        assert result == timedelta(minutes=-45)

    def test_missing_param_raises(self) -> None:
        with pytest.raises(ValueError, match="Missing parameter"):
            resolve_offset("T-{missing}h", {})

    def test_zero(self) -> None:
        assert resolve_offset("T-0", {}) == timedelta(0)


class TestResolveTimeline:
    def test_sorts_chronologically(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [
            TimelineEntry(at="T-0", event="surgery_start"),
            TimelineEntry(at="T-7d", event="pre_op"),
            TimelineEntry(at="T-2d", event="team_confirmed"),
        ]
        resolved = resolve_timeline(entries, {}, anchor)

        assert len(resolved) == 3
        assert resolved[0][1].event == "pre_op"
        assert resolved[1][1].event == "team_confirmed"
        assert resolved[2][1].event == "surgery_start"

    def test_parameterized_entry(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [
            TimelineEntry(at="T-{delay}h", event="delayed"),
            TimelineEntry(at="T-0", event="start"),
        ]
        resolved = resolve_timeline(entries, {"delay": 14}, anchor)

        assert resolved[0][0] == anchor - timedelta(hours=14)
        assert resolved[0][1].event == "delayed"

    def test_absolute_datetimes(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [TimelineEntry(at="T-1d", event="day_before")]
        resolved = resolve_timeline(entries, {}, anchor)

        expected = datetime(2026, 6, 14, 7, 30, tzinfo=UTC)
        assert resolved[0][0] == expected


class TestIsoDatetimeEntries:
    def test_iso_entry_parsed(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [
            TimelineEntry(at="2026-06-01T09:00:00+00:00", event="early"),
            TimelineEntry(at="T-0", event="anchor"),
        ]
        resolved = resolve_timeline(entries, {}, anchor)
        assert resolved[0][1].event == "early"
        assert resolved[0][0] == datetime(2026, 6, 1, 9, 0, tzinfo=UTC)
        assert resolved[1][1].event == "anchor"

    def test_iso_with_z_suffix(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [TimelineEntry(at="2026-06-10T14:30:00Z", event="mid")]
        resolved = resolve_timeline(entries, {}, anchor)
        assert resolved[0][0] == datetime(2026, 6, 10, 14, 30, tzinfo=UTC)

    def test_mixed_iso_and_offsets_sorted(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [
            TimelineEntry(at="T-0", event="anchor"),
            TimelineEntry(at="2026-06-01T09:00:00+00:00", event="iso_early"),
            TimelineEntry(at="T-7d", event="offset_early"),
        ]
        resolved = resolve_timeline(entries, {}, anchor)
        events = [r[1].event for r in resolved]
        assert events == ["iso_early", "offset_early", "anchor"]

    def test_iso_naive_gets_utc(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [TimelineEntry(at="2026-06-10T14:30:00", event="naive")]
        resolved = resolve_timeline(entries, {}, anchor)
        assert resolved[0][0].tzinfo is not None


class TestComputeSimStart:
    def test_returns_earliest(self) -> None:
        anchor = datetime(2026, 6, 15, 7, 30, tzinfo=UTC)
        entries = [
            TimelineEntry(at="T-7d", event="early"),
            TimelineEntry(at="T-1d", event="late"),
            TimelineEntry(at="T-0", event="anchor"),
        ]
        resolved = resolve_timeline(entries, {}, anchor)
        start = compute_sim_start(resolved)

        expected = anchor - timedelta(days=7)
        assert start == expected

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="empty timeline"):
            compute_sim_start([])
