# SPDX-License-Identifier: Apache-2.0
"""A kept warm-up is not reused for a hospital whose branching rules were reordered.

A step takes the first ``branches_on`` rule that matches, so the order is behaviour. The review of
PR #4 found a package hash that sorted mapping keys: two rules swapped, the same hash, and a kept
warm-up of the old hospital reused. Decision 395.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from wardsim_engine.warmup import warm_up_key

from wardsim_content import ContentLibrary

FIXTURES = Path(__file__).resolve().parents[3] / "engine/wardsim_content/tests/fixtures/content"


def test_reordering_two_branching_rules_changes_the_warm_up_key(tmp_path: Path) -> None:
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    unit = content / "hospitals/fixture-a/units/back.yaml"
    one, two = "outcome: {stay: to-rest}", "acuity: {'1': gave-up}"
    unit.write_text(unit.read_text().replace(one, f"{one}\n          {two}"))
    manifest = ContentLibrary(content).run_manifest("fixture")
    before = warm_up_key(content, manifest, 3)
    unit.write_text(unit.read_text().replace(f"{one}\n          {two}", f"{two}\n          {one}"))
    assert warm_up_key(content, manifest, 3) != before
    (content / "hospitals/fixture-a/README.md").write_text("Notes only.\n")
    unit.write_text("# a comment\n" + unit.read_text())
    after = warm_up_key(content, manifest, 3)
    unit.write_text(unit.read_text().replace("# a comment\n", "", 1))
    assert warm_up_key(content, manifest, 3) == after
