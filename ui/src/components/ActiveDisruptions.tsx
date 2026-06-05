// SPDX-License-Identifier: Apache-2.0
import { Alert, Stack, Text, Title } from "@mantine/core";

import { useDataVersion } from "../context/SimContext";
import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import type { FhirResource } from "../fhir/useFhirSearch";

interface Flag extends FhirResource {
  status?: string;
  code?: { text?: string; coding?: { code?: string }[] };
  subject?: { reference?: string; display?: string };
}

export function ActiveDisruptions() {
  const dv = useDataVersion();
  const { data: allFlags } = useFhirSearchParams<Flag>(
    "Flag",
    { _count: "50" },
    dv,
  );

  const flags = allFlags.filter((f) => f.status === "active");

  if (flags.length === 0) return null;

  return (
    <Stack gap="xs">
      <Title order={5}>Active Disruptions</Title>
      {flags.map((flag) => {
        const code =
          flag.code?.coding?.[0]?.code ?? flag.code?.text ?? "alert";
        const text = flag.code?.text ?? "Active flag";
        const patient = flag.subject?.display ?? flag.subject?.reference ?? "";

        return (
          <Alert
            key={flag.id}
            color="red"
            variant="light"
            title={code}
          >
            <Text size="sm">{text}</Text>
            {patient && (
              <Text size="xs" c="dimmed" mt={4}>
                Patient: {patient}
              </Text>
            )}
          </Alert>
        );
      })}
    </Stack>
  );
}
