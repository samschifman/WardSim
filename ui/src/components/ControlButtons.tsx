// SPDX-License-Identifier: Apache-2.0
import { Button, Group } from "@mantine/core";
import { notifications } from "@mantine/notifications";
import { useState } from "react";

import * as api from "../api/client";
import type { RunState } from "../types";

interface Props {
  state: RunState;
  onAction?: () => void;
  onClear?: () => void;
}

type Action = "start" | "pause" | "resume" | "stop" | "reset" | "clear" | null;

/** Start needs a run to have been created first: the engine is then in SEEDING. */
export function ControlButtons({ state, onAction, onClear }: Props) {
  const [active, setActive] = useState<Action>(null);

  const wrap = (action: Action, fn: () => Promise<unknown>) => () => {
    setActive(action);
    fn()
      .then(() => {
        if (action === "clear") onClear?.();
        setTimeout(() => onAction?.(), 200);
      })
      .catch((err: unknown) => {
        notifications.show({
          title: `${action} failed`,
          message: err instanceof Error ? err.message : String(err),
          color: "red",
        });
      })
      .finally(() => setActive(null));
  };

  return (
    <Group>
      <Button
        color="green"
        disabled={state !== "SEEDING"}
        loading={active === "start"}
        onClick={wrap("start", api.start)}
      >
        Start
      </Button>
      <Button
        color="yellow"
        disabled={state !== "RUNNING"}
        loading={active === "pause"}
        onClick={wrap("pause", api.pause)}
      >
        Pause
      </Button>
      <Button
        color="teal"
        disabled={state !== "PAUSED"}
        loading={active === "resume"}
        onClick={wrap("resume", api.resume)}
      >
        Resume
      </Button>
      <Button
        color="red"
        disabled={state !== "RUNNING" && state !== "PAUSED"}
        loading={active === "stop"}
        onClick={wrap("stop", api.stop)}
      >
        Stop
      </Button>
      <Button
        color="gray"
        disabled={state === "IDLE"}
        loading={active === "reset"}
        onClick={wrap("reset", api.reset)}
      >
        Reset
      </Button>
      <Button
        color="orange"
        loading={active === "clear"}
        onClick={wrap("clear", api.clearAll)}
        ml="md"
      >
        Clear All
      </Button>
    </Group>
  );
}
