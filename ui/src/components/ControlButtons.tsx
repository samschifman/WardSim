// SPDX-License-Identifier: Apache-2.0
import { Button, Group } from "@mantine/core";

import * as api from "../api/client";
import type { RunState } from "../types";

interface Props {
  state: RunState;
  scenarioLoaded: boolean;
  onAction?: () => void;
}

export function ControlButtons({ state, scenarioLoaded, onAction }: Props) {
  const wrap = (fn: () => Promise<unknown>) => () => {
    fn()
      .then(() => onAction?.())
      .catch(() => {});
  };

  return (
    <Group>
      <Button
        color="green"
        disabled={state !== "IDLE" || !scenarioLoaded}
        onClick={wrap(api.start)}
      >
        Start
      </Button>
      <Button
        color="yellow"
        disabled={state !== "RUNNING"}
        onClick={wrap(api.pause)}
      >
        Pause
      </Button>
      <Button
        color="teal"
        disabled={state !== "PAUSED"}
        onClick={wrap(api.resume)}
      >
        Resume
      </Button>
      <Button
        color="cyan"
        disabled={state !== "PAUSED"}
        onClick={wrap(api.step)}
      >
        Step
      </Button>
      <Button
        color="red"
        disabled={state !== "RUNNING" && state !== "PAUSED"}
        onClick={wrap(api.stop)}
      >
        Stop
      </Button>
      <Button
        color="gray"
        disabled={state === "IDLE"}
        onClick={wrap(api.reset)}
      >
        Reset
      </Button>
    </Group>
  );
}
