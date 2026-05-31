// SPDX-License-Identifier: Apache-2.0
import { Badge, Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Immunization } from "./types";

export function ImmunizationsSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Immunization>(
    "Immunization",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No immunizations recorded</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Vaccine</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Date</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((im, i) => (
          <Table.Tr key={im.id ?? i}>
            <Table.Td>
              {im.vaccineCode?.text ??
                im.vaccineCode?.coding?.[0]?.display ??
                "—"}
            </Table.Td>
            <Table.Td>
              <Badge size="sm" variant="light">
                {im.status ?? "—"}
              </Badge>
            </Table.Td>
            <Table.Td>{im.occurrenceDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
