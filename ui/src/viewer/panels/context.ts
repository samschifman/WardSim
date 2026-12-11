// SPDX-License-Identifier: Apache-2.0
/** What every detail panel is given: the run at the playhead, and the ways on. */
import { createContext, useContext, useEffect, useState } from "react";

import type { ViewSource } from "../data/source";
import { recordOf } from "../model/reducer";
import type { FhirResource, Layout, State, ViewIndex } from "../model/types";

export interface PanelContextValue {
  source: ViewSource;
  index: ViewIndex;
  layout: Layout | null;
  state: State;
  t: number;
  /** Follow a link inside the panel: the trail gains a step. */
  follow: (selection: string) => void;
  /** Move the playhead. */
  seek: (t: number) => void;
  /** Open a thing's record page (H52). */
  openRecord: (selection: string) => void;
  /** The lens: under Record a panel shows the thing's record resource (H53). */
  lens?: "truth" | "record" | "difference";
}

export const PanelContext = createContext<PanelContextValue | null>(null);

export function usePanel(): PanelContextValue {
  const value = useContext(PanelContext);
  if (!value) throw new Error("a panel outside its context");
  return value;
}

/** A resource as the record held it at the playhead, or null; undefined while it loads. */
export function useRecordAt(address: string | null): FhirResource | null | undefined {
  const { source, state } = usePanel();
  const [found, setFound] = useState<{ key: string; value: FhirResource | null } | null>(null);
  const key = `${address}@${state.seq}`;
  useEffect(() => {
    if (!address) return;
    let live = true;
    recordOf(source, state.record, address).then((value) => live && setFound({ key, value }));
    return () => {
      live = false;
    };
  }, [source, state.record, address, key]);
  if (!address) return null;
  return found?.key === key ? found.value : undefined;
}
