// SPDX-License-Identifier: Apache-2.0
/**
 * The address kept in the browser's: a discrete move (a seek, a selection, a lens) is a new
 * history entry, so Back and Forward work; time moving while it plays replaces the entry.
 */
import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";

import { type Address, readAddress, writeAddress } from "./address";

export function useAddress(): [Address, (change: Partial<Address>, opts?: { replace?: boolean }) => void] {
  const [params, setParams] = useSearchParams();
  const address = useMemo(() => readAddress(params), [params]);
  const go = useCallback(
    (change: Partial<Address>, opts?: { replace?: boolean }) => {
      setParams(
        (current) => {
          const next = writeAddress({ ...readAddress(current), ...change });
          // Watching a run live is the route's, not the address's: it survives every move.
          const live = current.get("live");
          if (live) next.set("live", live);
          return next;
        },
        { replace: opts?.replace ?? false },
      );
    },
    [setParams],
  );
  return [address, go];
}
