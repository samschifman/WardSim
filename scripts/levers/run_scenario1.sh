#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Part 5, H97: run scenario 1's run sets (docs/findings/scenario1/runsets/) and judge each with
# the scenario 1 measures against the baseline. Usage: scripts/levers/run_scenario1.sh [names...]
set -e
cd "$(dirname "$0")/../.."
export WARDSIM_WARM_UP_CACHE="$PWD/working/scenario1/warm-ups"
out=working/scenario1
mkdir -p "$out"
names="${*:-first-abnormal everyone look-at-everyone truth record-reader}"
for name in $names; do
  timeout "${S1_TIME_LIMIT:-5400}" uv run wardsim run set "docs/findings/scenario1/runsets/$name.yaml" \
    --runs-dir $out/runs --index "$out/$name.index.json" > "$out/$name.out" 2>&1 || echo "$name: run set failed"
  uv run wardsim-judge scenario-1 --baseline $out/baseline.index.json --run "$out/$name.index.json" \
    --out "$out/$name.scenario1.json" > "$out/$name.judge.out" 2>&1 || echo "$name: judging failed"
  echo "$name done"
done
