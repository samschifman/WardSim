# SPDX-License-Identifier: Apache-2.0
"""Everything shipped fits: every package is well formed, and every run manifest can be
honoured, its three packages together and its disruptions in its hospital (the one check of what
six tests each checked for a few packages, until the test clean-up). Whether a calibrated
configuration's package hashes are current is the calibrator's own check to make (decision
396, answer 3); the simulator's own tests do not name it (wall 1)."""

from __future__ import annotations

from pathlib import Path

from wardsim_content import ContentLibrary, PackageKind, check_package, check_run

CONTENT = Path(__file__).resolve().parents[1]


def test_every_shipped_package_is_well_formed() -> None:
    library = ContentLibrary(CONTENT)
    vocabularies = library.vocabularies()
    problems = {
        (kind.value, name): [
            str(p) for p in check_package(library.package(kind, name), vocabularies)
        ]
        for kind in (PackageKind.HOSPITAL, PackageKind.POPULATION, PackageKind.BEHAVIOUR)
        for name in library.package_ids(kind)
    }
    assert len(problems) > 10
    assert {k: v for k, v in problems.items() if v} == {}


def test_every_shipped_run_manifest_can_be_honoured() -> None:
    library = ContentLibrary(CONTENT)
    names = sorted(p.stem for p in (CONTENT / "runs").glob("*.yaml"))
    problems = {
        name: [str(p) for p in check_run(library, library.run_manifest(name))] for name in names
    }
    assert len(problems) > 20
    assert {k: v for k, v in problems.items() if v} == {}
