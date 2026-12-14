# SPDX-License-Identifier: Apache-2.0
"""M12: run the whole hospital with part 2.5's conditions on and count, from the log alone, how
often each candidate of DEVELOPMENT_PLAN_PART2_5.md §3 arose, with one example a reader can open.

    uv run python docs/full-hospital/findings/scripts/m12_scenarios.py <seed> [days] > out.json

Nothing is tuned here: the packages are run as they are.
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from wardsim_kernel.clock import ClockSettings
from wardsim_kernel.testing import ListSink
from wardsim_world.harness import RunLog, gaps, occurrences, unclosed

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_kernel import Kernel
from wardsim_plugins import default_registry
from wardsim_record import Documenter, RecordView
from wardsim_world import RunClock, World

START = datetime(2027, 3, 1, tzinfo=UTC)
CONTENT = Path(__file__).resolve().parents[4] / "content"


def run(seed: int, days: float) -> RunLog:
    library = ContentLibrary(CONTENT)
    packages = (
        library.package(PackageKind.HOSPITAL, "community-200-conditions"),
        library.package(PackageKind.POPULATION, "community-adults-conditions"),
        library.package(PackageKind.BEHAVIOUR, "conditions"),
    )
    parameters, _ = resolve_parameters(packages)
    sink = ListSink()
    kernel = Kernel(
        seed, clock_settings=ClockSettings(tail_seconds=0.0, tail_after_publish=False), sink=sink
    )
    binds = {**packages[1].manifest.plugins.binds, **packages[2].manifest.plugins.binds}
    world = World(
        kernel,
        default_registry().resolve(binds),
        *packages,
        library.vocabularies(),
        calendar=RunClock(start_weekday=START.weekday(), start_ordinal=START.date().toordinal()),
        parameters=parameters,
    )
    Documenter(world, RecordView(), lambda s: START + timedelta(seconds=s)).write_static()
    world.build()
    world.clock.set_horizon(days * 86400.0)
    kernel.run_to_end()
    return RunLog.from_sink(seed, sink)


def example(log: RunLog, event: str, **where: Any) -> dict[str, Any] | None:
    hit = log.first(event, **where)
    if hit is None:
        return None
    when = START + timedelta(seconds=float(hit["at"]))
    return {
        "time": when.isoformat(),
        "subject": hit.get("subject"),
        "unit": hit.get("unit"),
        "person": hit.get("person"),
    }


def count(log: RunLog) -> dict[str, Any]:
    logs = [log]
    c: dict[str, Any] = {}

    def n(event: str, **where: Any) -> int:
        return occurrences(logs, event, **where).total

    night = {
        e["subject"] for e in log.events("worsening") if not 8 <= (e["at"] % 86400) / 3600 < 20
    }
    day = {e["subject"] for e in log.events("worsening")} - night
    harmed = {e["subject"] for e in log.events("came_to_harm")}
    intended = Counter(e["what"].split(":")[0] for e in log.events("intended"))
    c["I1 calls"] = {
        "triggers": n("trigger", why="number"),
        "not_made": n("call_not_made"),
        "made": n("call_made"),
        "came_to_harm": n("came_to_harm"),
        "example": example(log, "call_not_made"),
    }
    c["F5 night"] = {
        "worsened_night": len(night),
        "harmed_night": len(night & harmed),
        "worsened_day": len(day),
        "harmed_day": len(day & harmed),
    }
    c["M2 observations lapsed"] = {
        "lapsed": n("due_lapsed", due="observations"),
        "observed": n("observed"),
        "example": example(log, "due_lapsed", due="observations"),
    }
    c["M3 help, alone"] = {
        "acted_alone": n("acted_alone"),
        "fell": n("fell"),
        "example": example(log, "fell"),
    }
    results = {
        e["intention"] for e in log.events("intended") if e["what"].startswith("look-at-result")
    }
    c["B3/I7 results"] = {
        "results": intended.get("look-at-result", 0),
        # Only what was not acted on about a result: a fact told and not acted on is not one.
        "not_acted": n("not_acted", intention=lambda i: i in results),
        "to_someone_away": n("not_there"),
        "open_at_end": sum(
            1
            for e in log.events("intended")
            if e["what"].startswith("look-at-result")
            and not log.first("closed", intention=e["intention"])
        ),
        "example": example(log, "not_there"),
    }
    c["K4/K7 follow-up"] = {
        "intended": intended.get("follow-up", 0),
        "never_closed": unclosed(logs, "intended", "closed", key="intention")
        - sum(
            1
            for e in log.events("intended")
            if e["what"].startswith("look-at-result")
            and not log.first("closed", intention=e["intention"])
        ),
    }
    c["B5 handover"] = {
        "passed": n("passed_on", how="handover"),
        "lost": n("lost_at_handover", how="handover"),
        "lost_at_cover": n("lost_at_handover", how="cover"),
        "example": example(log, "lost_at_handover"),
    }
    c["B14 mid-task"] = {"lost": n("lost_at_handover", how="mid_task")}
    c["L1 two in step"] = {
        "out_of_step": n("out_of_step"),
        "example": example(log, "out_of_step"),
    }
    c["L4/L5 checks by two"] = {
        "done_apart": n("done_apart"),
        "example": example(log, "done_apart"),
    }
    c["A4 no owner"] = {
        "assigned": n("team_assigned"),
        "waits_no_owner": n("waiting_for", why="no_acting_owner"),
        # The median of the waits as they are, rounded after (§17.16).
        "hours_to_take_up": round(
            statistics.median(e["waited"] / 3600 for e in log.events("taken_up")), 2
        )
        if log.events("taken_up")
        else None,
        "example": example(log, "waiting_for", why="no_acting_owner"),
    }
    c["A1 outside service"] = {
        "placed": n("placed_outside_service"),
        "team_travel": n("team_travel"),
        "example": example(log, "placed_outside_service"),
    }
    c["Sam's story"] = {
        "host_rule_waits": n("waiting_for", why="qualification_outside_team"),
        "example": example(log, "waiting_for", why="qualification_outside_team"),
    }
    c["C2/B2 readiness"] = {
        "true": n("fact_true"),
        "recorded": n("fact_recorded"),
        "never_recorded": n("fact_unrecorded"),
        "waits_not_known": n("waiting_for", why="not_known"),
        "hours_true_to_recorded": [
            round(g / 3600, 2) for g in gaps(logs, "fact_true", "fact_recorded")
        ][:5],
    }
    c["B1 off duty"] = {"to_someone_away": n("not_there", why="off_shift")}
    c["E1-E4 others' work"] = {"declined": n("declined"), "put_off": n("put_off")}
    c["A2/F3 cover"] = {
        "cover_changes": n("team_cover"),
        "put_off_cover": n("put_off", reason="put off: cover"),
    }
    c["I3 message load"] = {
        "messages": n("message_read"),
        "max_load": max((e.get("load", 0) for e in log.events("message_read")), default=0),
    }
    return c


if __name__ == "__main__":
    seed = int(sys.argv[1])
    days = float(sys.argv[2]) if len(sys.argv) > 2 else 14.0
    print(json.dumps({"seed": seed, "days": days, "counts": count(run(seed, days))}, indent=1))
