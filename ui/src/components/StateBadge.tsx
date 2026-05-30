// SPDX-License-Identifier: Apache-2.0
import { Badge } from "@mantine/core";

import type { RunState } from "../types";

const STATE_COLORS: Record<RunState, string> = {
  IDLE: "gray",
  SEEDING: "yellow",
  RUNNING: "green",
  PAUSED: "orange",
  COMPLETED: "blue",
  STOPPED: "red",
};

export function StateBadge({ state }: { state: RunState }) {
  return (
    <Badge color={STATE_COLORS[state]} variant="filled" size="lg">
      {state}
    </Badge>
  );
}
