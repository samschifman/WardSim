// SPDX-License-Identifier: Apache-2.0
import { Divider, Stack, Title } from "@mantine/core";

import { MetricsBar } from "../components/MetricsBar";
import { SimControls } from "../components/SimControls";
import { StateBadge } from "../components/StateBadge";
import { Timeline } from "../components/Timeline";
import { useClock } from "../hooks/useClock";
import { useEventStream } from "../hooks/useEventStream";
import { useMetrics } from "../hooks/useMetrics";
import { useScenarios } from "../hooks/useScenarios";
import { useSimState } from "../hooks/useSimState";

export function DashboardPage() {
  const { data: simState, refresh: refreshState } = useSimState();
  const { data: clock } = useClock();
  const { data: metrics } = useMetrics();
  const { scenarios } = useScenarios();
  const { events, connected, clear } = useEventStream();

  const state = simState?.state ?? "IDLE";

  return (
    <Stack gap="lg">
      <Title order={2}>Dashboard</Title>
      <StateBadge state={state} />
      <SimControls
        state={state}
        scenarios={scenarios}
        clock={clock}
        onAction={refreshState}
      />
      <Divider />
      <MetricsBar metrics={metrics} />
      <Divider />
      <Timeline events={events} connected={connected} onClear={clear} />
    </Stack>
  );
}
