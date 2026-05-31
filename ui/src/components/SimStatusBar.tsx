// SPDX-License-Identifier: Apache-2.0
import { Badge, Group, Select, Text } from "@mantine/core";
import { notifications } from "@mantine/notifications";

import * as api from "../api/client";
import { useSimContext } from "../context/SimContext";
import { formatScenarioName } from "./formatScenarioName";
import { factorToPresetValue, SPEED_PRESETS } from "./speedPresets";
import { StateBadge } from "./StateBadge";

export function SimStatusBar() {
  const { state, clock, picker } = useSimContext();

  const simTime = clock?.simTime ?? "—";
  const currentFactor = clock?.factor ?? 60;
  const scenarioLabel = picker.selected
    ? formatScenarioName(picker.selected)
    : null;

  const handleSpeedChange = (value: string | null) => {
    if (!value) return;
    api.setClock(Number(value)).catch((err: unknown) => {
      notifications.show({
        title: "Failed to set speed",
        message: err instanceof Error ? err.message : String(err),
        color: "red",
      });
    });
  };

  if (state === "IDLE") {
    return (
      <Group gap="sm">
        <Badge color="gray" variant="light" size="sm">
          No scenario
        </Badge>
      </Group>
    );
  }

  return (
    <Group gap="sm">
      {scenarioLabel && (
        <Text size="sm" fw={500}>
          {scenarioLabel}
        </Text>
      )}
      <StateBadge state={state} />
      <Text size="sm" c="dimmed">
        {simTime}
      </Text>
      <Select
        size="xs"
        data={SPEED_PRESETS}
        value={factorToPresetValue(currentFactor)}
        onChange={handleSpeedChange}
        w={160}
        comboboxProps={{ withinPortal: true }}
      />
    </Group>
  );
}
