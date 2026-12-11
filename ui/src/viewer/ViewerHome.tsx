// SPDX-License-Identifier: Apache-2.0
/** The viewer's home (H56): the runs there are to watch, finished or still being written, and the
 * operator's controls to start another. This replaces the old dashboard. */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { clipLink, readClipFile } from "./clip";

import { OperatorBar } from "./OperatorBar";
import "./viewer.css";

interface Run {
  runId: string;
  run: string | null;
  seed: string | number | null;
  finished: boolean;
  /** Ended, its finished index still being built (R1-10). */
  preparing?: boolean;
}

export function ViewerHome() {
  const navigate = useNavigate();
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [picked, setPicked] = useState<string[]>([]);
  const [clipError, setClipError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    const load = () =>
      fetch("/api/observer/playback")
        .then((r) => (r.ok ? r.json() : { runs: [] }))
        .then((b: { runs: Run[] }) => live && setRuns(b.runs ?? []))
        .catch(() => live && setRuns((prev) => prev ?? []));
    void load();
    // New runs, and a run's replay becoming ready (R1-10), appear without a reload.
    const timer = setInterval(() => void load(), 5000);
    return () => {
      live = false;
      clearInterval(timer);
    };
  }, []);
  return (
    <div className="viewer viewer-home">
      <header className="viewer-header">
        <strong>WardSim</strong>
        <span className="viewer-run">Runs to watch</span>
        <Link to="/ehr">The record, as agents read it</Link>
      </header>
      <main className="viewer-stage">
        <div className="viewer-home-column">
        <section className="viewer-home-card" aria-label="Start a run">
          <h2>Start a run</h2>
          <OperatorBar />
        </section>
        <section className="viewer-home-card" aria-label="Runs to watch">
        <div className="viewer-home-tools">
          <h2>Runs</h2>
          <label>
            Open a clip file{" "}
            <input
              type="file"
              accept="application/json,.json"
              aria-label="Open a clip file"
              onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                try {
                  const clip = readClipFile(await file.text());
                  navigate(clipLink(clip));
                } catch (error) {
                  setClipError(String(error));
                }
              }}
            />
          </label>
          {clipError ? <span role="alert" className="viewer-note">{clipError}</span> : null}
          <button type="button" disabled={picked.length !== 2} onClick={() => navigate(`/compare/${encodeURIComponent(picked[0])}/${encodeURIComponent(picked[1])}`)}>
            Compare the two chosen
          </button>
        </div>
        {runs === null ? <p className="viewer-empty">…</p> : runs.length === 0 ? <p className="viewer-empty">No run has a view index yet.</p> : (
          <table className="viewer-list-table viewer-run-table" aria-label="Runs">
            <thead><tr><th>Compare</th><th>Run</th><th>Manifest</th><th>Seed</th><th>Watch</th></tr></thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.runId}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`Compare ${r.runId}`}
                      checked={picked.includes(r.runId)}
                      onChange={(e) => setPicked(e.target.checked ? [...picked, r.runId].slice(-2) : picked.filter((x) => x !== r.runId))}
                    />
                  </td>
                  <td className="viewer-run-id">{r.runId}</td>
                  <td>{r.run}</td>
                  <td>{r.seed}</td>
                  <td>
                    {r.preparing ? (
                      <span className="viewer-muted">Preparing…</span>
                    ) : (
                      <Link className="viewer-go" to={`/viewer/${encodeURIComponent(r.runId)}${r.finished ? "" : "?live=1"}`}>{r.finished ? "Open" : "Watch live"}</Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        </section>
        </div>
      </main>
    </div>
  );
}
