// SPDX-License-Identifier: Apache-2.0
import { Badge, Code, Group, Text, Tooltip, UnstyledButton } from "@mantine/core";
import { useState } from "react";

import type { CloudEvent } from "../types";
import { getColor, getLabel, summarize } from "./eventSummary";

function formatShortTime(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

interface Props {
  event: CloudEvent;
}

export function TimelineEntry({ event }: Props) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div>
      <UnstyledButton onClick={() => setExpanded((e) => !e)} w="100%">
        <Group gap="xs">
          <Tooltip label={event.time}>
            <Text size="xs" c="dimmed" ff="monospace" w={130}>
              {formatShortTime(event.time)}
            </Text>
          </Tooltip>
          <Badge size="sm" color={getColor(event.type)} variant="light">
            {getLabel(event.type)}
          </Badge>
          <Text size="sm">{summarize(event)}</Text>
        </Group>
      </UnstyledButton>
      {expanded && (
        <Code block mt="xs">
          {JSON.stringify(event.data, null, 2)}
        </Code>
      )}
    </div>
  );
}
