# SPDX-License-Identifier: Apache-2.0
"""The settled clinical set-ups measure a level week (part 6, H101; decision 464): the hospital
holds about as many patients at its end as at its start, on the wards and in the emergency
department. Both, because a hospital sent more than it can carry has level wards and a queue at
its door that grows for ever. How much they may differ, and on which seeds, is data beside the
manifests (``content/runs/level-weeks.json``), from H99's second check.

Slow tier: three weeks of the whole hospital for each of three seeds, for each set-up.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

import pytest
from wardsim_contracts.run_set import RunSet
from wardsim_engine.runner import run_set

CONTENT = Path(__file__).resolve().parents[1]
LEVEL = json.loads((CONTENT / "runs" / "level-weeks.json").read_text())
#: Its own limit: each set-up is nine simulated weeks of the whole hospital, about ten minutes
#: with three cores, which the ten that stop a hung test (pyproject.toml) do not leave room for.
pytestmark = [pytest.mark.slow, pytest.mark.timeout(3600)]


def census(bundle: Path) -> list[tuple[int, int]]:
    """Patients on the wards, and in the emergency department, when the measured week opens and
    when it ends."""
    found: list[tuple[int, int]] = []
    wards: dict[str, int] = {}
    visits: set[str] = set()
    for name in ("opening.ndjson", "log.ndjson"):
        with (bundle / name).open() as lines:
            for line in lines:
                if '"entityKind":"staffing"' not in line and '"entityKind":"case"' not in line:
                    continue
                payload: dict[str, Any] = json.loads(line)["payload"]
                after, who = payload.get("after") or {}, payload["entityId"]
                if after.get("role") == LEVEL["wards"]["role"]:
                    wards[who] = after["patients"]
                elif after.get("service") == LEVEL["emergency"]["service"]:
                    (visits.add if after["status"] == "active" else visits.discard)(who)
                elif not after:
                    visits.discard(who)
        found.append((sum(wards.values()), len(visits)))
    return found


@pytest.mark.parametrize("manifest", LEVEL["manifests"])
def test_the_hospital_holds_about_as_many_at_the_end_of_the_week_as_at_its_start(
    tmp_path: Path, manifest: str
) -> None:
    spec = RunSet.model_validate({"manifest": manifest, "seeds": LEVEL["seeds"]})
    index = run_set(CONTENT, spec, tmp_path, parallel=len(LEVEL["seeds"]))
    found = []
    for run in index.runs:
        assert run.bundle is not None, run.error
        found.append(census(Path(run.bundle)))
    (wards, waiting), (wards_after, waiting_after) = (
        [statistics.fmean(side) for side in zip(*when, strict=True)]
        for when in zip(*found, strict=True)
    )
    assert abs(wards_after - wards) / wards < LEVEL["wards"]["mostDifference"], found
    assert waiting_after - waiting < LEVEL["emergency"]["mostMore"], found
