#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Rebuild and restart all WardSim containers with fresh volumes.
set -euo pipefail

COMPOSE_FILE="$(git rev-parse --show-toplevel)/deploy/compose/compose.yaml"

if command -v podman &>/dev/null; then
  COMPOSE="podman compose"
elif command -v docker &>/dev/null; then
  COMPOSE="docker compose"
else
  echo "Error: neither podman nor docker is installed." >&2
  exit 1
fi

$COMPOSE -f "$COMPOSE_FILE" down -v
$COMPOSE -f "$COMPOSE_FILE" build
$COMPOSE -f "$COMPOSE_FILE" up -d
$COMPOSE -f "$COMPOSE_FILE" ps
