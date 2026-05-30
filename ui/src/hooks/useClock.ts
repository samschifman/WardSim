// SPDX-License-Identifier: Apache-2.0
import { useMemo } from "react";

import { getClock } from "../api/client";
import type { ClockResponse } from "../types";
import { usePolling } from "./usePolling";

export function useClock(intervalMs = 2000) {
  return usePolling<ClockResponse>(
    useMemo(() => getClock, []),
    intervalMs,
  );
}
