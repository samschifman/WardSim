// SPDX-License-Identifier: Apache-2.0
import { Button, Group, NumberInput, Select } from "@mantine/core";
import { useState } from "react";

import * as api from "../api/client";
import { useSimContext } from "../context/SimContext";
import type { RunState } from "../types";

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
        factor: typeof picker.factor === "number" ? picker.factor : undefined,
        rngSeed: typeof picker.rngSeed === "number" ? picker.rngSeed : undefined,
      })
      .then(() => {
        setPicker({ loaded: true });
        onLoaded?.();
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  return (
    <Group>
      <Select
        label="Scenario"
        placeholder="Pick a scenario"
        data={scenarios}
        value={picker.selected}
        onChange={(v) => {
          setPicker({ selected: v, loaded: false });
        }}
        disabled={disabled}
      />
      <NumberInput
        label="Factor"
        placeholder="Speed"
        value={picker.factor}
        onChange={(v) => setPicker({ factor: v })}
        disabled={disabled}
        min={1}
        w={100}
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
