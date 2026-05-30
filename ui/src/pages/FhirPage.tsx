// SPDX-License-Identifier: Apache-2.0
import { Stack, Tabs, Title } from "@mantine/core";

import { AppointmentView } from "../fhir/AppointmentView";
import { DeviceView } from "../fhir/DeviceView";
import { PatientView } from "../fhir/PatientView";

export function FhirPage() {
  return (
    <Stack gap="lg">
      <Title order={2}>FHIR Resources</Title>
      <Tabs defaultValue="patient">
        <Tabs.List>
          <Tabs.Tab value="patient">Patient</Tabs.Tab>
          <Tabs.Tab value="appointment">Appointment</Tabs.Tab>
          <Tabs.Tab value="device">Device</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="patient" pt="md">
          <PatientView />
        </Tabs.Panel>
        <Tabs.Panel value="appointment" pt="md">
          <AppointmentView />
        </Tabs.Panel>
        <Tabs.Panel value="device" pt="md">
          <DeviceView />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
