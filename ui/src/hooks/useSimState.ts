// SPDX-License-Identifier: Apache-2.0
import { useMemo } from "react";

import { getSimState } from "../api/client";
import type { SimStateResponse } from "../types";
import { usePolling } from "./usePolling";

export function useSimState(intervalMs = 2000) {
  const poll = usePolling<SimStateResponse>(
    useMemo(() => getSimState, []),
    intervalMs,
  );
  return poll;
}
