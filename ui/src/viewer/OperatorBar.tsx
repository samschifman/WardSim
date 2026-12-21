// SPDX-License-Identifier: Apache-2.0
/** The operator's controls, in the viewer (H56; decision 11), in two groups (0.10.1, U5): start a
 * run — choose a manifest, a configuration and a seed — and, only when there is one, the run now
 * going — pause, resume, stop, reset, its speed as the clock has it (31.3), and whether the clock
 * is holding for an agent. They use the control face as the old dashboard did; an observer who
 * is not the operator is refused there. */
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import * as api from "../api/client";
import { speedOptions } from "./speeds";

interface Reading {
  runId: string | null;
  runState: string;
  holding: boolean;
  inFlight: number;
}


/** The run now going, if there is one: a state other than idle, with a run id. */
function going(reading: Reading | null): boolean {
  return !!reading?.runId && !["IDLE", "unknown"].includes(reading.runState);
}

export function OperatorBar({ run, start = true }: { run?: string; start?: boolean }) {
  const navigate = useNavigate();
  const [manifests, setManifests] = useState<{ run: string; description: string; configurations?: string[] }[]>([]);
  const [manifest, setManifest] = useState("");
  // A configuration to run the manifest on (part 3, H64): packages that stand in for its own.
  const [configuration, setConfiguration] = useState("");
  const offered = manifests.find((m) => m.run === manifest)?.configurations ?? [];
  const [seed, setSeed] = useState("");
  const [reading, setReading] = useState<Reading | null>(null);
  // The clock's own speed (31.3), read from it, not the selector's last choice.
  const [factor, setFactor] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!start) return;
    api.getManifests().then((m) => setManifests(m.manifests)).catch(() => setManifests([]));
  }, [start]);
  useEffect(() => {
    let live = true;
    let ticks = 0;
    const read = () => {
      fetch("/api/sim/clock/reading")
        .then((r) => (r.ok ? r.json() : null))
        .then((r: Reading | null) => live && setReading(r))
        .catch(() => live && setReading(null));
      // The speed changes seldom: read it every few seconds.
      if (ticks++ % 5 === 0)
        api.getClock().then((c) => live && typeof c?.factor === "number" && setFactor(c.factor)).catch(() => undefined);
    };
    read();
    const timer = setInterval(read, 1000);
    return () => {
      live = false;
      clearInterval(timer);
    };
  }, []);

  const act = (f: () => Promise<unknown>) => f().then(() => setError(null)).catch((e: unknown) => setError(String(e)));
  const state = reading?.runState ?? "unknown";
  const now = going(reading);
  return (
    <div className="viewer-operator" role="group" aria-label="Operator">
      {start ? (
        <div className="viewer-operator-start" role="group" aria-label="Start a run">
          <select aria-label="Run manifest" value={manifest} onChange={(e) => { setManifest(e.target.value); setConfiguration(""); }}>
            <option value="">Choose a manifest</option>
            {manifests.map((m) => <option key={m.run} value={m.run} title={m.description}>{m.run}</option>)}
          </select>
          <select aria-label="Configuration" value={configuration} disabled={offered.length === 0} onChange={(e) => setConfiguration(e.target.value)}>
            <option value="">as the manifest names</option>
            {offered.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <input aria-label="Seed" placeholder="seed (drawn if empty)" value={seed} onChange={(e) => setSeed(e.target.value)} size={10} />
          <button
            type="button"
            className="viewer-primary"
            disabled={!manifest}
            onClick={() =>
              act(async () => {
                // A finished or stopped run is put away first: the engine holds one run at a time.
                if (["COMPLETED", "STOPPED", "FAILED"].includes(state)) await api.reset();
                const made = await api.createRun(manifest, {
                  ...(seed.trim() ? { seed: seed.trim() } : {}),
                  ...(configuration ? { configuration } : {}),
                });
                await api.start();
                if (made.runId) navigate(`/viewer/${made.runId}?live=1`);
              })
            }
          >
            Create and start
          </button>
          {!now ? (
            <span className="viewer-run-state" aria-label="Run state">
              {reading ? (reading.runId ? `${reading.runId} · ${state}` : "No run is going") : "engine not reachable"}
            </span>
          ) : null}
        </div>
      ) : null}
      {now && reading ? (
        <div className="viewer-operator-now" role="group" aria-label="The run now going">
          <span className="viewer-muted">The run now going</span>
          <b>{reading.runId}</b>
          <span className="viewer-run-state" aria-label="Run state">
            {state}{reading.holding ? ` · holding for ${reading.inFlight} in flight` : ""}
          </span>
          {state === "RUNNING" ? <button type="button" onClick={() => act(api.pause)}>Pause</button> : null}
          {state === "PAUSED" ? <button type="button" onClick={() => act(api.resume)}>Resume</button> : null}
          {["RUNNING", "PAUSED"].includes(state) ? <button type="button" onClick={() => act(api.stop)}>Stop</button> : null}
          {/* Reset whenever there is a run, as before 0.10.1: a run stuck while seeding has no other way out. */}
          <button type="button" onClick={() => act(api.reset)}>Reset</button>
          {["RUNNING", "PAUSED"].includes(state) ? (
          <label>
            speed{" "}
            <select
              aria-label="Clock speed"
              value={factor == null ? "" : String(factor)}
              onChange={(e) => {
                const to = Number(e.target.value);
                act(async () => {
                  await api.setClock(to);
                  setFactor(to);
                });
              }}
            >
              {factor == null ? <option value="">not read yet</option> : null}
              {speedOptions(factor).map((s) => <option key={s.factor} value={String(s.factor)}>{s.label}</option>)}
            </select>
          </label>
          ) : null}
          {run && reading.runId === run && state === "RUNNING" ? <span className="viewer-live-dot">live</span> : null}
          {run !== reading.runId ? (
            <Link to={`/viewer/${encodeURIComponent(reading.runId ?? "")}${["RUNNING", "PAUSED"].includes(state) ? "?live=1" : ""}`}>Watch it</Link>
          ) : null}
        </div>
      ) : null}
      {error ? <span role="alert" className="viewer-note">{error}</span> : null}
    </div>
  );
}
