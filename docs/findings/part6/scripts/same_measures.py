# SPDX-License-Identifier: Apache-2.0
"""H100: judge a kept pair again and compare with the judgement written at the time.

    uv run python docs/findings/part6/scripts/same_measures.py <trial record> <test arm> <out.json>

Every measure must be the same to the last digit, and every case the same in what it said before.
"""

from __future__ import annotations

import sys
from pathlib import Path

from wardsim_contracts.scenario_judgement import ScenarioJudgement

from wardsim_judge.scenario_judging import judge_scenario, write

OLD_CASE = ("subject", "at", "detail", "repeat")


def as_before(judgement: ScenarioJudgement) -> dict[str, dict]:
    """The measures as 0.10.2 wrote them: a case only its four old fields."""
    out = {}
    for m in judgement.model_dump(mode="json", by_alias=True)["measures"]:
        for by_seed in m["cases"].values():
            for seed, cases in by_seed.items():
                by_seed[seed] = [{k: c[k] for k in OLD_CASE} for c in cases]
        for d in m["differing"].values():
            for side in ("onlyInBaseline", "onlyInTest"):
                d[side] = [{k: c[k] for k in OLD_CASE} for c in d[side]]
        out[m["name"]] = m
    return out


def main(record: Path, arm: str, out: Path) -> int:
    kept = record / "judgements" / f"baseline-vs-{arm}.scenario-1.json"
    before = ScenarioJudgement.model_validate_json(kept.read_text())
    pair = record / "pairs" / f"baseline-vs-{arm}"
    now = judge_scenario("scenario-1", pair / "a.index.json", pair / "b.index.json")
    write(now, out)
    old, new = as_before(before), as_before(now)
    differ = [name for name in old if old[name] != new.get(name)]
    print(
        f"{record.name}: judged by {before.judge.version}; {len(old)} measures, "
        f"{'all the same' if not differ else 'DIFFERENT: ' + ', '.join(differ)}"
    )
    return 1 if differ or old.keys() != new.keys() else 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])))
