// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useReducer, useState } from "react";

import type { FhirResource } from "./useFhirSearch";

interface State<T> {
  data: T[];
  loading: boolean;
  error: Error | null;
}

type Action<T> =
  | { type: "loading" }
  | { type: "success"; data: T[] }
  | { type: "error"; error: Error };

function reducer<T>(state: State<T>, action: Action<T>): State<T> {
  switch (action.type) {
    case "loading":
      return { data: state.data, loading: true, error: null };
    case "success":
      return { data: action.data, loading: false, error: null };
    case "error":
      return { data: [], loading: false, error: action.error };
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
    loading: true,
    error: null,
  });
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    dispatch({ type: "loading" });
    const qs = serialized
      ? `?${new URLSearchParams(JSON.parse(serialized) as Record<string, string>).toString()}`
      : "";
    fetch(`/fhir/${resourceType}${qs}`)
      .then((res) => {
        if (!res.ok) throw new Error(`FHIR ${res.status}`);
        return res.json();
      })
      .then((bundle: { entry?: { resource: T }[] }) => {
        dispatch({
          type: "success",
          data: bundle.entry?.map((e) => e.resource) ?? [],
        });
      })
      .catch((e: unknown) => {
        dispatch({
          type: "error",
          error: e instanceof Error ? e : new Error(String(e)),
        });
      });
  }, [resourceType, serialized, refreshKey, externalRefreshKey]);

  const refresh = useCallback(() => setRefreshKey((k) => k + 1), []);

  return { ...state, refresh };
}
