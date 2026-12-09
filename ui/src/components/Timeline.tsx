// SPDX-License-Identifier: Apache-2.0
import {
  ActionIcon,
  Badge,
  Button,
  Group,
  ScrollArea,
  Stack,
  Text,
  Tooltip,
} from "@mantine/core";
import { useMemo, useState } from "react";

import type { CloudEvent } from "../types";
import { TimelineEntry } from "./TimelineEntry";

interface Props {
  /** Newest first, as the event stream hook keeps them. */
  events: CloudEvent[];
  connected: boolean;
  onClear: () => void;
}

export function Timeline({ events, connected, onClear }: Props) {
  const [newestFirst, setNewestFirst] = useState(true);
  const sorted = useMemo(
    () => (newestFirst ? events : [...events].reverse()),
    [events, newestFirst],
  );

  return (
    <Stack gap="xs">
      <Group justify="space-between">
        <Group gap="xs">
          <Text fw={500}>Event Log</Text>
          <Tooltip label={newestFirst ? "Showing newest first" : "Showing oldest first"}>
            <ActionIcon
              size="sm"
              variant="subtle"
              onClick={() => setNewestFirst((v) => !v)}
              aria-label="Toggle sort order"
            >
              {newestFirst ? "↓" : "↑"}
            </ActionIcon>
          </Tooltip>
          <Badge
            size="sm"
            color={connected ? "green" : "red"}
            variant="dot"
          >
            {connected ? "Connected" : "Disconnected"}
          </Badge>
          <Text size="xs" c="dimmed">
            {events.length} event{events.length !== 1 ? "s" : ""}
          </Text>
        </Group>
        <Button size="xs" variant="subtle" onClick={onClear}>
          Clear
        </Button>
      </Group>
      <ScrollArea h={400}>
        <Stack gap={4}>
          {sorted.map((evt) => (
            <TimelineEntry key={evt.id} event={evt} />
          ))}
          {events.length === 0 && (
            <Text size="sm" c="dimmed">
              No events yet
            </Text>
          )}
        </Stack>
      </ScrollArea>
    </Stack>
  );
}
