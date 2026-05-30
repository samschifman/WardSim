// SPDX-License-Identifier: Apache-2.0
import { Badge, Code, Group, Text, UnstyledButton } from "@mantine/core";
import { useState } from "react";

import type { WardSimEvent } from "../types";
import { getCategoryColor, summarize } from "./eventSummary";

interface Props {
  event: WardSimEvent;
}

export function TimelineEntry({ event }: Props) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div>
      <UnstyledButton onClick={() => setExpanded((e) => !e)} w="100%">
        <Group gap="xs">
          <Text size="xs" c="dimmed" ff="monospace" w={180}>
            {event.simTime}
          </Text>
          <Badge
            size="sm"
            color={getCategoryColor(event.type)}
            variant="light"
          >
            {event.type}
          </Badge>
          <Text size="sm">{summarize(event)}</Text>
        </Group>
      </UnstyledButton>
      {expanded && (
        <Code block mt="xs">
          {JSON.stringify(event.payload, null, 2)}
        </Code>
      )}
    </div>
  );
}
