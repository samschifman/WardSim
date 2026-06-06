// SPDX-License-Identifier: Apache-2.0
import { Button, Divider, Stack, Title } from "@mantine/core";
import { useMemo, useState } from "react";

import { ActiveDisruptions } from "../components/ActiveDisruptions";
import { CaseOutcomeDetail } from "../components/CaseOutcomeDetail";
import { EventTimeline } from "../components/EventTimeline";
import { MetricsBar } from "../components/MetricsBar";
import { MetricsCharts } from "../components/MetricsCharts";
import { RunComparison } from "../components/RunComparison";
import { formatScenarioName } from "../components/formatScenarioName";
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

  const [showChart, setShowChart] = useState(false);
  const [highlightId, setHighlightId] = useState<string>();

  const scenarioLabel = picker.selected
    ? formatScenarioName(picker.selected)
    : null;

  const hasMetricsData = useMemo(
    () => events.some((e) => e.type === "metrics.updated"),
    [events],
  );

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
      {metrics && metrics.caseOutcomes && metrics.caseOutcomes.length > 0 && (
        <CaseOutcomeDetail outcomes={metrics.caseOutcomes} />
      )}
      {(state === "RUNNING" || state === "PAUSED") && <ActiveDisruptions />}
      {hasMetricsData && <MetricsCharts events={events} />}
      {(state === "COMPLETED" || state === "PAUSED") && (
        <RunComparison scenarioId={picker.selected} />
      )}
      <Divider />
      <Button
        size="xs"
        variant={showChart ? "filled" : "subtle"}
        onClick={() => setShowChart((v) => !v)}
        style={{ alignSelf: "flex-end" }}
      >
        {showChart ? "Hide chart" : "Event chart"}
      </Button>
      {showChart && events.length > 0 && (
        <EventTimeline events={events} onSelectEvent={setHighlightId} />
      )}
      <Timeline
        events={events}
        connected={connected}
        onClear={clearEvents}
        highlightId={highlightId}
      />
    </Stack>
  );
}
