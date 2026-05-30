// SPDX-License-Identifier: Apache-2.0
import { Button, Group, NumberInput, Select } from "@mantine/core";
import { notifications } from "@mantine/notifications";

import { factorToPresetValue, SPEED_PRESETS } from "./speedPresets";
import { useState } from "react";

import * as api from "../api/client";
import { useSimContext } from "../context/SimContext";
import type { RunState } from "../types";

export function formatScenarioName(id: string): string {
  return id
    .replace(/[-_]/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

interface Props {
  scenarios: string[];
  state: RunState;
  onLoaded?: () => void;
}

export function ScenarioPicker({ scenarios, state, onLoaded }: Props) {
  const { picker, setPicker } = useSimContext();
  const [loading, setLoading] = useState(false);
  const disabled = state !== "IDLE";

  const handleLoad = () => {
    if (!picker.selected) return;
    setLoading(true);
    setPicker({ loaded: false });
    api
      .selectScenario(picker.selected, {
        factor: typeof picker.factor === "number" ? picker.factor : Number(picker.factor) || undefined,
        rngSeed: typeof picker.rngSeed === "number" ? picker.rngSeed : undefined,
      })
      .then(() => {
        setPicker({ loaded: true });
        onLoaded?.();
      })
      .catch((err: unknown) => {
        notifications.show({
          title: "Failed to load scenario",
          message: err instanceof Error ? err.message : String(err),
          color: "red",
        });
      })
      .finally(() => setLoading(false));
  };

  return (
    <Group>
      <Select
        label="Scenario"
        placeholder="Pick a scenario"
        data={scenarios.map((s) => ({ value: s, label: formatScenarioName(s) }))}
        value={picker.selected}
        onChange={(v) => {
          setPicker({ selected: v, loaded: false });
        }}
        disabled={disabled}
      />
      <Select
        label="Speed"
        data={SPEED_PRESETS}
        value={factorToPresetValue(typeof picker.factor === "number" ? picker.factor : 60)}
        onChange={(v) => setPicker({ factor: v ? Number(v) : 60 })}
        disabled={disabled}
        w={180}
      />
      <NumberInput
        label="Random Seed"
        placeholder="Seed"
        value={picker.rngSeed}
        onChange={(v) => setPicker({ rngSeed: v })}
        disabled={disabled}
        w={100}
      />
      <Button
        onClick={handleLoad}
        loading={loading}
        disabled={disabled || !picker.selected}
        color={picker.loaded ? "teal" : "blue"}
        mt="xl"
      >
        {picker.loaded ? "Loaded" : "Load"}
      </Button>
    </Group>
  );
}
