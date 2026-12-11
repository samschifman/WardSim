// SPDX-License-Identifier: Apache-2.0
/** The viewer's home (H56): the runs there are to watch, finished or still being written, and the
 * operator's controls to start another. This replaces the old dashboard. */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { OperatorBar } from "./OperatorBar";
import "./viewer.css";

interface Run {
  runId: string;
  run: string | null;
  seed: number | null;
  finished: boolean;
}

export function ViewerHome() {
  const [runs, setRuns] = useState<Run[] | null>(null);
  useEffect(() => {
    let live = true;
    fetch("/api/observer/playback")
      .then((r) => (r.ok ? r.json() : { runs: [] }))
      .then((b: { runs: Run[] }) => live && setRuns(b.runs ?? []))
      .catch(() => live && setRuns([]));
    return () => {
      live = false;
    };
  }, []);
  return (
    <div className="viewer viewer-home">
      <header className="viewer-header">
        <strong>WardSim</strong>
        <span>Runs to watch</span>
        <Link to="/ehr">The record, as agents read it</Link>
      </header>
      <main className="viewer-stage">
        <OperatorBar />
        {runs === null ? <p>…</p> : runs.length === 0 ? <p>No run has a view index yet.</p> : (
          <table className="viewer-list-table" aria-label="Runs">
            <thead><tr><th>Run</th><th>Manifest</th><th>Seed</th><th>Watch</th></tr></thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.runId}>
                  <td>{r.runId}</td>
                  <td>{r.run}</td>
                  <td>{r.seed}</td>
                  <td>
                    <Link to={`/viewer/${encodeURIComponent(r.runId)}${r.finished ? "" : "?live=1"}`}>{r.finished ? "Open" : "Watch live"}</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </main>
    </div>
  );
}
