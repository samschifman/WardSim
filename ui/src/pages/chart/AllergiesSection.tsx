// SPDX-License-Identifier: Apache-2.0
import { Badge, Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { AllergyIntolerance } from "./types";

export function AllergiesSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<AllergyIntolerance>(
    "AllergyIntolerance",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No known allergies</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Substance</Table.Th>
          <Table.Th>Category</Table.Th>
          <Table.Th>Criticality</Table.Th>
          <Table.Th>Reaction</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((a, i) => (
          <Table.Tr key={a.id ?? i}>
            <Table.Td>
              {a.code?.text ?? a.code?.coding?.[0]?.display ?? "—"}
            </Table.Td>
            <Table.Td>{a.category?.[0] ?? "—"}</Table.Td>
            <Table.Td>
              <Badge
                size="sm"
                variant="light"
                color={a.criticality === "high" ? "red" : "gray"}
              >
                {a.criticality ?? "—"}
              </Badge>
            </Table.Td>
            <Table.Td>
              {a.reaction?.[0]?.manifestation?.[0]?.text ??
                a.reaction?.[0]?.manifestation?.[0]?.coding?.[0]?.display ??
                "—"}
            </Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
