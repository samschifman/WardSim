// SPDX-License-Identifier: Apache-2.0
import { notifications } from "@mantine/notifications";
import { useCallback, useEffect, useReducer, useRef, useState } from "react";

import {
  extractMetricsPoint,
  type MetricsPoint,
} from "../components/MetricsCharts";
import { EVENT_TYPES, type WardSimEvent } from "../types";

interface State {
  events: WardSimEvent[];
  metricsHistory: MetricsPoint[];
}

type Action =
  | { type: "add"; event: WardSimEvent }
  | { type: "clear" }
  | { type: "resetMetrics" };

const MAX_EVENTS = 500;

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "add": {
      const events = [action.event, ...state.events];
      const trimmed = events.length > MAX_EVENTS ? events.slice(0, MAX_EVENTS) : events;
      const pt = extractMetricsPoint(action.event);
      const metricsHistory = pt
        ? [...state.metricsHistory, pt]
        : state.metricsHistory;
      return { events: trimmed, metricsHistory };
    }
    case "clear":
      return { ...state, events: [] };
    case "resetMetrics":
      return { ...state, metricsHistory: [] };
  }
}

export function useEventStream(url = "/api/stream") {
  const [state, dispatch] = useReducer(reducer, { events: [], metricsHistory: [] });
  const [connected, setConnected] = useState(false);
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    const es = new EventSource(url);
    esRef.current = es;

    es.onopen = () => setConnected(true);
    es.onerror = () => setConnected(false);

    for (const eventType of EVENT_TYPES) {
      es.addEventListener(eventType, (e: MessageEvent) => {
        try {
          const parsed = JSON.parse(e.data) as WardSimEvent;
          dispatch({ type: "add", event: parsed });
          if (parsed.type === "error.occurred") {
            const p = parsed.payload;
            notifications.show({
              title: `Error${p.source ? ` (${p.source})` : ""}`,
              message: typeof p.message === "string" ? p.message : "Unknown error",
              color: "red",
              autoClose: 8000,
            });
          }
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
  const resetMetrics = useCallback(() => dispatch({ type: "resetMetrics" }), []);

  return {
    events: state.events,
    metricsHistory: state.metricsHistory,
    connected,
    clear,
    resetMetrics,
  };
}
