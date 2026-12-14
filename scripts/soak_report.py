# SPDX-License-Identifier: Apache-2.0
"""Set a run's measures beside the register's comparison figures (H44).

    uv run python scripts/soak_report.py <run bundle> [--from-day 7]

Reads the bundle's log, computes a fixed set of measures across the whole hospital from the
named points, the truth and the bookings, and prints a Markdown table: each measure, what the
run produced, and the register row it can be read against, quoted. Nothing is judged: whether a
difference matters is for the reader.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

DAY, HOUR = 86400.0, 3600.0
REGISTER = Path("docs/full-hospital/research/parameter-register.csv")


def median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def share(values: list[bool]) -> float | None:
    return sum(values) / len(values) if values else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--from-day", type=float, default=7.0, help="Measure from this day on")
    args = parser.parse_args()
    since = args.from_day * DAY
    rows = {r["Parameter"]: r for r in csv.DictReader(REGISTER.open())}

    points: dict[str, dict[str, float]] = defaultdict(dict)
    case_unit: dict[str, str] = {}
    case_booking: dict[str, str] = {}
    case_subject: dict[str, str] = {}
    case_path: dict[str, str] = {}
    needs: dict[str, dict[str, Any]] = {}
    bookings: dict[str, dict[str, Any]] = {}
    held: dict[str, bool] = {}
    kinds: dict[str, tuple[str, str]] = {}
    level: Counter[str] = Counter()
    area: Counter[str] = Counter()
    last = since
    end = 0.0
    with (args.bundle / "log.ndjson").open() as log:
        for line in log:
            entry = json.loads(line)
            t, p = float(entry["simTime"]), entry["payload"]
            end = max(end, t)
            if p.get("event") == "point":
                points[str(p["case"])].setdefault(str(p["point"]), t)
                continue
            kind = p.get("entityKind")
            after = p.get("after")
            if not after:
                continue
            if kind == "case":
                case_unit[after["id"]] = after["unit"]
                case_subject[after["id"]] = after["subject"]
                if after.get("booking"):
                    case_booking[after["id"]] = after["booking"]
                if after.get("path"):
                    case_path[after["id"]] = after["path"]
            elif kind == "patient" and after.get("needs"):
                needs[after["id"]] = after["needs"]
            elif kind == "booking":
                bookings[after["id"]] = after
            elif kind == "place" and after["place_kind"] in ("bed", "icu-bed"):
                group = "ward" if after["place_kind"] == "bed" else "icu"
                kinds[after["id"]] = (group, after["unit"])
                now_held = after["status"] == "held"
                if held.get(after["id"], False) != now_held:
                    if t > since:
                        for g in ("ward", "icu"):
                            area[g] += level[g] * (t - last)
                        last = t
                    level[group] += 1 if now_held else -1
                    held[after["id"]] = now_held
    for g in ("ward", "icu"):
        area[g] += level[g] * (end - last)
    beds = Counter(group for group, _ in kinds.values())

    def between(unit: str | None, start: str, finish: str, scale: float = 60.0) -> list[float]:
        return [
            (p[finish] - p[start]) / scale
            for c, p in points.items()
            if start in p and finish in p and p[start] >= since
            and (unit is None or case_unit.get(c) == unit)
        ]  # fmt: skip

    ed = {
        c: p
        for c, p in points.items()
        if case_unit.get(c) == "ed-1" and p.get("arrived", 0) >= since
    }
    sent_home, admitted, left = [], [], 0
    for c, p in ed.items():
        if case_path.get(c) == "left-without-being-seen" or "left-unseen" in p:
            left += 1
        elif "departed" in p:
            disposition = needs.get(case_subject[c], {}).get("disposition")
            (sent_home if disposition == "home" else admitted).append(
                (p["departed"] - p["arrived"]) / 60
            )
    boarding = [
        (p["departed"] - p["decision"]) / 60
        for c, p in ed.items()
        if "decision" in p and "departed" in p
        and needs.get(case_subject[c], {}).get("disposition") in ("admit", "critical-care")
    ]  # fmt: skip
    days: dict[int, list[tuple[float, float, float]]] = defaultdict(list)
    for c, b in case_booking.items():
        p = points.get(c, {})
        if case_unit.get(c) == "theatres-1" and "out-of-theatre" in p:
            start = bookings[b]["start"]
            if start >= since:
                days[int(start // DAY)].append((start, p["in-theatre"], p["out-of-theatre"]))
    first = [
        (into - s) / 60 for cases in days.values() for s, into, _ in cases if s % DAY < 7.75 * HOUR
    ]
    over = [max(out % DAY for *_, out in cases) > 15.5 * HOUR for cases in days.values()]
    surgery = [
        b for b in bookings.values() if b["service"] == "elective-surgery" and b["start"] >= since
    ]
    clinic = [
        b for b in bookings.values() if b["service"] == "outpatient-visit" and b["start"] >= since
    ]
    clinic_wait = [
        (p["seen-in-clinic"] - max(p["clinic-arrived"], bookings[case_booking[c]]["start"])) / 60
        for c, p in points.items()
        if case_unit.get(c) == "clinic-1" and c in case_booking and "seen-in-clinic" in p
        and p["clinic-arrived"] >= since
    ]  # fmt: skip
    pacu = between("theatres-1", "out-of-theatre", "left-recovery")

    def fmt(value: float | None, unit: str = "", digits: int = 0) -> str:
        if value is None:
            return "—"
        return f"{value * 100:.1f}%" if unit == "%" else f"{value:.{digits}f}{unit}"

    lines = [
        ("ED arrivals a day", fmt(len(ed) / ((end - since) / DAY), "", 1), None),
        (
            "ED arrival to first seen, median",
            fmt(median(between("ed-1", "arrived", "first-seen")), " min"),
            None,
        ),
        (
            "ED length of stay, sent home, median",
            fmt(median(sent_home), " min"),
            "ed_los_discharged",
        ),
        ("ED length of stay, admitted, median", fmt(median(admitted), " min"), "ed_los_admitted"),
        ("Left without being seen", fmt(left / len(ed) if ed else None, "%"), "lwbs_rate"),
        (
            "Decision to leaving the ED, admitted, median",
            fmt(median(boarding), " min"),
            "boarding_time",
        ),
        (
            "Ward beds occupied",
            fmt(area["ward"] / (end - since) / beds["ward"] if beds["ward"] else None, "%"),
            "bed_occupancy_rate",
        ),
        (
            "ICU beds occupied",
            fmt(area["icu"] / (end - since) / beds["icu"] if beds["icu"] else None, "%"),
            None,
        ),
        (
            "Ward stay, median",
            fmt(median(between(None, "admitted-to-ward", "left-ward", DAY)), " days", 2),
            "los_by_admission_route",
        ),
        (
            "Laboratory receipt to result, median",
            fmt(median(between("lab-1", "specimen-received", "result-ready")), " min"),
            "lab_turnaround_time",
        ),
        (
            "Imaging examination to report, median",
            fmt(median(between("imaging-1", "imaging-done", "imaging-reported")), " min"),
            "imaging_turnaround_ed",
        ),
        (
            "First cases within 5 minutes of their slot",
            fmt(share([m <= 5 for m in first]), "%"),
            "first_case_on_time_rate",
        ),
        (
            "Days the latest operating room ran past 15:30",
            fmt(share(over), "%"),
            "late_start_minutes",
        ),
        (
            "Operations cancelled on the day",
            fmt(share([b["status"] == "cancelled" for b in surgery]), "%"),
            "day_of_surgery_cancellation_rate",
        ),
        ("Recovery, out of theatre to leaving, median", fmt(median(pacu), " min"), "pacu_los"),
        ("Recovery over three hours", fmt(share([m > 180 for m in pacu]), "%"), "pacu_hold_rate"),
        (
            "Clinic wait from the later of check-in and slot, median",
            fmt(median(clinic_wait), " min", 1),
            "clinic_wait_time",
        ),
        (
            "Clinic patients who did not come",
            fmt(share([b["status"] == "not_attended" for b in clinic]), "%"),
            "no_show_rate",
        ),
    ]
    print(f"Measured from day {args.from_day:g} to day {end / DAY:.1f}.\n")
    print("| Measure | This run | Register row | What the row says |")
    print("|---|---|---|---|")
    for label, value, row in lines:
        said = (
            rows[row]["Chosen value or distribution"].replace("|", "/")
            if row and row in rows
            else ""
        )
        print(f"| {label} | {value} | {('`' + row + '`') if row else '—'} | {said} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
