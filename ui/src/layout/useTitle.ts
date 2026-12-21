// SPDX-License-Identifier: Apache-2.0
import { useEffect } from "react";

/** The browser tab says which page it is (0.10.1, N9): `<what> · WardSim`. */
export function useTitle(...parts: (string | null | undefined)[]): void {
  const title = [...parts.filter((p): p is string => !!p), "WardSim"].join(" · ");
  useEffect(() => {
    document.title = title;
  }, [title]);
}
