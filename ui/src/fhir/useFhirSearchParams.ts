// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useReducer, useState } from "react";

import type { FhirResource } from "./useFhirSearch";

interface State<T> {
  data: T[];
  total: number;
  loading: boolean;
  error: Error | null;
}

type Action<T> =
  | { type: "loading" }
  | { type: "success"; data: T[]; total: number }
  | { type: "error"; error: Error };

function reducer<T>(state: State<T>, action: Action<T>): State<T> {
  switch (action.type) {
    case "loading":
      return { data: state.data, total: state.total, loading: true, error: null };
    case "success":
      return { data: action.data, total: action.total, loading: false, error: null };
    case "error":
      return { data: state.data, total: state.total, loading: false, error: action.error };
  }
}

export function useFhirSearchParams<T extends FhirResource>(
  resourceType: string,
  params?: Record<string, string>,
  externalRefreshKey?: number,
) {
  const serialized = params ? JSON.stringify(params) : "";
  const [state, dispatch] = useReducer(reducer<T>, {
    data: [],
    total: 0,
    loading: true,
    error: null,
  });
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    dispatch({ type: "loading" });
    const qs = serialized
      ? `?${new URLSearchParams(JSON.parse(serialized) as Record<string, string>).toString()}`
      : "";
    fetch(`/fhir/${resourceType}${qs}`, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`FHIR ${res.status}`);
        return res.json();
      })
      .then((bundle: { total?: number; entry?: { resource: T }[] }) => {
        dispatch({
          type: "success",
          data: bundle.entry?.map((e) => e.resource) ?? [],
          total: bundle.total ?? 0,
        });
      })
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === "AbortError") return;
        dispatch({
          type: "error",
          error: e instanceof Error ? e : new Error(String(e)),
        });
      });
    return () => controller.abort();
  }, [resourceType, serialized, refreshKey, externalRefreshKey]);

  const refresh = useCallback(() => setRefreshKey((k) => k + 1), []);

  return { ...state, refresh };
}
