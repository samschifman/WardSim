// SPDX-License-Identifier: Apache-2.0
/** The viewer's home (H56): the runs there are to watch, finished or still being written, and the
 * operator's controls to start another. This replaces the old dashboard. Since 0.10.1 it has the
 * one bar every page has, and says when each run was made, how long it is and how it ended. */
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { TopBar } from "../layout/TopBar";
import { useTitle } from "../layout/useTitle";
import { clipLink, readClipFile } from "./clip";
import { OperatorBar } from "./OperatorBar";
import { lengthWords, madeWords } from "./runWords";
import "./viewer.css";

interface Run {
  runId: string;
  run: string | null;
  seed: string | number | null;
  finished: boolean;
  /** Ended, its finished index still being built (R1-10). */
  preparing?: boolean;
  /** When the run was made (UTC, ISO), how long its view index runs, how it ended (0.10.1). */
  made?: string | null;
  lengthSeconds?: number | null;
  ended?: "completed" | "stopped" | null;
}


function endedWords(r: Run): string {
  if (r.ended) return r.ended;
  if (r.preparing) return "ended; preparing its replay";
  return r.finished ? "ended" : "still running";
}

export function ViewerHome() {
  useTitle("Runs");
  const navigate = useNavigate();
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [picked, setPicked] = useState<string[]>([]);
  const [clipError, setClipError] = useState<string | null>(null);
  const file = useRef<HTMLInputElement>(null);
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
  // Newest first, by when each was made (the API sends them so; kept so here too).
  const sorted = runs ? [...runs].sort((a, b) => String(b.made ?? "").localeCompare(String(a.made ?? "")) || b.runId.localeCompare(a.runId)) : null;
  return (
    <div className="viewer viewer-home">
      <TopBar current="runs" />
      <main className="viewer-stage">
        <div className="viewer-home-column">
        <section className="viewer-home-card" aria-label="Start a run">
          <h2>Start a run</h2>
          <OperatorBar />
        </section>
        <section className="viewer-home-card" aria-label="Runs to watch">
        <div className="viewer-home-tools">
          <h2>Runs</h2>
          <span className="viewer-muted">Tick two runs to compare them.</span>
          <button type="button" disabled={picked.length !== 2} onClick={() => navigate(`/compare/${encodeURIComponent(picked[0])}/${encodeURIComponent(picked[1])}`)}>
            Compare the two chosen
          </button>
          <span className="viewer-push">
            <input
              ref={file}
              type="file"
              hidden
              accept="application/json,.json"
              aria-label="Open a clip file"
              onChange={async (e) => {
                const chosen = e.target.files?.[0];
                if (!chosen) return;
                try {
                  const clip = readClipFile(await chosen.text());
                  navigate(clipLink(clip));
                } catch (error) {
                  setClipError(String(error));
                }
              }}
            />
            <button type="button" onClick={() => file.current?.click()}>Open a clip file…</button>
          </span>
          {clipError ? <span role="alert" className="viewer-note">{clipError}</span> : null}
        </div>
        {sorted === null ? <p className="viewer-empty">…</p> : sorted.length === 0 ? <p className="viewer-empty">No run has a view index yet.</p> : (
          <table className="viewer-list-table viewer-run-table" aria-label="Runs">
            <thead><tr><th>Compare</th><th>Run</th><th>Manifest</th><th>Seed</th><th aria-sort="descending">Made ▼</th><th>Length</th><th>Ended</th><th>Watch</th></tr></thead>
            <tbody>
              {sorted.map((r) => (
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
                  <td>{madeWords(r.made)}</td>
                  <td>{lengthWords(r.lengthSeconds)}</td>
                  <td>{endedWords(r)}</td>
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
