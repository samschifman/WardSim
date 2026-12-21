// SPDX-License-Identifier: Apache-2.0
/**
 * Two runs side by side with one playhead (H58; VIEWER_DESIGN §9): the same seed with and without
 * agents, patient for patient, and the first moment they diverge. One run is one run: both are
 * named, with their seeds.
 */
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { Board } from "./board/Board";
import { Clock } from "./Clock";
import { HttpViewSource, type ViewSource } from "./data/source";
import { type Divergence, compareMoment, firstDivergence, patientForPatient } from "./model/compare";
import { recordBodies, stateAtTime } from "./model/reducer";
import type { FhirResource, Layout, State, ViewIndex } from "./model/types";
import { hospitalLine, unitModels } from "./model/units";
import { entryWords } from "./panels/words";
import { useAddress } from "./store/useAddress";
import { Timeline } from "./timeline/Timeline";
import { SPEEDS, formatClock } from "./timeline/clock";
import { LookContext } from "./look";
import { TopBar } from "../layout/TopBar";
import { Missing } from "../layout/NotFound";
import { useTitle } from "../layout/useTitle";
import "./viewer.css";


interface Side {
  index: ViewIndex;
  layout: Layout | null;
  state: State | null;
  names: Record<string, FhirResource>;
}

function useSide(source: ViewSource, t: number, onError: (e: string) => void): Side | null {
  const [base, setBase] = useState<{ index: ViewIndex; layout: Layout | null } | null>(null);
  const [at, setAt] = useState<{ state: State; names: Record<string, FhirResource> } | null>(null);
  useEffect(() => {
    let live = true;
    Promise.all([source.index(), source.layout()])
      .then(([index, layout]) => live && setBase({ index, layout }))
      // A run that cannot be opened says so, rather than "Opening…" for ever (U11).
      .catch((e: unknown) => live && onError(`${source.run}: ${String(e)}`));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [source]);
  useEffect(() => {
    if (!base) return;
    let live = true;
    // Each run clamped to its own span: one from a warm-up begins at its snapshot (R1-8).
    const at = Math.max(base.index.span.simStart ?? 0, Math.min(t, base.index.span.simEnd));
    stateAtTime(source, base.index, at).then(async (state) => {
      const locations = Object.fromEntries(Object.entries(state.record).filter(([a]) => a.startsWith("Location/")));
      const names = await recordBodies(source, locations);
      if (live) setAt({ state, names });
    });
    return () => {
      live = false;
    };
  }, [source, base, t]);
  return base ? { ...base, state: at?.state ?? null, names: at?.names ?? {} } : null;
}

export function Compare({ a, b }: { a: ViewSource; b: ViewSource }) {
  const [address, go] = useAddress();
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(SPEEDS[1].perSecond);
  const [onlyDiffering, setOnlyDiffering] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [playT, setPlayT] = useState<number | null>(null);
  const asked = playT ?? address.t;
  const left = useSide(a, asked, setError);
  const right = useSide(b, asked, setError);
  const end = Math.max(left?.index.span.simEnd ?? 0, right?.index.span.simEnd ?? 0);
  const begin = Math.min(left?.index.span.simStart ?? 0, right?.index.span.simStart ?? 0);
  const t = left && right ? compareMoment(asked, begin, end) : asked;
  useTitle("Compare");
  const [divergence, setDivergence] = useState<Divergence | null | undefined>(undefined);
  useEffect(() => {
    if (!left || !right) return;
    let live = true;
    firstDivergence(a, left.index, b, right.index).then((d) => live && setDivergence(d));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [a, b, !!left, !!right]);
  // Played by the time that has passed, and stopped at the end (U11), as the viewer is.
  useEffect(() => {
    if (!playing) return;
    let last = performance.now();
    // From the runs' start when the playhead is still before it (a warm start opens there).
    let at = Math.max(begin, address.t);
    const timer = setInterval(() => {
      const now = performance.now();
      at = Math.min(end, at + ((now - last) / 1000) * speed);
      last = now;
      setPlayT(at);
      if (at >= end) setPlaying(false);
    }, 200);
    return () => {
      clearInterval(timer);
      go({ t: at }, { replace: true });
      setPlayT(null);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, speed, begin, end, go]);
  const sides = useMemo(
    () => [left, right].map((s) => (s && s.layout && s.state ? { units: unitModels(s.layout, s.state.truth, s.names, t), line: hospitalLine(s.state.truth, t) } : null)),
    [left, right, t],
  );
  const leftState = left?.state ?? null;
  const rightState = right?.state ?? null;
  const pairs = useMemo(
    () => (leftState && rightState ? patientForPatient(leftState.truth, rightState.truth) : []),
    [leftState, rightState],
  );
  if (error)
    return (
      <div className="viewer viewer-page">
        <TopBar />
        <main className="viewer-stage">
          <Missing title="These runs could not be compared" detail={error} />
        </main>
      </div>
    );
  if (!left || !right) return <div className="viewer-message">Opening both runs…</div>;
  const shown = onlyDiffering ? pairs.filter((p) => p.differs) : pairs;
  return (
    <LookContext.Provider value={{ selection: address.selection, acuityValues: left?.layout?.acuityValues ?? right?.layout?.acuityValues ?? [] }}>
    <div className="viewer viewer-compare">
      <TopBar
        trail={
          <>
            Comparing <span className="viewer-side-tag">A</span><Link to={`/viewer/${encodeURIComponent(left.index.run)}`}>{left.index.run}</Link> (seed {left.index.seed ?? "?"}) with{" "}
            <span className="viewer-side-tag">B</span><Link to={`/viewer/${encodeURIComponent(right.index.run)}`}>{right.index.run}</Link> (seed {right.index.seed ?? "?"})
          </>
        }
        clock={<Clock text={formatClock(left.index.start, t)} />}
      />
      <main className="viewer-stage">
        <div className="viewer-divergence" role="status">
          {divergence === undefined
            ? "Looking for where they first differ…"
            : divergence === null
              ? "These two runs never differ."
              : (
                <>
                  They first differ at {formatClock(left.index.start, divergence.simTime)}: <em>{divergence.a ? entryWords(divergence.a) : "nothing"}</em> against <em>{divergence.b ? entryWords(divergence.b) : "nothing"}</em>{" "}
                  <button type="button" onClick={() => go({ t: divergence.simTime })}>Move the playhead there</button>
                </>
              )}
        </div>
        <div className="viewer-compare-sides">
          {[left, right].map((side, i) => (
            <section key={i} className="viewer-compare-side" aria-label={`Run ${side.index.run}`}>
              <h3><span className="viewer-card-kind kind-resource">{i === 0 ? "A" : "B"}</span> {side.index.run}</h3>
              {side.layout && side.state && sides[i] ? (
                <Board units={sides[i]!.units} layout={side.layout} truth={side.state.truth} line={sides[i]!.line} size="tile" expanded={null} />
              ) : null}
            </section>
          ))}
        </div>
        <section className="viewer-compare-patients" aria-label="Patient for patient">
          <h3>
            Patient for patient · {pairs.filter((p) => p.differs).length} placed differently of {pairs.length}{" "}
            <label><input type="checkbox" checked={onlyDiffering} onChange={(e) => setOnlyDiffering(e.target.checked)} /> only those placed differently</label>
          </h3>
          <table className="viewer-place-table">
            <thead><tr><th>Patient</th><th>A · {left.index.run}</th><th>B · {right.index.run}</th></tr></thead>
            <tbody>
              {shown.slice(0, 50).map((p) => (
                <tr key={p.id}>
                  <td>{p.id}</td>
                  <td>{p.a ?? "not in the hospital"}</td>
                  <td>{p.b ?? "not in the hospital"}{p.differs ? " ≠" : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {shown.length > 50 ? <p className="viewer-muted">and {shown.length - 50} more</p> : null}
        </section>
      </main>
      <footer>
        <Timeline t={Math.max(begin, t)} start={begin} end={end} playing={playing} speed={speed} onSeek={(to, opts) => go({ t: to }, opts)} onPlaying={setPlaying} onSpeed={setSpeed} />
      </footer>
    </div>
    </LookContext.Provider>
  );
}

/** The route `/compare/:a/:b`. */
export function ComparePage() {
  const { a = "", b = "" } = useParams();
  const left = useMemo(() => new HttpViewSource(a), [a]);
  const right = useMemo(() => new HttpViewSource(b), [b]);
  return <Compare a={left} b={right} />;
}
