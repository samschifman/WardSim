// SPDX-License-Identifier: Apache-2.0
import { Badge, Group, Text } from "@mantine/core";

import type { CaseStatus, MetricsSnapshot } from "../types";

const CASE_STATUS_COLORS: Record<CaseStatus, string> = {
  on_track: "green",
  at_risk: "yellow",
  delayed: "orange",
  saved: "teal",
  cancelled: "red",
};

interface Props {
  metrics: MetricsSnapshot | null;
}

export function MetricsBar({ metrics }: Props) {
  if (!metrics) return <Text size="sm">No metrics available</Text>;

  return (
    <Group>
      <Text size="sm">
        1st case on time:{" "}
        {metrics.firstCaseOnTime === null
          ? "—"
          : metrics.firstCaseOnTime
            ? "Yes"
            : "No"}
      </Text>
      <Text size="sm">Cancellations: {metrics.cancellations}</Text>
      <Text size="sm">
        Utilization:{" "}
        {metrics.utilizationPct !== null
          ? `${metrics.utilizationPct.toFixed(0)}%`
          : "—"}
      </Text>
      <Text size="sm">
        Turnover avg:{" "}
        {metrics.turnoverMinAvg !== null
          ? `${metrics.turnoverMinAvg.toFixed(0)} min`
          : "—"}
      </Text>
      <Badge
        color={CASE_STATUS_COLORS[metrics.caseStatus]}
        variant="filled"
      >
        {metrics.caseStatus.replace("_", " ")}
      </Badge>
    </Group>
  );
}
