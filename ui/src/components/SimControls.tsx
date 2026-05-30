// SPDX-License-Identifier: Apache-2.0
import { Divider, Stack } from "@mantine/core";
import { useState } from "react";

import type { ClockResponse, RunState } from "../types";
import { ClockSlider } from "./ClockSlider";
import { ControlButtons } from "./ControlButtons";
import { ScenarioPicker } from "./ScenarioPicker";

interface Props {
  state: RunState;
  scenarios: string[];
  clock: ClockResponse | null;
  onAction?: () => void;
}

export function SimControls({ state, scenarios, clock, onAction }: Props) {
  const [scenarioLoaded, setScenarioLoaded] = useState(false);

  const handleLoaded = () => {
    setScenarioLoaded(true);
    onAction?.();
  };

  const handleAction = () => {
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
      />
      <Divider />
      <ClockSlider clock={clock} />
    </Stack>
  );
}
