#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Run lever run sets one after another: scripts/levers/run_queue.sh <name>...
for name in "$@"; do "$(dirname "$0")/run_lever.sh" "$name" || echo "$name FAILED"; done
