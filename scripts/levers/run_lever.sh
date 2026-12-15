#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run one lever's run set (docs/full-hospital/findings/levers/runsets/<name>.yaml) and judge it
# against the baseline. Usage: scripts/levers/run_lever.sh <name> [seeds-suffix]
set -e
cd "$(dirname "$0")/../.."
export WARDSIM_WARM_UP_CACHE="$PWD/working/levers/warm-ups"
name="$1"
out=working/levers
timeout "${LEVER_TIME_LIMIT:-3600}" uv run wardsim run set "docs/full-hospital/findings/levers/runsets/$name.yaml" \
  --runs-dir $out/runs --index "$out/$name.index.json" > "$out/$name.out" 2>&1
base=$(sed -n 's/.*baseline: *\([^,}]*\).*/\1/p' "docs/full-hospital/findings/levers/runsets/$name.yaml" | head -1)
uv run wardsim-judge baseline --baseline "$base" --run "$out/$name.index.json" \
  --out "$out/$name.pair.json" > "$out/$name.judge.out" 2>&1
echo "$name done"
