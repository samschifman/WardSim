// SPDX-License-Identifier: Apache-2.0
import { Badge, Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Condition } from "./types";
import { getCodeDisplay } from "./types";

export function ConditionsSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Condition>(
    "Condition",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No known problems</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Problem</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Onset</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((c, i) => (
          <Table.Tr key={c.id ?? i}>
            <Table.Td>{getCodeDisplay(c)}</Table.Td>
            <Table.Td>
              <Badge size="sm" variant="light">
                {c.clinicalStatus?.coding?.[0]?.code ?? "—"}
              </Badge>
            </Table.Td>
            <Table.Td>{c.onsetDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
