// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useReducer, useState } from "react";

import type { FhirResource } from "./useFhirSearch";

interface State<T> {
  data: T | null;
  loading: boolean;
  error: Error | null;
}

type Action<T> =
  | { type: "loading" }
  | { type: "success"; data: T }
  | { type: "error"; error: Error };

function reducer<T>(state: State<T>, action: Action<T>): State<T> {
  switch (action.type) {
    case "loading":
      return { data: state.data, loading: true, error: null };
    case "success":
      return { data: action.data, loading: false, error: null };
    case "error":
      return { data: state.data, loading: false, error: action.error };
  }
}

export function useFhirRead<T extends FhirResource>(
  resourceType: string,
  id: string | undefined,
  externalRefreshKey?: number,
) {
  const [state, dispatch] = useReducer(reducer<T>, {
    data: null,
    loading: !!id,
    error: null,
  });
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    if (!id) {
      dispatch({ type: "error", error: new Error("No resource ID") });
      return;
    }
    const controller = new AbortController();
    dispatch({ type: "loading" });
    fetch(`/fhir/${resourceType}/${id}`, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`FHIR ${res.status}`);
        return res.json();
      })
      .then((resource: T) => {
        dispatch({ type: "success", data: resource });
      })
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === "AbortError") return;
        dispatch({
          type: "error",
          error: e instanceof Error ? e : new Error(String(e)),
        });
      });
    return () => controller.abort();
  }, [resourceType, id, refreshKey, externalRefreshKey]);

  const refresh = useCallback(() => setRefreshKey((k) => k + 1), []);

  return { ...state, refresh };
}
