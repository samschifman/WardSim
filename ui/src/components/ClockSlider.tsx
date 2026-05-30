// SPDX-License-Identifier: Apache-2.0
import { Group, Slider, Text } from "@mantine/core";
import { useCallback, useRef } from "react";

import * as api from "../api/client";
import type { ClockResponse } from "../types";

interface Props {
  clock: ClockResponse | null;
}

const MIN_LOG = 0;
const MAX_LOG = 4;

function factorToLog(factor: number): number {
  return Math.log10(Math.max(1, factor));
}

function logToFactor(log: number): number {
  return Math.round(10 ** log);
}

export function ClockSlider({ clock }: Props) {
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const handleChange = useCallback((logVal: number) => {
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => {
      api.setClock(logToFactor(logVal)).catch(() => {});
    }, 300);
  }, []);

  const currentFactor = clock?.factor ?? 1;
  const simTime = clock?.simTime ?? "—";

  return (
    <Group grow>
      <div>
        <Text size="sm" fw={500}>
          Speed: {currentFactor}x
        </Text>
        <Slider
          min={MIN_LOG}
          max={MAX_LOG}
          step={0.1}
          value={factorToLog(currentFactor)}
          onChange={handleChange}
          label={(v) => `${logToFactor(v)}x`}
          marks={[
            { value: 0, label: "1x" },
            { value: 1, label: "10x" },
            { value: 2, label: "100x" },
            { value: 3, label: "1000x" },
            { value: 4, label: "10000x" },
          ]}
        />
      </div>
      <Text size="sm">Sim time: {simTime}</Text>
    </Group>
  );
}
