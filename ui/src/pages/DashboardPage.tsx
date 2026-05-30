// SPDX-License-Identifier: Apache-2.0
import { Divider, Stack, Title } from "@mantine/core";

import { MetricsBar } from "../components/MetricsBar";
import { formatScenarioName } from "../components/ScenarioPicker";
import { SimControls } from "../components/SimControls";
import { StateBadge } from "../components/StateBadge";
import { Timeline } from "../components/Timeline";
import { useSimContext } from "../context/SimContext";

export function DashboardPage() {
  const {
    state,
    clock,
    metrics,
    scenarios,
    events,
    connected,
    clearEvents,
    refreshState,
    picker,
  } = useSimContext();

  const scenarioLabel = picker.selected
    ? formatScenarioName(picker.selected)
    : null;

  return (
    <Stack gap="lg">
      <Title order={2}>
        Dashboard{scenarioLabel ? ` — ${scenarioLabel}` : ""}
      </Title>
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
      <Timeline events={events} connected={connected} onClear={clearEvents} />
    </Stack>
  );
}
