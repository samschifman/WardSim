# SPDX-License-Identifier: Apache-2.0
"""``wardsim population sample`` (part 3, H69): patients of a population with no hospital."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from wardsim_content.tunable import overrides_from
from wardsim_contracts.bundle import digest_of
from wardsim_contracts.population import PopulationSample, SampleIdentity
from wardsim_kernel.bundle import content_hash
from wardsim_world.sample import Sampler

from wardsim_content import ContentLibrary, PackageKind, resolve_parameters
from wardsim_plugins import default_registry

from .build import build_identity


def sample(
    content_dir: Path,
    population_id: str,
    *,
    start: datetime,
    days: float,
    seed: int,
    bookings: dict[str, int] | None = None,
    overrides: dict[str, Any] | None = None,
) -> PopulationSample:
    library = ContentLibrary(content_dir)
    package = library.package(PackageKind.POPULATION, population_id)
    found_overrides, _moved = overrides_from((package,), overrides or {})
    parameters, plain = resolve_parameters((package,), found_overrides)
    registry = default_registry()
    for target in package.manifest.plugins.contributes:
        registry.load(target)
    plugins = registry.resolve(dict(package.manifest.plugins.binds))
    sampler = Sampler(package, parameters, plugins, seed, start)
    asked = dict(sorted((bookings or {}).items()))
    kinds = dict(sampler.sources())
    for source in asked:
        if kinds.get(source) != "booking":
            raise ValueError(f"'{source}' is not a booked source of '{population_id}'")
    arrivals = [a for s, k in kinds.items() if k == "arrival" for a in sampler.arrivals(s, days)]
    booked = [b for s, n in asked.items() for b in sampler.bookings(s, n)]
    plain_identity = {
        "build": build_identity(),
        "population": population_id,
        "packageHash": package.hash,
        "parametersDigest": content_hash(plain),
        "start": start.isoformat(),
        "days": days,
        "bookings": asked,
        "seed": seed,
        "overrides": dict(sorted((overrides or {}).items())),
    }
    identity = SampleIdentity.model_validate(
        {**plain_identity, "digest": digest_of(plain_identity)}
    )
    return PopulationSample.model_validate(
        {
            "identity": identity.model_dump(by_alias=True),
            "sources": kinds,
            "arrivals": sorted(arrivals, key=lambda a: (a["at"], a["source"], a["ordinal"])),
            "bookings": booked,
        }
    )


def write_sample(found: PopulationSample, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(found.model_dump(mode="json", by_alias=True), sort_keys=True))
