// SPDX-License-Identifier: Apache-2.0
import { Alert, Button, Group, Stack, Tabs, Title } from "@mantine/core";
import { useCallback, useState } from "react";

import { useLoadVersion, useSimContext } from "../context/SimContext";
import { AppointmentView } from "../fhir/AppointmentView";
import { LocationView } from "../fhir/LocationView";
import { PatientView } from "../fhir/PatientView";

export function EhrPage() {
  const { state } = useSimContext();
  const loadVersion = useLoadVersion();
  const [refreshKey, setRefreshKey] = useState(0);
  const combinedKey = refreshKey + loadVersion;

  const handleRefresh = useCallback(() => {
    setRefreshKey((k) => k + 1);
  }, []);

  return (
    <Stack gap="lg">
      <Group justify="space-between">
        <Title order={2}>Electronic Health Record</Title>
        <Button size="xs" variant="light" onClick={handleRefresh}>
          Refresh
        </Button>
      </Group>

      {state === "IDLE" && (
        <Alert variant="light" color="blue" title="No scenario loaded">
          Load and start a scenario from the Dashboard to populate EHR data.
        </Alert>
      )}

      <Tabs defaultValue="patient">
        <Tabs.List>
          <Tabs.Tab value="patient">Patient</Tabs.Tab>
          <Tabs.Tab value="appointment">Appointment</Tabs.Tab>
          <Tabs.Tab value="location">Location</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="patient" pt="md">
          <PatientView refreshKey={combinedKey} />
        </Tabs.Panel>
        <Tabs.Panel value="appointment" pt="md">
          <AppointmentView refreshKey={combinedKey} />
        </Tabs.Panel>
        <Tabs.Panel value="location" pt="md">
          <LocationView refreshKey={combinedKey} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
