# SPDX-License-Identifier: Apache-2.0
"""Building a world from a content directory, for tests of every layer above the world."""

from __future__ import annotations

from pathlib import Path

from wardsim_kernel.clock import Wall
from wardsim_kernel.recorder import LogSink
from wardsim_kernel.testing import FakeWall

from wardsim_content import ContentLibrary, PackageKind, check_together
from wardsim_kernel import ClockSettings, Kernel
from wardsim_plugins import PluginSet, default_registry
from wardsim_world.world import RunClock, World

NO_AGENTS = ClockSettings(tail_seconds=0.0, tail_after_publish=False)


def make_world(
    content: Path,
    hospital: str,
    population: str,
    behaviour: str,
    *,
    seed: int = 1,
    plugins: PluginSet | None = None,
    sink: LogSink | None = None,
    wall: Wall | None = None,
    kernel: Kernel | None = None,
    build: bool = True,
    retire: bool = False,
) -> World:
    """A world from three packages in a content directory, refused if they do not fit.

    Finished things stay in the truth store unless ``retire`` is set, so a test can look at
    them afterwards; a run in the engine always retires them (H27)."""
    library = ContentLibrary(content)
    packages = (
        library.package(PackageKind.HOSPITAL, hospital),
        library.package(PackageKind.POPULATION, population),
        library.package(PackageKind.BEHAVIOUR, behaviour),
    )
    vocabularies = library.vocabularies()
    problems = check_together(*packages, vocabularies)
    if problems:
        raise ValueError("; ".join(str(p) for p in problems))
    kernel = kernel or Kernel(seed, clock_settings=NO_AGENTS, wall=wall or FakeWall(), sink=sink)
    world = World(
        kernel,
        plugins or default_registry().resolve(),
        *packages,
        vocabularies,
        calendar=RunClock(),
        retire_finished=retire,
    )
    if build:
        world.build()
    return world
