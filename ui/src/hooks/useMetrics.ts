// SPDX-License-Identifier: Apache-2.0
import { useMemo } from "react";

import { getMetrics } from "../api/client";
import type { MetricsSnapshot } from "../types";
import { usePolling } from "./usePolling";

export function useMetrics(intervalMs = 2000) {
  return usePolling<MetricsSnapshot>(
    useMemo(() => getMetrics, []),
    intervalMs,
  );
}
