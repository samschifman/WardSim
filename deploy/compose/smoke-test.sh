#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Smoke test for the WardSim compose stack.
# Requires a running stack (make compose-up). Not a CI test.
#
# Usage: bash deploy/compose/smoke-test.sh

set -euo pipefail

API="http://localhost:8000"
MAX_WAIT=120

pass=0
fail=0

ok()   { echo "  ✓ $1"; pass=$((pass + 1)); }
fail() { echo "  ✗ $1"; fail=$((fail + 1)); }

echo "=== WardSim smoke test ==="

# 1. Wait for API health
echo "Waiting for API at $API/healthz (up to ${MAX_WAIT}s)..."
elapsed=0
until curl -sf "$API/healthz" > /dev/null 2>&1; do
  sleep 2
  elapsed=$((elapsed + 2))
  if [ "$elapsed" -ge "$MAX_WAIT" ]; then
    echo "FAIL: API did not become healthy within ${MAX_WAIT}s"
    exit 1
  fi
done
ok "API healthy (${elapsed}s)"

# 2. Verify initial state is IDLE
state=$(curl -sf "$API/api/sim/state" | python3 -c "import sys,json; print(json.load(sys.stdin)['state'])")
if [ "$state" = "IDLE" ]; then
  ok "Initial state is IDLE"
else
  fail "Expected IDLE, got $state"
fi

# 3. List run manifests
manifests=$(curl -sf "$API/api/manifests" | python3 -c "import sys,json; print(','.join(m['run'] for m in json.load(sys.stdin)['manifests']))")
if echo "$manifests" | grep -q "ed-two-weeks"; then
  ok "run manifest ed-two-weeks is on offer"
else
  fail "ed-two-weeks not among the run manifests: $manifests"
fi

# 4. Create a run from it
http_code=$(curl -sf -o /dev/null -w "%{http_code}" \
  -X POST "$API/api/sim/runs" \
  -H "Content-Type: application/json" \
  -d '{"manifest": "ed-two-weeks", "seed": 7}')
if [ "$http_code" = "200" ]; then
  ok "Created a run from ed-two-weeks"
else
  fail "Run creation returned $http_code"
fi

# 5. Start simulation
http_code=$(curl -sf -o /dev/null -w "%{http_code}" -X POST "$API/api/sim/start")
if [ "$http_code" = "200" ]; then
  ok "Start command accepted"
else
  fail "Start returned $http_code"
fi

# 6. Poll until state is RUNNING or SEEDING (max 30s)
echo "Polling for RUNNING state..."
elapsed=0
while [ "$elapsed" -lt 30 ]; do
  state=$(curl -sf "$API/api/sim/state" | python3 -c "import sys,json; print(json.load(sys.stdin)['state'])")
  if [ "$state" = "RUNNING" ] || [ "$state" = "SEEDING" ]; then
    ok "State is $state (${elapsed}s)"
    break
  fi
  sleep 2
  elapsed=$((elapsed + 2))
done
if [ "$elapsed" -ge 30 ]; then
  fail "State did not reach RUNNING/SEEDING within 30s (got $state)"
fi

# 7. Reset
http_code=$(curl -sf -o /dev/null -w "%{http_code}" -X POST "$API/api/sim/reset")
if [ "$http_code" = "200" ]; then
  ok "Reset command accepted"
else
  fail "Reset returned $http_code"
fi

# 8. Verify state returns to IDLE
sleep 2
state=$(curl -sf "$API/api/sim/state" | python3 -c "import sys,json; print(json.load(sys.stdin)['state'])")
if [ "$state" = "IDLE" ]; then
  ok "State returned to IDLE after reset"
else
  fail "Expected IDLE after reset, got $state"
fi

# Summary
echo ""
echo "=== Results: $pass passed, $fail failed ==="
if [ "$fail" -gt 0 ]; then
  exit 1
fi
