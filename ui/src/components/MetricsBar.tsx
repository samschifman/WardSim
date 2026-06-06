// SPDX-License-Identifier: Apache-2.0
import { Badge, Group, Paper, Stack, Text } from "@mantine/core";

import type { CaseStatus, MetricsSnapshot } from "../types";

const CASE_STATUS_COLORS: Record<CaseStatus, string> = {
  on_track: "green",
  at_risk: "yellow",
  delayed: "orange",
  saved: "teal",
  cancelled: "red",
};

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <Paper p="sm" withBorder radius="sm" miw={120}>
      <Stack gap={2}>
        <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
          {label}
        </Text>
        <Text size="lg" fw={700}>
          {value}
        </Text>
      </Stack>
    </Paper>
  );
}

interface Props {
  metrics: MetricsSnapshot | null;
}

export function MetricsBar({ metrics }: Props) {
  if (!metrics) return <Text size="sm">No metrics available</Text>;

  return (
    <Group>
      <StatCard
        label="1st Case On Time"
        value={
          metrics.firstCaseOnTime === null
            ? "—"
            : metrics.firstCaseOnTime
              ? "Yes"
              : "No"
        }
      />
      <Paper p="sm" withBorder radius="sm" miw={120}>
        <Stack gap={2}>
          <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
            Run Score
          </Text>
          <Text
            size="lg"
            fw={700}
            c={
              metrics.runScore === null
                ? undefined
                : metrics.runScore >= 0.7
                  ? "green"
                  : metrics.runScore >= 0.3
                    ? "yellow"
                    : "red"
            }
          >
            {metrics.runScore !== null
              ? `${(metrics.runScore * 100).toFixed(0)}%`
              : "—"}
          </Text>
        </Stack>
      </Paper>
      <StatCard
        label="Cancellations"
        value={String(metrics.cancellations)}
      />
      <StatCard
        label="Utilization"
        value={
          metrics.utilizationPct !== null
            ? `${metrics.utilizationPct.toFixed(0)}%`
            : "—"
        }
      />
      <StatCard
        label="Turnover Avg"
        value={
          metrics.turnoverMinAvg !== null
            ? `${metrics.turnoverMinAvg.toFixed(0)} min`
            : "—"
        }
      />
      <Paper p="sm" withBorder radius="sm" miw={120}>
        <Stack gap={2}>
          <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
            Case Status
          </Text>
          <Badge
            color={CASE_STATUS_COLORS[metrics.caseStatus]}
            variant="filled"
            size="lg"
          >
            {metrics.caseStatus.replace("_", " ")}
          </Badge>
        </Stack>
      </Paper>
    </Group>
  );
}
