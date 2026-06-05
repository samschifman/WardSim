// SPDX-License-Identifier: Apache-2.0
import { Alert, Divider, Stack, Title } from "@mantine/core";
import { useCallback, useMemo, useState } from "react";

import { useSimContext } from "../context/SimContext";
import { CareTeamPanel } from "../scheduling/CareTeamPanel";
import { OrBoard } from "../scheduling/OrBoard";
import { OrTimeline } from "../scheduling/OrTimeline";
import { UtilizationHeatmap } from "../scheduling/UtilizationHeatmap";
import { MS_PER_DAY, startOfDayAt6 } from "../scheduling/utils";

export function SchedulingPage() {
  const { state, clock } = useSimContext();

  const [visibleStart, setVisibleStart] = useState<number | null>(null);
  const [daysVisible, setDaysVisible] = useState(1);

  const effectiveStart = visibleStart ?? startOfDayAt6(new Date());
  const effectiveEnd = useMemo(
    () => effectiveStart + daysVisible * MS_PER_DAY,
    [effectiveStart, daysVisible],
  );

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
        simTime={clock?.simTime}
      />
      <Divider />
      <UtilizationHeatmap
        visibleStart={effectiveStart}
        daysVisible={daysVisible}
        onCellClick={handleCellClick}
      />
      <Divider />
      <CareTeamPanel visibleStart={effectiveStart} visibleEnd={effectiveEnd} />
    </Stack>
  );
}
