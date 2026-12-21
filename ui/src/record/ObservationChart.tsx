// SPDX-License-Identifier: Apache-2.0
/**
 * A patient's bedside observations as a ward chart (0.10.1, 31.5): one column a set, readings
 * down, time across, a score at the foot. Labels are the record's own (`code.text`, else its
 * display: 31.7). A score is known by the codes the run's layout gives it, and its cell shaded by
 * the hospital's own rule (decision 436) — the figure always there, in bold.
 */
import { useMemo, useState } from "react";

import { useFhirSearchParams } from "../fhir/useFhirSearchParams";
import { bedsideSearch } from "./observations";
import { shadeKey, shadeOf } from "../viewer/model/scores";
import type { Layout } from "../viewer/model/types";
import { chartModel, type O } from "./chartModel";
import { cellWords } from "./entries";
import { shortTime } from "./words";


export function ObservationChart({ patientId, layout, sets, refreshKey, onAll }: {
  patientId: string;
  layout: Layout | null;
  /** How many sets to show at a time. */
  sets: number;
  refreshKey?: number;
  /** Given in a summary: the way to the whole chart. */
  onAll?: () => void;
}) {
  const { data, total, loading, error } = useFhirSearchParams<O>("Observation", bedsideSearch(patientId, 500), refreshKey);
  const model = useMemo(() => chartModel(data, layout), [data, layout]);
  // How many sets back from the newest the window ends.
  const [back, setBack] = useState(0);
  const end = Math.max(0, model.times.length - back);
  const shown = model.times.slice(Math.max(0, end - sets), end);
  const rules = [...new Map(model.rows.filter((r) => r.rule).map((r) => [r.key, r.rule!])).values()];
  return (
    <section className={`viewer-section wide`} aria-label="Observations">
      <h3>
        Observations
        <span>
          {onAll ? <>the last {Math.min(sets, model.times.length)} sets · <button type="button" className="viewer-link" onClick={onAll}>all {model.times.length}</button></> : `${model.times.length} sets`}
        </span>
      </h3>
      {error ? (
        <p className="viewer-none" role="alert">The record server did not answer: {error.message}</p>
      ) : loading && data.length === 0 ? (
        <p className="viewer-none">…</p>
      ) : model.times.length === 0 ? (
        <p className="viewer-none">None in the record</p>
      ) : (
        <>
          <div className="viewer-obs-frame">
            <table className="viewer-obs" aria-label="Observation chart">
              <thead>
                <tr>
                  <th scope="col"><span className="viewer-muted">set taken</span></th>
                  {shown.map((t) => <th key={t} scope="col">{shortTime(t)}</th>)}
                </tr>
              </thead>
              <tbody>
                {model.rows.map((row) => (
                  <tr key={row.key} className={row.score ? "viewer-obs-score" : undefined}>
                    <th scope="row">{row.label}</th>
                    {shown.map((t) => {
                      const o = model.cells.get(t)?.get(row.key);
                      const shade = row.score && o ? shadeOf(typeof o.valueInteger === "number" ? o.valueInteger : Number(o.valueQuantity?.value), row.rule) : null;
                      return <td key={t} className={shade ?? undefined}>{o ? cellWords(o) : ""}</td>;
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {rules.length ? (
            <div className="viewer-score-key">
              {rules.flatMap((rule) => shadeKey(rule)).map((k) => (
                <span key={k.shade + k.words}><i className={k.shade} aria-hidden="true" />{k.words}</span>
              ))}
              <span>(the hospital's own rule, from this run)</span>
            </div>
          ) : null}
          {!onAll && model.times.length > sets ? (
            <div className="viewer-pages">
              {total > data.length ? <span>the newest {data.length} readings of {total}</span> : null}
              <button type="button" disabled={end - sets <= 0} onClick={() => setBack(back + sets)}>Earlier</button>
              <button type="button" disabled={back === 0} onClick={() => setBack(Math.max(0, back - sets))}>Later</button>
            </div>
          ) : null}
        </>
      )}
    </section>
  );
}
