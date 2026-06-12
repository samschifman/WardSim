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
import { useMetrics } from "../hooks/useMetrics";
import { useScenarios } from "../hooks/useScenarios";
import { useSimState } from "../hooks/useSimState";
import type { MetricsPoint } from "../components/MetricsCharts";
import type {
  ClockResponse,
  MetricsSnapshot,
  RunState,
  SimStateResponse,
  WardSimEvent,
} from "../types";

interface ScenarioPickerState {
  selected: string | null;
  factor: number | string;
  rngSeed: number | string;
  loaded: boolean;
}

interface SimContextValue {
  simState: SimStateResponse | null;
  state: RunState;
  refreshState: () => void;
  clock: ClockResponse | null;
  metrics: MetricsSnapshot | null;
  scenarios: string[];
  events: WardSimEvent[];
  metricsHistory: MetricsPoint[];
  connected: boolean;
  apiHealthy: boolean;
  clearEvents: () => void;
  dataVersion: number;
  bumpDataVersion: () => void;
  loadVersion: number;
  scenarioLoaded: boolean;
  setScenarioLoaded: (loaded: boolean) => void;
  picker: ScenarioPickerState;
  setPicker: (update: Partial<ScenarioPickerState>) => void;
  resetPicker: () => void;
}

const SimContext = createContext<SimContextValue | null>(null);

const DEFAULT_PICKER: ScenarioPickerState = {
  selected: null,
  factor: 60,
  rngSeed: "",
  loaded: false,
};

export function SimProvider({ children }: { children: ReactNode }) {
  const {
    data: simState,
    refresh: refreshState,
    consecutiveFailures,
  } = useSimState();
  const { data: clock } = useClock();
  const { data: metrics } = useMetrics();
  const { scenarios } = useScenarios();
  const {
    events,
    metricsHistory,
    connected,
    clear: clearEvents,
    resetMetrics,
  } = useEventStream();
  const [scenarioLoaded, setScenarioLoadedRaw] = useState(false);
  const [picker, setPickerRaw] = useState<ScenarioPickerState>(DEFAULT_PICKER);
  const [dataVersion, setDataVersion] = useState(0);
  const [loadVersion, setLoadVersion] = useState(0);

  const setScenarioLoaded = useCallback((loaded: boolean) => {
    setScenarioLoadedRaw(loaded);
  }, []);

  const setPicker = useCallback((update: Partial<ScenarioPickerState>) => {
    setPickerRaw((prev) => ({ ...prev, ...update }));
  }, []);

  const resetPicker = useCallback(() => {
    setPickerRaw(DEFAULT_PICKER);
  }, []);

  const bumpDataVersion = useCallback(() => {
    setDataVersion((v) => v + 1);
  }, []);

  const bumpLoadVersion = useCallback(() => {
    setLoadVersion((v) => v + 1);
    resetMetrics();
  }, [resetMetrics]);

  const prevStateRef = useRef<RunState | undefined>();
  const currentState = simState?.state ?? "IDLE";
  useEffect(() => {
    const prev = prevStateRef.current;
    prevStateRef.current = currentState;
    if (prev !== "RUNNING" && currentState === "RUNNING") {
      bumpLoadVersion();
    }
  }, [currentState, bumpLoadVersion]);

  const debounceRef = useRef<ReturnType<typeof setTimeout>>();
  useEffect(() => {
    if (events.length === 0) return;
    const latest = events[0];
    if (
      latest.type === "appointment.updated" ||
      latest.type === "appointment.cancelled" ||
      latest.type === "appointment.created" ||
      latest.type === "appointment.rescheduled" ||
      latest.type === "encounter.updated"
    ) {
      clearTimeout(debounceRef.current);
      debounceRef.current = setTimeout(() => bumpDataVersion(), 500);
    }
  }, [events, bumpDataVersion]);

  return (
    <SimContext.Provider
      value={{
        simState,
        state: simState?.state ?? "IDLE",
        refreshState,
        clock,
        metrics,
        scenarios,
        events,
        metricsHistory,
        connected,
        apiHealthy: consecutiveFailures < 3,
        clearEvents,
        dataVersion,
        bumpDataVersion,
        loadVersion,
        scenarioLoaded,
        setScenarioLoaded,
        picker,
        setPicker,
        resetPicker,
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
