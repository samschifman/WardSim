// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";

import { getManifests } from "../api/client";
import type { RunManifestSummary } from "../types";

export function useManifests() {
  const [manifests, setManifests] = useState<RunManifestSummary[]>([]);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    getManifests()
      .then((r) => setManifests(r.manifests ?? []))
      .catch((e: unknown) => setError(e instanceof Error ? e : new Error(String(e))));
  }, []);

  return { manifests, error };
}
