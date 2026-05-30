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
import { useEffect, useMemo, useRef, useState } from "react";

import type { WardSimEvent } from "../types";
import { TimelineEntry } from "./TimelineEntry";

interface Props {
  events: WardSimEvent[];
  connected: boolean;
  onClear: () => void;
  highlightId?: string;
}

export function Timeline({ events, connected, onClear, highlightId }: Props) {
  const [newestFirst, setNewestFirst] = useState(true);
  const scrollRef = useRef<HTMLDivElement>(null);

  const sorted = useMemo(
    () => (newestFirst ? [...events].reverse() : events),
    [events, newestFirst],
  );

  useEffect(() => {
    if (!highlightId || !scrollRef.current) return;
    const el = scrollRef.current.querySelector(`[data-event-id="${highlightId}"]`);
    el?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [highlightId]);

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
      <ScrollArea h={400} viewportRef={scrollRef}>
        <Stack gap={4}>
          {sorted.map((evt) => (
            <div
              key={evt.id}
              data-event-id={evt.id}
              style={
                highlightId === evt.id
                  ? { background: "var(--mantine-color-blue-light)", borderRadius: 4 }
                  : undefined
              }
            >
              <TimelineEntry event={evt} />
            </div>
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
