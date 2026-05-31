// SPDX-License-Identifier: Apache-2.0
import { useCallback, useEffect, useReducer, useState } from "react";

export interface FhirResource {
  resourceType: string;
  id?: string;
  [key: string]: unknown;
}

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
      return { data: state.data, loading: false, error: action.error };
  }
}

export function useFhirSearch<T extends FhirResource>(
  resourceType: string,
  params?: string,
  refreshKey?: number,
) {
  const [state, dispatch] = useReducer(reducer<T>, {
    data: [],
    loading: true,
    error: null,
  });
  const [localKey, setLocalKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    dispatch({ type: "loading" });
    const url = `/fhir/${resourceType}${params ? `?${params}` : ""}`;
    fetch(url, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error(`FHIR ${res.status}`);
        return res.json();
      })
      .then((bundle: { entry?: { resource: T }[] }) => {
        dispatch({ type: "success", data: bundle.entry?.map((e) => e.resource) ?? [] });
      })
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === "AbortError") return;
        dispatch({
          type: "error",
          error: e instanceof Error ? e : new Error(String(e)),
        });
      });
    return () => controller.abort();
  }, [resourceType, params, refreshKey, localKey]);

  const refresh = useCallback(() => setLocalKey((k) => k + 1), []);

  return { ...state, refresh };
}
