// SPDX-License-Identifier: Apache-2.0
/** The measures panel (H55; §4.8): each unit's own measures for the whole run, as the run recorded
 * them — counts, times and durations — with the run and its seed named. Compared with nothing. */
import { useEffect, useState } from "react";

import type { ViewSource } from "../data/source";

function flatten(value: unknown, prefix = ""): [string, string][] {
  if (value == null) return [];
  if (typeof value !== "object") return [[prefix, typeof value === "number" ? String(Math.round(value * 100) / 100) : String(value)]];
  return Object.entries(value as Record<string, unknown>).flatMap(([k, v]) => flatten(v, prefix ? `${prefix} · ${k}` : k));
}

export function Measures({ source, run, seed }: { source: ViewSource; run: string; seed: string | number | null | undefined }) {
  const [measures, setMeasures] = useState<Record<string, unknown> | null | undefined>(undefined);
  useEffect(() => {
    let live = true;
    source.measures().then((m) => live && setMeasures(m));
    return () => {
      live = false;
    };
  }, [source]);
  if (measures === undefined) return <p>…</p>;
  if (!measures) return <p>This run's index holds no measures: the run is still being written, or its bundle kept none.</p>;
  return (
    <section className="viewer-measures" aria-label="Measures">
      <p className="viewer-muted">The measures of run {run}{seed != null ? `, seed ${seed}` : ""} — one run — as it recorded them. Nothing here is compared with anything.</p>
      {Object.entries(measures).map(([unit, value]) => (
        <details key={unit} open>
          <summary>{unit}</summary>
          <table className="viewer-place-table">
            <tbody>
              {flatten(value).map(([k, v]) => (
                <tr key={k}><td>{k}</td><td>{v}</td></tr>
              ))}
            </tbody>
          </table>
        </details>
      ))}
    </section>
  );
}
