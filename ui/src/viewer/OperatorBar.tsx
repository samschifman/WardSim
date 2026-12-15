// SPDX-License-Identifier: Apache-2.0
/** The operator's controls, in the viewer (H56; decision 11): choose a manifest, create and start a
 * run, pause, resume, set the speed, stop — and whether the clock is holding for an agent. They
 * use the control face as the old dashboard did; an observer who is not the operator is refused
 * there. */
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import * as api from "../api/client";

interface Reading {
  runId: string | null;
  runState: string;
  holding: boolean;
  inFlight: number;
}

export function OperatorBar({ run }: { run?: string }) {
  const navigate = useNavigate();
  const [manifests, setManifests] = useState<{ run: string; description: string; configurations?: string[] }[]>([]);
  const [manifest, setManifest] = useState("");
  // A configuration to run the manifest on (part 3, H64): packages that stand in for its own.
  const [configuration, setConfiguration] = useState("");
  const offered = manifests.find((m) => m.run === manifest)?.configurations ?? [];
  const [seed, setSeed] = useState("");
  const [reading, setReading] = useState<Reading | null>(null);
  const [factor, setFactor] = useState("0");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getManifests().then((m) => setManifests(m.manifests)).catch(() => setManifests([]));
  }, []);
  useEffect(() => {
    let live = true;
    const read = () =>
      fetch("/api/sim/clock/reading")
        .then((r) => (r.ok ? r.json() : null))
        .then((r: Reading | null) => live && setReading(r))
        .catch(() => live && setReading(null));
    read();
    const timer = setInterval(read, 1000);
    return () => {
      live = false;
      clearInterval(timer);
    };
  }, []);

  const act = (f: () => Promise<unknown>) => f().then(() => setError(null)).catch((e: unknown) => setError(String(e)));
  const state = reading?.runState ?? "unknown";
  return (
    <div className="viewer-operator" role="group" aria-label="Operator">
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
      <button type="button" disabled={state !== "RUNNING"} onClick={() => act(api.pause)}>Pause</button>
      <button type="button" disabled={state !== "PAUSED"} onClick={() => act(api.resume)}>Resume</button>
      <button type="button" disabled={!["RUNNING", "PAUSED"].includes(state)} onClick={() => act(api.stop)}>Stop</button>
      <button type="button" disabled={["IDLE", "unknown"].includes(state)} onClick={() => act(api.reset)}>Reset</button>
      <label>
        speed{" "}
        <select aria-label="Clock speed" value={factor} onChange={(e) => { setFactor(e.target.value); act(() => api.setClock(Number(e.target.value))); }}>
          <option value="0">as fast as it goes</option>
          <option value="1">real time</option>
          <option value="60">a minute a second</option>
          <option value="600">ten minutes a second</option>
          <option value="3600">an hour a second</option>
        </select>
      </label>
      <span className="viewer-run-state" aria-label="Run state">
        {reading ? `${reading.runId ?? "no run"} · ${state}${reading.holding ? ` · holding for ${reading.inFlight} in flight` : ""}` : "engine not reachable"}
      </span>
      {run && reading?.runId === run && state === "RUNNING" ? <span className="viewer-live-dot">live</span> : null}
      {error ? <span role="alert" className="viewer-note">{error}</span> : null}
    </div>
  );
}
