// SPDX-License-Identifier: Apache-2.0
import { Divider, Stack, Title } from "@mantine/core";

import { SimControls } from "../components/SimControls";
import { StateBadge } from "../components/StateBadge";
import { Timeline } from "../components/Timeline";
import { useSimContext } from "../context/SimContext";

/**
 * Run controls, the clock and the event stream. Nothing here knows what kind of hospital is
 * running: what a run measures is in its bundle, and the record is on the EHR pages.
 */
export function DashboardPage() {
  const {
    state,
    clock,
    manifests,
    selectedRun,
    events,
    connected,
    clearEvents,
    refreshState,
  } = useSimContext();

  return (
    <Stack gap="lg">
      <Title order={2}>
        Dashboard{selectedRun ? ` — ${selectedRun}` : ""}
      </Title>
      <StateBadge state={state} />
      <SimControls
        state={state}
        manifests={manifests}
        clock={clock}
        onAction={refreshState}
      />
      <Divider />
      <Timeline events={events} connected={connected} onClear={clearEvents} />
    </Stack>
  );
}
