// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Observation } from "./types";

function formatObsValue(o: Observation): string {
  if (o.valueQuantity) {
    return `${o.valueQuantity.value} ${o.valueQuantity.unit ?? ""}`.trim();
  }
  if (o.valueString) return o.valueString;
  if (o.component && o.component.length > 0) {
    const values = o.component.map((c) => `${c.valueQuantity?.value ?? "—"}`).join(" / ");
    const unit = o.component[0]?.valueQuantity?.unit;
    return unit ? `${values} ${unit}` : values;
  }
  return "—";
}

function formatVitalName(o: Observation): string {
  const raw = o.code?.text ?? o.code?.coding?.[0]?.display ?? "—";
  if (raw.toLowerCase().includes("blood pressure")) return "Blood pressure";
  return raw;
}

export function VitalsSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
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
            <Table.Td>{formatVitalName(o)}</Table.Td>
            <Table.Td>{formatObsValue(o)}</Table.Td>
            <Table.Td>{o.effectiveDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
