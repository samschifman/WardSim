// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Table, Text } from "@mantine/core";

import { useDataVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Observation } from "./types";

function formatObsValue(o: Observation): string {
  if (o.valueQuantity) {
    return `${o.valueQuantity.value} ${o.valueQuantity.unit ?? ""}`.trim();
  }
  if (o.valueString) return o.valueString;
  if (o.component && o.component.length > 0) {
    return o.component
      .map(
        (c) =>
          `${c.code?.coding?.[0]?.display ?? ""}: ${c.valueQuantity?.value ?? "—"} ${c.valueQuantity?.unit ?? ""}`.trim(),
      )
      .join(" / ");
  }
  return "—";
}

export function VitalsSection({ patientId }: { patientId: string }) {
  const dv = useDataVersion();
  const { data, loading } = useFhirSearchParams<Observation>(
    "Observation",
    { patient: `Patient/${patientId}`, category: "vital-signs" },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No vitals recorded</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Vital Sign</Table.Th>
          <Table.Th>Value</Table.Th>
          <Table.Th>Date</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((o, i) => (
          <Table.Tr key={o.id ?? i}>
            <Table.Td>
              {o.code?.text ?? o.code?.coding?.[0]?.display ?? "—"}
            </Table.Td>
            <Table.Td>{formatObsValue(o)}</Table.Td>
            <Table.Td>{o.effectiveDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
