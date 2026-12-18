# SPDX-License-Identifier: Apache-2.0
"""Test support: a tiny hospital written straight from a test, with invented names, so that
timings can be asserted exactly. Used by the tests of the world and of the layers above it."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from wardsim_kernel.testing import ListSink

from wardsim_kernel import Kernel
from wardsim_plugins import PluginSet
from wardsim_world.testing import make_world
from wardsim_world.world import World

VOCAB = {"services": "1", "needs": "1", "roles": "1", "points": "1", "qualifications": "1"}


def fixed(name: str, minutes: float, kind: str = "step_duration") -> dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "value": {"dist": "fixed", "value": minutes, "unit": "minutes"},
        "traces_to": [],
        "confidence": "Assumed",
    }


def write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def bench(
    root: Path,
    units: dict[str, dict[str, Any]],
    instances: list[dict[str, Any]],
    parameters: list[dict[str, Any]],
    *,
    shifts: dict[str, dict[str, str]] | None = None,
    stand_ins: list[dict[str, str]] | None = None,
    travel: dict[str, Any] | None = None,
    behaviour: list[dict[str, Any]] | None = None,
    per_day: float = 0.0,
    seed: int = 1,
    build: bool = True,
    kernel: Kernel | None = None,
    patience: dict[str, tuple[float, ...]] | None = None,
    plugins: PluginSet | None = None,
    retire: bool = False,
    services: list[str] | None = None,
    sources: list[dict[str, Any]] | None = None,
    population_parameters: list[dict[str, Any]] | None = None,
    sink: ListSink | None = None,
    hospital_extra: dict[str, Any] | None = None,
    journey_extra: dict[str, Any] | None = None,
    population_extra: dict[str, Any] | None = None,
) -> World:
    """Write a content directory for one small hospital and build a world from it."""
    content = root / "content"
    if not content.exists():

        def entries(codes: list[str]) -> list[dict[str, str]]:
            return [{"code": c} for c in codes]

        write(
            content / "vocabulary/services.yaml",
            {
                "vocabulary": "services",
                "version": "1",
                "entries": entries(["s1", "s2", "s3", "s4", "s5", "s6"]),
            },
        )
        write(
            content / "vocabulary/needs.yaml",
            {
                "vocabulary": "needs",
                "version": "1",
                "entries": [
                    {"code": "level", "values": ["high", "low"]},
                    {"code": "span", "type": "duration"},
                    {"code": "patience", "type": "hazard"},
                ],
            },
        )
        write(
            content / "vocabulary/roles.yaml",
            {
                "vocabulary": "roles",
                "version": "1",
                "entries": entries(["r1", "r2", "r3", "r4", "r5"]),
            },
        )
        write(
            content / "vocabulary/qualifications.yaml",
            {
                "vocabulary": "qualifications",
                "version": "1",
                "entries": [{"code": "q1", "kind": "speciality"}, {"code": "q2", "kind": "skill"}],
            },
        )
        write(
            content / "vocabulary/points.yaml",
            {"vocabulary": "points", "version": "1", "entries": entries(["p1", "p2", "p3"])},
        )
        hospital = content / "hospitals/h"
        write(
            hospital / "package.yaml",
            {"id": "h", "kind": "hospital", "version": "1", "vocabularies": VOCAB},
        )
        definition: dict[str, Any] = {
            "hospital": "h",
            "shifts": shifts or {"always": {"start": "00:00", "end": "24:00"}},
            "units": instances,
            "stand_ins": stand_ins or [],
        }
        if travel:
            definition["travel"] = travel
        definition.update(hospital_extra or {})
        write(hospital / "hospital.yaml", definition)
        for name, unit in units.items():
            write(hospital / f"units/{name}.yaml", {"unit_definition": name, **unit})
        write(hospital / "parameters.yaml", {"parameters": parameters})

        population = content / "populations/p"
        write(
            population / "package.yaml",
            {"id": "p", "kind": "population", "version": "1", "vocabularies": VOCAB},
        )
        write(
            population / "population.yaml",
            {
                "population": "p",
                "catchment": "nobody much",
                "sources": [
                    {
                        "source": "door",
                        "service": "s1",
                        "per_day": "param:per-day",
                        "journeys": ["j"],
                    },
                    *(sources or []),
                ],
                "journeys": [
                    {
                        "journey": "j",
                        "share": "param:share",
                        "acuity": "level",
                        "acuity_shares": "param:levels",
                        "needs": {"span": "param:span", "patience": "param:patience"},
                        "services": services or ["s1"],
                        **(journey_extra or {}),
                    }
                ],
                **(population_extra or {}),
            },
        )
        share = {"dist": "fixed", "value": 1.0, "unit": "share"}
        write(
            population / "parameters.yaml",
            {
                "parameters": [
                    {
                        "name": "per-day",
                        "kind": "volume",
                        "value": {"dist": "fixed", "value": per_day},
                        "traces_to": [],
                        "confidence": "Assumed",
                    },
                    {
                        "name": "share",
                        "kind": "share",
                        "value": share,
                        "traces_to": [],
                        "confidence": "Assumed",
                    },
                    {
                        "name": "levels",
                        "kind": "share",
                        "value": {"dist": "table", "table": {"high": 0.5, "low": 0.5}},
                        "traces_to": [],
                        "confidence": "Assumed",
                    },
                    fixed("span", 15, "clinical_duration"),
                    {
                        "name": "patience",
                        "kind": "hazard_curve",
                        "keyed_by": "level",
                        "by_key": {
                            level: {"dist": "curve", "curve": list(curve), "unit": "per_hour"}
                            for level, curve in (
                                patience or {"high": (0.0,), "low": (0.0,), "default": (0.0,)}
                            ).items()
                        },
                        "traces_to": [],
                        "confidence": "Assumed",
                    },
                    *(population_parameters or []),
                ]
            },
        )
        plain = content / "behaviours/b"
        write(
            plain / "package.yaml",
            {"id": "b", "kind": "behaviour", "version": "1", "vocabularies": VOCAB},
        )
        write(plain / "parameters.yaml", {"parameters": behaviour or []})
    return make_world(
        content,
        "h",
        "p",
        "b",
        seed=seed,
        build=build,
        kernel=kernel,
        plugins=plugins,
        retire=retire,
        sink=sink,
    )


def run(world: World, until: float) -> None:
    """Run the world up to a simulated time (and through that instant)."""
    world.clock.schedule_event(max(0.0, until - world.clock.now), "test.stop", {})
    while world.clock.tick():
        if world.clock.now >= until and not _due(world, until):
            break


def _due(world: World, until: float) -> bool:
    return any(e.time <= until for e in world.clock.pending_events())


def install_stop(world: World) -> None:
    world.clock.register_handler("test.stop", lambda _payload: None)
