// SPDX-License-Identifier: Apache-2.0
import { Alert, Divider, Stack, Title } from "@mantine/core";
import { useCallback, useState } from "react";

import { useSimContext } from "../context/SimContext";
import { CareTeamPanel } from "../scheduling/CareTeamPanel";
import { OrBoard } from "../scheduling/OrBoard";
import { OrTimeline } from "../scheduling/OrTimeline";
import { UtilizationHeatmap } from "../scheduling/UtilizationHeatmap";
import { startOfDayAt6 } from "../scheduling/utils";

export function SchedulingPage() {
  const { state } = useSimContext();

  const [visibleStart, setVisibleStart] = useState<number | null>(null);
  const [daysVisible, setDaysVisible] = useState(1);

  const effectiveStart = visibleStart ?? startOfDayAt6(new Date());

  const handleCellClick = useCallback(
    (dayStartMs: number) => {
      setVisibleStart(dayStartMs);
      setDaysVisible(1);
    },
    [],
  );

  return (
    <Stack gap="lg">
      <Title order={2}>Scheduling</Title>

      {state === "IDLE" && (
        <Alert variant="light" color="blue" title="No scenario loaded">
          Load and start a scenario from the Dashboard to populate scheduling
          data.
        </Alert>
      )}

      <OrBoard />
      <Divider />
      <OrTimeline
        visibleStart={visibleStart}
        daysVisible={daysVisible}
        onVisibleStartChange={setVisibleStart}
        onDaysVisibleChange={setDaysVisible}
      />
      <Divider />
      <UtilizationHeatmap
        visibleStart={effectiveStart}
        daysVisible={daysVisible}
        onCellClick={handleCellClick}
      />
      <Divider />
      <CareTeamPanel />
    </Stack>
  );
}
