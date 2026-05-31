// SPDX-License-Identifier: Apache-2.0
import { Badge, Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { MedicationRequest } from "./types";

export function MedicationsSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<MedicationRequest>(
    "MedicationRequest",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No known medications</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Medication</Table.Th>
          <Table.Th>Status</Table.Th>
          <Table.Th>Dosage</Table.Th>
          <Table.Th>Date</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((m, i) => (
          <Table.Tr key={m.id ?? i}>
            <Table.Td>
              {m.medicationCodeableConcept?.text ??
                m.medicationCodeableConcept?.coding?.[0]?.display ??
                "—"}
            </Table.Td>
            <Table.Td>
              <Badge size="sm" variant="light">
                {m.status ?? "—"}
              </Badge>
            </Table.Td>
            <Table.Td>
              {m.dosageInstruction?.[0]?.text ?? "—"}
            </Table.Td>
            <Table.Td>{m.authoredOn ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
