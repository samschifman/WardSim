// SPDX-License-Identifier: Apache-2.0
import { Group, Select, Text } from "@mantine/core";
import { notifications } from "@mantine/notifications";

import * as api from "../api/client";
import type { ClockResponse } from "../types";
import { factorToPresetValue, SPEED_PRESETS } from "./speedPresets";

interface Props {
  clock: ClockResponse | null;
}

export function SpeedSelect({ clock }: Props) {
  const currentFactor = clock?.factor ?? 60;
  const simTime = clock?.simTime ?? "—";

  const handleChange = (value: string | null) => {
    if (!value) return;
    api.setClock(Number(value)).catch((err: unknown) => {
      notifications.show({
        title: "Failed to set speed",
        message: err instanceof Error ? err.message : String(err),
        color: "red",
      });
    });
  };

  return (
    <Group>
      <Select
        label="Speed"
        data={SPEED_PRESETS}
        value={factorToPresetValue(currentFactor)}
        onChange={handleChange}
        w={180}
      />
      <Text size="sm" mt="xl">
        Sim time: {simTime}
      </Text>
    </Group>
  );
}
