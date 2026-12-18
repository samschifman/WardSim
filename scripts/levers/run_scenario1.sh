#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Part 5, H97: run scenario 1's run sets (docs/findings/scenario1/runsets/) and judge each with
# the scenario 1 measures against the baseline. Usage: scripts/levers/run_scenario1.sh [names...]
# The baseline is run first when its index is missing, and judged on its own. A run set or a
# judgement that fails is reported, the others go on, and the script exits non-zero at the end.
set -u
cd "$(dirname "$0")/../.."
out="${S1_OUT:-working/scenario1}"  # where runs, indexes and judgements go
export WARDSIM_WARM_UP_CACHE="$PWD/$out/warm-ups"
mkdir -p "$out"
failed=""

run_set() {
  timeout "${S1_TIME_LIMIT:-5400}" uv run wardsim run set "docs/findings/scenario1/runsets/$1.yaml" \
    --runs-dir $out/runs --index "$out/$1.index.json" > "$out/$1.out" 2>&1
}

if [ ! -f "$out/baseline.index.json" ]; then
  if ! run_set baseline; then
    echo "baseline: run set failed (see $out/baseline.out); nothing can be judged" >&2
    exit 1
  fi
fi
uv run wardsim-judge scenario-1 --baseline $out/baseline.index.json \
  --out "$out/baseline.scenario1.json" > "$out/baseline.judge.out" 2>&1 \
  || failed="$failed baseline(judging)"

names="${*:-first-abnormal everyone look-at-everyone truth record-reader}"
for name in $names; do
  [ "$name" = baseline ] && continue
  if ! run_set "$name"; then
    echo "$name: run set failed (see $out/$name.out)" >&2
    failed="$failed $name(run)"
    continue
  fi
  if ! uv run wardsim-judge scenario-1 --baseline $out/baseline.index.json \
    --run "$out/$name.index.json" --out "$out/$name.scenario1.json" > "$out/$name.judge.out" 2>&1; then
    echo "$name: judging failed (see $out/$name.judge.out)" >&2
    failed="$failed $name(judging)"
    continue
  fi
  echo "$name done"
done
if [ -n "$failed" ]; then
  echo "failed:$failed" >&2
  exit 1
fi
