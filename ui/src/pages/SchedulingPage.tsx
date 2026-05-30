// SPDX-License-Identifier: Apache-2.0
import { Alert, Divider, Stack, Title } from "@mantine/core";

import { useSimContext } from "../context/SimContext";
import { CareTeamPanel } from "../scheduling/CareTeamPanel";
import { OrBoard } from "../scheduling/OrBoard";
import { OrTimeline } from "../scheduling/OrTimeline";
import { UtilizationHeatmap } from "../scheduling/UtilizationHeatmap";

export function SchedulingPage() {
  const { state } = useSimContext();

  return (
    <Stack gap="lg">
      <Title order={2}>Scheduling</Title>

      {state === "IDLE" && (
        <Alert variant="light" color="blue" title="No scenario loaded">
          Load and start a scenario from the Dashboard to populate scheduling data.
        </Alert>
      )}

      <OrBoard />
      <Divider />
      <OrTimeline />
      <Divider />
      <UtilizationHeatmap />
      <Divider />
      <CareTeamPanel />
    </Stack>
  );
}
