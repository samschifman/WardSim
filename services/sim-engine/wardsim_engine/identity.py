# SPDX-License-Identifier: Apache-2.0
"""Bundle identities outside a running host (part 3, H61): converting an older bundle, and
saying whether two bundles are the same run."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from wardsim_contracts.bundle import (
    BUNDLE_FORMAT,
    IDENTITY,
    OPENING,
    BundleIdentity,
    canonical,
    open_identity,
    spec_difference,
)
from wardsim_kernel.bundle import content_hash

from wardsim_kernel import RunBundle

from .host import effective_run_spec, opening_entries, seal_identity
from .snapshots import START, snapshot_hash


def convert(path: Path) -> dict[str, Any]:
    """Bring a bundle of form 2 (before part 3) to the bundle contract's form by adding
    ``identity.json`` and ``opening.ndjson``. No entry of its log is changed.

    What a form-2 bundle cannot say — its simulator build, its warm-up, what was attached — is
    written as ``unknown`` and the identity is marked ``converted``.
    """
    path = Path(path)
    bundle = RunBundle(path)
    provenance = bundle.provenance
    manifest = provenance.manifest
    snapshot = bundle.read_snapshot(START) if START in bundle.snapshots() else None
    lines = list(opening_entries(snapshot)) if snapshot is not None else []
    (path / OPENING).write_text("".join(canonical(e) + "\n" for e in lines))
    origin = float(snapshot["simTime"]) if snapshot is not None else 0.0
    length = manifest.get("length")
    spec = effective_run_spec(
        packages=[p.to_dict() for p in provenance.packages],
        parameters_hash=provenance.resolved_parameters_hash,
        plugins=dict(manifest.get("plugins", {})),
        start=str(manifest.get("start", "")),
        length=None if length is None else float(_seconds(str(length))),
        warm_up=(manifest.get("warm_up") or {}).get("length") if manifest.get("warm_up") else None,
        snapshot_hash=snapshot_hash(snapshot) if snapshot is not None else None,
        disruptions={name: "unknown" for name in manifest.get("disruptions", [])},
        attached=["unknown"],
    )
    identity = BundleIdentity(
        run_id=provenance.run_id,
        build=f"{provenance.engine_version}+unknown",
        run_spec_digest=content_hash(spec),
        seed=provenance.seed,
        run_spec=spec,
        mechanisms=(),
        attached=("unknown",),
        measured_from=origin,
        origin="converted",
    )
    (path / IDENTITY).write_text(identity.model_dump_json(by_alias=True, indent=2))
    sealed = seal_identity(path)
    return {"bundle": str(path), "bundleFormat": BUNDLE_FORMAT, **sealed}


def _seconds(length: str) -> float:
    from wardsim_content.offsets import parse_duration

    return parse_duration(length)


def same_run(a: Path, b: Path) -> dict[str, Any]:
    """Whether two bundles are the same run: their simulation digests. Says what differs in
    their specifications as asked, too."""
    left, right = open_identity(a), open_identity(b)
    return {
        "sameRun": left.simulation_digest is not None
        and left.simulation_digest == right.simulation_digest,
        "simulationDigests": [left.simulation_digest, right.simulation_digest],
        "sameSpecification": left.run_spec_digest == right.run_spec_digest
        and left.seed == right.seed,
        "specificationDiffers": spec_difference(left.run_spec, right.run_spec)
        + (["seed"] if left.seed != right.seed else []),
    }


def read_identity(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((Path(path) / IDENTITY).read_text())
    return data
