// SPDX-License-Identifier: Apache-2.0
import { Accordion, Badge, Group, Table, Text } from "@mantine/core";
import dayjs from "dayjs";
import { useEffect, useRef, useState } from "react";

import type { RunScorecard } from "../types";

interface Props {
  scenarioId: string | null;
}

export function RunComparison({ scenarioId }: Props) {
  const [scorecards, setScorecards] = useState<RunScorecard[]>([]);
  const abortRef = useRef<AbortController>();

  useEffect(() => {
    if (!scenarioId) return;
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;

    fetch(
      `/api/sim/scorecards?scenario=${encodeURIComponent(scenarioId)}&limit=20`,
      { signal: ctrl.signal },
    )
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data && !ctrl.signal.aborted) {
          setScorecards(data.scorecards ?? []);
        }
      })
      .catch(() => {});

    return () => ctrl.abort();
  }, [scenarioId]);

  if (scorecards.length === 0) return null;

  const bestScore = Math.max(...scorecards.map((s) => s.runScore));

  return (
    <Accordion variant="contained">
      <Accordion.Item value="run-comparison">
        <Accordion.Control>
          <Group gap="xs">
            <Text fw={600} size="sm">
              Run History
            </Text>
            <Badge size="sm" variant="light">
              {scorecards.length} runs
            </Badge>
          </Group>
        </Accordion.Control>
        <Accordion.Panel>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Date</Table.Th>
                <Table.Th>Run Score</Table.Th>
                <Table.Th>Saved</Table.Th>
                <Table.Th>Rescheduled</Table.Th>
                <Table.Th>Cancelled</Table.Th>
                <Table.Th>Utilization</Table.Th>
                <Table.Th>Turnover</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {scorecards.map((s) => {
                const m = s.finalMetrics;
                const saved =
                  m.caseOutcomes?.filter((o) => o.outcome === "saved").length ??
                  0;
                const rescheduled =
                  m.caseOutcomes?.filter((o) => o.outcome === "rescheduled")
                    .length ?? 0;
                const cancelled =
                  m.caseOutcomes?.filter((o) => o.outcome === "cancelled")
                    .length ?? 0;
                const isBest = s.runScore === bestScore;

                return (
                  <Table.Tr key={s.runId}>
                    <Table.Td>
                      {dayjs(s.completedAt).format("MMM D, HH:mm")}
                    </Table.Td>
                    <Table.Td>
                      <Text
                        fw={isBest ? 700 : 400}
                        c={
                          s.runScore >= 0.7
                            ? "green"
                            : s.runScore >= 0.3
                              ? "yellow"
                              : "red"
                        }
                      >
                        {(s.runScore * 100).toFixed(0)}%
                        {isBest && scorecards.length > 1 && " ★"}
                      </Text>
                    </Table.Td>
                    <Table.Td>{saved}</Table.Td>
                    <Table.Td>{rescheduled}</Table.Td>
                    <Table.Td>{cancelled}</Table.Td>
                    <Table.Td>
                      {m.utilizationPct !== null
                        ? `${m.utilizationPct.toFixed(0)}%`
                        : "—"}
                    </Table.Td>
                    <Table.Td>
                      {m.turnoverMinAvg !== null
                        ? `${m.turnoverMinAvg.toFixed(0)} min`
                        : "—"}
                    </Table.Td>
                  </Table.Tr>
                );
              })}
            </Table.Tbody>
          </Table>
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
