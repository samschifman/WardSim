// SPDX-License-Identifier: Apache-2.0
import { Badge, Skeleton, Table, Text } from "@mantine/core";

import { useDataVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Procedure } from "./types";
import { getCodeDisplay } from "./types";

export function ProceduresSection({ patientId }: { patientId: string }) {
  const dv = useDataVersion();
  const { data, loading } = useFhirSearchParams<Procedure>(
    "Procedure",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No past procedures</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Procedure</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Date</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((p, i) => (
          <Table.Tr key={p.id ?? i}>
            <Table.Td>{getCodeDisplay(p)}</Table.Td>
            <Table.Td>
              <Badge size="sm" variant="light">
                {p.status ?? "—"}
              </Badge>
            </Table.Td>
            <Table.Td>
              {p.performedDateTime ??
                p.performedPeriod?.start ??
                "—"}
            </Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
