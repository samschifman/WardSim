// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useReducer, useRef, useState } from "react";

import { EVENT_TYPES, type WardSimEvent } from "../types";

interface State {
  events: WardSimEvent[];
}

type Action =
  | { type: "add"; event: WardSimEvent }
  | { type: "clear" };

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "add":
      return { events: [action.event, ...state.events] };
    case "clear":
      return { events: [] };
  }
}

export function useEventStream(url = "/api/stream") {
  const [state, dispatch] = useReducer(reducer, { events: [] });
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

  return { events: state.events, connected, clear };
}
