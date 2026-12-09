// SPDX-License-Identifier: Apache-2.0
import { Button, Group, NumberInput, Select, Text } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import { useState } from "react";

import * as api from "../api/client";
import type { RunManifestSummary, RunState } from "../types";

interface Props {
  manifests: RunManifestSummary[];
  state: RunState;
  selected: string | null;
  onSelect: (run: string | null) => void;
  onCreated?: () => void;
}

/** Choose a run manifest and create a run from it. The run is then started with Start. */
export function RunPicker({ manifests, state, selected, onSelect, onCreated }: Props) {
  const [seed, setSeed] = useState<number | string>("");
  const [creating, setCreating] = useState(false);
  const description = manifests.find((m) => m.run === selected)?.description;

  const create = () => {
    if (!selected) return;
    setCreating(true);
    api
      .createRun(selected, typeof seed === "number" ? { seed } : undefined)
      .then(() => setTimeout(() => onCreated?.(), 200))
      .catch((err: unknown) => {
        notifications.show({
          title: "Could not create the run",
          message: err instanceof Error ? err.message : String(err),
          color: "red",
        });
      })
      .finally(() => setCreating(false));
  };

  return (
    <Group align="flex-end">
      <Select
        label="Run manifest"
        placeholder="Choose a run"
        data={manifests.map((m) => m.run)}
        value={selected}
        onChange={onSelect}
        disabled={state !== "IDLE"}
        w={280}
      />
      <NumberInput
        label="Seed"
        placeholder="drawn if empty"
        value={seed}
        onChange={setSeed}
        min={0}
        allowDecimal={false}
        disabled={state !== "IDLE"}
        w={160}
      />
      <Button
        onClick={create}
        disabled={state !== "IDLE" || !selected}
        loading={creating}
      >
        Create run
      </Button>
      {description && (
        <Text size="sm" c="dimmed" maw={420}>
          {description}
        </Text>
      )}
    </Group>
  );
}
