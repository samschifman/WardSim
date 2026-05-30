// SPDX-License-Identifier: Apache-2.0
import { Divider, Stack } from "@mantine/core";

import { useSimContext } from "../context/SimContext";
import type { ClockResponse, RunState } from "../types";
import { SpeedSelect } from "./SpeedSelect";
import { ControlButtons } from "./ControlButtons";
import { ScenarioPicker } from "./ScenarioPicker";

interface Props {
  state: RunState;
  scenarios: string[];
  clock: ClockResponse | null;
  onAction?: () => void;
}

export function SimControls({ state, scenarios, clock, onAction }: Props) {
  const {
    scenarioLoaded,
    setScenarioLoaded,
    resetPicker,
    clearEvents,
    bumpDataVersion,
  } = useSimContext();

  const handleLoaded = () => {
    setScenarioLoaded(true);
    onAction?.();
  };

  const handleAction = () => {
    onAction?.();
  };

  const handleStart = () => {
    bumpDataVersion();
  };

  const handleClear = () => {
    setScenarioLoaded(false);
    resetPicker();
    clearEvents();
    bumpDataVersion();
    onAction?.();
  };

  return (
    <Stack gap="md">
      <ScenarioPicker
        scenarios={scenarios}
        state={state}
        onLoaded={handleLoaded}
      />
      <ControlButtons
        state={state}
        scenarioLoaded={scenarioLoaded}
        onAction={handleAction}
        onStart={handleStart}
        onReset={() => setScenarioLoaded(false)}
        onClear={handleClear}
      />
      <Divider />
      <SpeedSelect clock={clock} />
    </Stack>
  );
}
