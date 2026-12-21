// SPDX-License-Identifier: Apache-2.0
/** Which run's record the record server holds now (0.10.1, N11): the run the engine has, from
 * `GET /api/sim/state`. The record pages say so, and the viewer links to a patient's chart only
 * when it is the run being watched. Read once a page, and again when asked. */
import { useCallback, useEffect, useState } from "react";

import type { Layout } from "../viewer/model/types";

export interface Held {
  /** The run whose record is held; null if none; undefined while it is read, or if the engine
   * did not answer (then `unanswered` is true). */
  runId: string | null | undefined;
  unanswered: boolean;
  /** The simulated time the run's clock stands at, if known. */
  simTime: string | null;
  refresh: () => void;
}

export function useHeldRun(): Held {
  const [runId, setRunId] = useState<string | null | undefined>(undefined);
  const [unanswered, setUnanswered] = useState(false);
  const [simTime, setSimTime] = useState<string | null>(null);
  const [asked, setAsked] = useState(0);
  useEffect(() => {
    let live = true;
    fetch("/api/sim/state")
      .then((r) => (r.ok ? r.json() : null))
      .then((s: { state?: string; runId?: string | null } | null) => {
        if (!live) return;
        // An engine that does not answer (a run going fast, 30.14) is not "no run".
        setUnanswered(!s);
        setRunId(s ? (s.state !== "IDLE" && s.runId ? s.runId : null) : undefined);
      })
      .catch(() => {
        if (!live) return;
        setUnanswered(true);
        setRunId(undefined);
      });
    fetch("/api/sim/clock")
      .then((r) => (r.ok ? r.json() : null))
      .then((c: { simTime?: string } | null) => live && setSimTime(c?.simTime ?? null))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [asked]);
  const refresh = useCallback(() => setAsked((n) => n + 1), []);
  return { runId, unanswered, simTime, refresh };
}

/** The layout of a run, as its view index keeps it: the hospital's words and its calling rules. */
export function useRunLayout(runId: string | null | undefined): Layout | null {
  const [layout, setLayout] = useState<{ run: string; layout: Layout | null } | null>(null);
  useEffect(() => {
    if (!runId) return;
    let live = true;
    fetch(`/api/observer/runs/${encodeURIComponent(runId)}/view/layout.json`)
      .then((r) => (r.ok ? r.json() : null))
      .then((l: Layout | null) => live && setLayout({ run: runId, layout: l }))
      .catch(() => live && setLayout({ run: runId, layout: null }));
    return () => {
      live = false;
    };
  }, [runId]);
  return layout && layout.run === runId ? layout.layout : null;
}
