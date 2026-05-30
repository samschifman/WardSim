// SPDX-License-Identifier: Apache-2.0
import { Button, Group, NumberInput, Select } from "@mantine/core";
import { useState } from "react";

import * as api from "../api/client";
import type { RunState } from "../types";

interface Props {
  scenarios: string[];
  state: RunState;
  onLoaded?: () => void;
}

export function ScenarioPicker({ scenarios, state, onLoaded }: Props) {
  const [selected, setSelected] = useState<string | null>(null);
  const [factor, setFactor] = useState<number | string>("");
  const [rngSeed, setRngSeed] = useState<number | string>("");
  const [loading, setLoading] = useState(false);
  const disabled = state !== "IDLE";

  const handleLoad = () => {
    if (!selected) return;
    setLoading(true);
    api
      .selectScenario(selected, {
        factor: typeof factor === "number" ? factor : undefined,
        rngSeed: typeof rngSeed === "number" ? rngSeed : undefined,
      })
      .then(() => onLoaded?.())
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  return (
    <Group>
      <Select
        label="Scenario"
        placeholder="Pick a scenario"
        data={scenarios}
        value={selected}
        onChange={setSelected}
        disabled={disabled}
      />
      <NumberInput
        label="Factor"
        placeholder="Speed"
        value={factor}
        onChange={setFactor}
        disabled={disabled}
        min={1}
        w={100}
      />
      <NumberInput
        label="RNG Seed"
        placeholder="Seed"
        value={rngSeed}
        onChange={setRngSeed}
        disabled={disabled}
        w={100}
      />
      <Button
        onClick={handleLoad}
        loading={loading}
        disabled={disabled || !selected}
        mt="xl"
      >
        Load
      </Button>
    </Group>
  );
}
