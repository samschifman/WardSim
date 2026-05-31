// SPDX-License-Identifier: Apache-2.0
import { Badge, Group, Paper, Text } from "@mantine/core";

import { useLoadVersion } from "../../context/SimContext";
import { useFhirSearchParams } from "../../fhir/useFhirSearchParams";
import type { AllergyIntolerance, Patient } from "./types";
import { formatAge, formatName, getMrn } from "./types";

const NKDA_CODE = "716186003";

function AllergyBadges({ patientId }: { patientId: string }) {
  const dv = useLoadVersion();
  const { data } = useFhirSearchParams<AllergyIntolerance>(
    "AllergyIntolerance",
    { patient: `Patient/${patientId}` },
    dv,
  );

  if (data.length === 0) return null;

  const isNkda = data.some(
    (a) => a.code?.coding?.[0]?.code === NKDA_CODE,
  );

  if (isNkda) {
    return (
      <Badge color="green" variant="filled" size="sm">
        NKDA
      </Badge>
    );
  }

  return (
    <Group gap={4}>
      {data.map((a, i) => {
        const name =
          a.code?.text ?? a.code?.coding?.[0]?.display ?? "Unknown";
        return (
          <Badge
            key={a.id ?? i}
            color={a.criticality === "high" ? "red" : "orange"}
            variant="filled"
            size="sm"
          >
            {name}
          </Badge>
        );
      })}
    </Group>
  );
}

export function PatientBanner({ patient }: { patient: Patient }) {
  return (
    <Paper p="sm" withBorder bg="var(--mantine-color-blue-0)">
      <Group gap="lg" align="flex-start">
        <div>
          <Text fw={700} size="lg">
            {formatName(patient)}
          </Text>
          <Text size="xs" c="var(--mantine-color-gray-7)">
            MRN: {getMrn(patient)}
          </Text>
        </div>
        <div>
          <Text size="sm">DOB: {patient.birthDate ?? "—"}</Text>
          <Text size="xs" c="var(--mantine-color-gray-7)">
            Gender: {patient.gender ?? "—"}
          </Text>
        </div>
        <Text size="sm">Age: {formatAge(patient.birthDate)}</Text>
        <div>
          <Text size="xs" c="dimmed" mb={2}>
            Allergies:
          </Text>
          <AllergyBadges patientId={patient.id!} />
        </div>
      </Group>
    </Paper>
  );
}
