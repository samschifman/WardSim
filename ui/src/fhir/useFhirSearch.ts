// SPDX-License-Identifier: Apache-2.0
import { useEffect, useReducer } from "react";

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

function reducer<T>(_state: State<T>, action: Action<T>): State<T> {
  switch (action.type) {
    case "loading":
      return { data: [], loading: true, error: null };
    case "success":
      return { data: action.data, loading: false, error: null };
    case "error":
      return { data: [], loading: false, error: action.error };
  }
}

export function useFhirSearch<T extends FhirResource>(
  resourceType: string,
  params?: string,
) {
  const [state, dispatch] = useReducer(reducer<T>, {
    data: [],
    loading: true,
    error: null,
  });

  useEffect(() => {
    dispatch({ type: "loading" });
    const url = `/fhir/${resourceType}${params ? `?${params}` : ""}`;
    fetch(url)
      .then((res) => {
        if (!res.ok) throw new Error(`FHIR ${res.status}`);
        return res.json();
      })
      .then((bundle: { entry?: { resource: T }[] }) => {
        dispatch({ type: "success", data: bundle.entry?.map((e) => e.resource) ?? [] });
      })
      .catch((e: unknown) => {
        dispatch({
          type: "error",
          error: e instanceof Error ? e : new Error(String(e)),
        });
      });
  }, [resourceType, params]);

  return state;
}
