// SPDX-License-Identifier: Apache-2.0
import { useEffect, useState } from "react";

import { getScenarios } from "../api/client";

export function useScenarios() {
  const [scenarios, setScenarios] = useState<string[]>([]);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    getScenarios()
      .then((r) => setScenarios(r.scenarios))
      .catch((e: unknown) => setError(e instanceof Error ? e : new Error(String(e))));
  }, []);

  return { scenarios, error };
}
