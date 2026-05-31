// SPDX-License-Identifier: Apache-2.0
import { Badge, Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { ResourceLink } from "../../fhir/ResourceLink";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Appointment } from "./types";

export function AppointmentsSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Appointment>(
    "Appointment",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No appointments found</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Status</Table.Th>
          <Table.Th>Start</Table.Th>
          <Table.Th>Type</Table.Th>
          <Table.Th>Link</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((a, i) => (
          <Table.Tr key={a.id ?? i}>
            <Table.Td>
              <Badge size="sm" variant="light">
                {a.status ?? "—"}
              </Badge>
            </Table.Td>
            <Table.Td>{a.start ?? "—"}</Table.Td>
            <Table.Td>
              {a.serviceType?.[0]?.text ??
                a.serviceType?.[0]?.coding?.[0]?.display ??
                a.description ??
                "—"}
            </Table.Td>
            <Table.Td>
              <ResourceLink
                reference={`Appointment/${a.id}`}
                display="View"
              />
            </Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
