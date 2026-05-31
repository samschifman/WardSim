// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { Observation } from "./types";

function formatRange(o: Observation): string {
  const r = o.referenceRange?.[0];
  if (!r) return "—";
  const low = r.low?.value;
  const high = r.high?.value;
  if (low != null && high != null) return `${low}–${high}`;
  if (low != null) return `>${low}`;
  if (high != null) return `<${high}`;
  return "—";
}

export function LabsSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Observation>(
    "Observation",
    { patient: `Patient/${patientId}`, category: "laboratory" },
    dv,
  );

  if (loading) return <Skeleton height={100} />;
  if (data.length === 0)
    return <Text c="dimmed">No lab results</Text>;

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>Test</Table.Th>
          <Table.Th>Value</Table.Th>
          <Table.Th>Reference Range</Table.Th>
          <Table.Th>Date</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {data.map((o, i) => (
          <Table.Tr key={o.id ?? i}>
            <Table.Td>
              {o.code?.text ?? o.code?.coding?.[0]?.display ?? "—"}
            </Table.Td>
            <Table.Td>
              {o.valueQuantity
                ? `${o.valueQuantity.value} ${o.valueQuantity.unit ?? ""}`
                : o.valueString ?? "—"}
            </Table.Td>
            <Table.Td>{formatRange(o)}</Table.Td>
            <Table.Td>{o.effectiveDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
