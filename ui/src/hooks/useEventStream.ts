// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useReducer, useRef, useState } from "react";

import { CLOUD_EVENT_TYPES, type CloudEvent } from "../types";

type Action = { type: "add"; event: CloudEvent } | { type: "clear" };

const MAX_EVENTS = 500;

function reducer(events: CloudEvent[], action: Action): CloudEvent[] {
  switch (action.type) {
    case "add": {
      const next = [action.event, ...events];
      return next.length > MAX_EVENTS ? next.slice(0, MAX_EVENTS) : next;
    }
    case "clear":
      return [];
  }
}

/** The event stream: what the record shows changing, and timers firing. Newest first. */
export function useEventStream(url = "/api/stream") {
  const [events, dispatch] = useReducer(reducer, []);
  const [connected, setConnected] = useState(false);
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    const es = new EventSource(url);
    esRef.current = es;

    es.onopen = () => setConnected(true);
    es.onerror = () => setConnected(false);

    for (const eventType of CLOUD_EVENT_TYPES) {
      es.addEventListener(eventType, (e: MessageEvent) => {
        try {
          dispatch({ type: "add", event: JSON.parse(e.data) as CloudEvent });
        } catch {
          // malformed event data — skip
        }
      });
    }

    return () => {
      es.close();
      esRef.current = null;
      setConnected(false);
    };
  }, [url]);

  const clear = useCallback(() => dispatch({ type: "clear" }), []);

  return { events, connected, clear };
}
