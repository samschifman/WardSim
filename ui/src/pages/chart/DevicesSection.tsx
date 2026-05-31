// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Device } from "./types";

export function DevicesSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Device>(
    "Device",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0) return <Text c="dimmed">No devices found</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Type</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Manufacturer</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((d, i) => (
          <Table.Tr key={d.id ?? i}>
            <Table.Td>
              {d.type?.text ?? d.type?.coding?.[0]?.display ?? "—"}
            </Table.Td>
            <Table.Td>{d.status ?? "—"}</Table.Td>
            <Table.Td>{d.manufacturer ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
