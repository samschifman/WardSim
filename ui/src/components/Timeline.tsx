// SPDX-License-Identifier: Apache-2.0
import { Badge, Button, Group, ScrollArea, Stack, Text } from "@mantine/core";

import type { WardSimEvent } from "../types";
import { TimelineEntry } from "./TimelineEntry";

interface Props {
  events: WardSimEvent[];
  connected: boolean;
  onClear: () => void;
}

export function Timeline({ events, connected, onClear }: Props) {
  return (
    <Stack gap="xs">
      <Group justify="space-between">
        <Group gap="xs">
          <Text fw={500}>Event Log</Text>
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
          {events.map((evt) => (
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
