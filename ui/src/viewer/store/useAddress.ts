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
      setParams((current) => writeAddress({ ...readAddress(current), ...change }), {
        replace: opts?.replace ?? false,
      });
    },
    [setParams],
  );
  return [address, go];
}
