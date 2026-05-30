// SPDX-License-Identifier: Apache-2.0
import { Alert, Button, Group, Stack, Tabs, Title } from "@mantine/core";
import { useCallback, useState } from "react";

import { useDataVersion, useSimContext } from "../context/SimContext";
import { AppointmentView } from "../fhir/AppointmentView";
import { DeviceView } from "../fhir/DeviceView";
import { PatientView } from "../fhir/PatientView";

export function FhirPage() {
  const { state } = useSimContext();
  const dataVersion = useDataVersion();
  const [refreshKey, setRefreshKey] = useState(0);
  const combinedKey = refreshKey + dataVersion;

  const handleRefresh = useCallback(() => {
    setRefreshKey((k) => k + 1);
  }, []);

  return (
    <Stack gap="lg">
      <Group justify="space-between">
        <Title order={2}>FHIR Resources</Title>
        <Button size="xs" variant="light" onClick={handleRefresh}>
          Refresh
        </Button>
      </Group>

      {state === "IDLE" && (
        <Alert variant="light" color="blue" title="No scenario loaded">
          Load and start a scenario from the Dashboard to populate FHIR resources.
        </Alert>
      )}

      <Tabs defaultValue="patient">
        <Tabs.List>
          <Tabs.Tab value="patient">Patient</Tabs.Tab>
          <Tabs.Tab value="appointment">Appointment</Tabs.Tab>
          <Tabs.Tab value="device">Device</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="patient" pt="md">
          <PatientView refreshKey={combinedKey} />
        </Tabs.Panel>
        <Tabs.Panel value="appointment" pt="md">
          <AppointmentView refreshKey={combinedKey} />
        </Tabs.Panel>
        <Tabs.Panel value="device" pt="md">
          <DeviceView refreshKey={combinedKey} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
