// SPDX-License-Identifier: Apache-2.0
import { Divider, Stack } from "@mantine/core";

import { useSimContext } from "../context/SimContext";
import type { ClockResponse, RunManifestSummary, RunState } from "../types";
import { ControlButtons } from "./ControlButtons";
import { RunPicker } from "./RunPicker";
import { SpeedSelect } from "./SpeedSelect";

interface Props {
  state: RunState;
  manifests: RunManifestSummary[];
  clock: ClockResponse | null;
  onAction?: () => void;
}

export function SimControls({ state, manifests, clock, onAction }: Props) {
  const { selectedRun, setSelectedRun, clearEvents, bumpDataVersion } = useSimContext();

  const handleClear = () => {
    setSelectedRun(null);
    clearEvents();
    bumpDataVersion();
    onAction?.();
  };

  return (
    <Stack gap="md">
      <RunPicker
        manifests={manifests}
        state={state}
        selected={selectedRun}
        onSelect={setSelectedRun}
        onCreated={onAction}
      />
      <ControlButtons state={state} onAction={onAction} onClear={handleClear} />
      <Divider />
      <SpeedSelect clock={clock} />
    </Stack>
  );
}
