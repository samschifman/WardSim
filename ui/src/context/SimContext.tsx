// SPDX-License-Identifier: Apache-2.0
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { useClock } from "../hooks/useClock";
import { useEventStream } from "../hooks/useEventStream";
import { useManifests } from "../hooks/useManifests";
import { useSimState } from "../hooks/useSimState";
import type {
  ClockResponse,
  CloudEvent,
  RunManifestSummary,
  RunState,
  SimStateResponse,
} from "../types";

interface SimContextValue {
  simState: SimStateResponse | null;
  state: RunState;
  refreshState: () => void;
  clock: ClockResponse | null;
  manifests: RunManifestSummary[];
  /** The run manifest chosen in the picker; what the current run was created from. */
  selectedRun: string | null;
  setSelectedRun: (run: string | null) => void;
  events: CloudEvent[];
  connected: boolean;
  apiHealthy: boolean;
  clearEvents: () => void;
  /** Bumped when the record has changed, so pages that read FHIR fetch again. */
  dataVersion: number;
  bumpDataVersion: () => void;
  /** Bumped when a run starts. */
  loadVersion: number;
}

const SimContext = createContext<SimContextValue | null>(null);

export function SimProvider({ children }: { children: ReactNode }) {
  const {
    data: simState,
    refresh: refreshState,
    consecutiveFailures,
  } = useSimState();
  const { data: clock } = useClock();
  const { manifests } = useManifests();
  const { events, connected, clear: clearEvents } = useEventStream();
  const [selectedRun, setSelectedRun] = useState<string | null>(null);
  const [dataVersion, setDataVersion] = useState(0);
  const [loadVersion, setLoadVersion] = useState(0);

  const bumpDataVersion = useCallback(() => {
    setDataVersion((v) => v + 1);
  }, []);

  const prevStateRef = useRef<RunState | undefined>();
  const currentState = simState?.state ?? "IDLE";
  useEffect(() => {
    const prev = prevStateRef.current;
    prevStateRef.current = currentState;
    if (prev !== "RUNNING" && currentState === "RUNNING") {
      setLoadVersion((v) => v + 1);
    }
  }, [currentState]);

  // Any change to the record may be on a page that is open: fetch again, but not for every one.
  const debounceRef = useRef<ReturnType<typeof setTimeout>>();
  useEffect(() => {
    if (events.length === 0) return;
    if (events[0].type === "org.wardsim.timer.fired") return;
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => bumpDataVersion(), 500);
  }, [events, bumpDataVersion]);

  return (
    <SimContext.Provider
      value={{
        simState,
        state: currentState,
        refreshState,
        clock,
        manifests,
        selectedRun,
        setSelectedRun,
        events,
        connected,
        apiHealthy: consecutiveFailures < 3,
        clearEvents,
        dataVersion,
        bumpDataVersion,
        loadVersion,
      }}
    >
      {children}
    </SimContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useSimContext(): SimContextValue {
  const ctx = useContext(SimContext);
  if (!ctx) throw new Error("useSimContext must be used within SimProvider");
  return ctx;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useDataVersion(): number {
  return useSimContext().dataVersion;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useLoadVersion(): number {
  return useSimContext().loadVersion;
}
