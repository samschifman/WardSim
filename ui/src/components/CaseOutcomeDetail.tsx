// SPDX-License-Identifier: Apache-2.0
import { Accordion, Badge, Group, Table, Text } from "@mantine/core";

import type { CaseOutcome, CaseOutcomeRecord } from "../types";

const OUTCOME_COLORS: Record<CaseOutcome, string> = {
  saved: "green",
  rescheduled: "yellow",
  cancelled: "red",
};

interface Props {
  outcomes: CaseOutcomeRecord[];
}

export function CaseOutcomeDetail({ outcomes }: Props) {
  if (outcomes.length === 0) return null;

  return (
    <Accordion variant="contained">
      <Accordion.Item value="case-outcomes">
        <Accordion.Control>
          <Group gap="xs">
            <Text fw={600} size="sm">
              Case Outcomes
            </Text>
            <Badge size="sm" variant="light">
              {outcomes.length} disrupted
            </Badge>
          </Group>
        </Accordion.Control>
        <Accordion.Panel>
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>Patient</Table.Th>
                <Table.Th>Outcome</Table.Th>
                <Table.Th>Delay</Table.Th>
                <Table.Th>Score</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {outcomes.map((o) => (
                <Table.Tr key={o.appointmentRef}>
                  <Table.Td>{o.patientName || o.appointmentRef}</Table.Td>
                  <Table.Td>
                    <Badge color={OUTCOME_COLORS[o.outcome]} size="sm">
                      {o.outcome}
                    </Badge>
                  </Table.Td>
                  <Table.Td>
                    {o.delayMinutes !== null
                      ? o.delayMinutes < 60
                        ? `${Math.round(o.delayMinutes)} min`
                        : o.delayMinutes < 1440
                          ? `${(o.delayMinutes / 60).toFixed(1)} hr`
                          : `${(o.delayMinutes / 1440).toFixed(1)} days`
                      : "—"}
                  </Table.Td>
                  <Table.Td>
                    <Text
                      fw={600}
                      c={
                        o.score >= 0.7
                          ? "green"
                          : o.score >= 0.3
                            ? "yellow"
                            : "red"
                      }
                    >
                      {(o.score * 100).toFixed(0)}%
                    </Text>
                  </Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
