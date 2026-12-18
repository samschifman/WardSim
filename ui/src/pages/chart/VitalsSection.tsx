// SPDX-License-Identifier: Apache-2.0
import { Skeleton, Table, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import { bedsideSearch, observationName, observationValue, shownObservations } from "./observations";
import type { Observation } from "./types";

export function VitalsSection({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data, loading } = useFhirSearchParams<Observation>(
    "Observation",
    bedsideSearch(patientId),
    dv,
  );

  const shown = shownObservations(data);
  if (loading) return <Skeleton height={100} />;
  if (shown.length === 0)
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
        {shown.map((o, i) => (
          <Table.Tr key={o.id ?? i}>
            <Table.Td>{observationName(o)}</Table.Td>
            <Table.Td>{observationValue(o)}</Table.Td>
            <Table.Td>{o.effectiveDateTime ?? "—"}</Table.Td>
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
