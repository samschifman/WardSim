// SPDX-License-Identifier: Apache-2.0
import type {
  ClockResponse,
  ManifestsResponse,
  SimStateResponse,
} from "../types";

async function request<T>(
  url: string,
  init?: RequestInit,
): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(`${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

function post<T>(url: string, body?: unknown): Promise<T> {
  return request<T>(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
}

export function getSimState(): Promise<SimStateResponse> {
  return request<SimStateResponse>("/api/sim/state");
}

export function getClock(): Promise<ClockResponse> {
  return request<ClockResponse>("/api/sim/clock");
}

export function getManifests(): Promise<ManifestsResponse> {
  return request<ManifestsResponse>("/api/manifests");
}

/** Create a run from a run manifest. Leave the seed out to have one drawn and recorded. */
export function createRun(
  manifest: string,
  /** A seed as typed: a string of digits stays exact, where a number past 2^53 would not (U21). */
  opts?: { seed?: number | string; configuration?: string },
): Promise<{ status: string; runId?: string }> {
  return post("/api/sim/runs", { manifest, ...opts });
}

export function start(): Promise<{ status: string; runId?: string }> {
  return post("/api/sim/start");
}

export function stop(): Promise<{ status: string }> {
  return post("/api/sim/stop");
}

export function pause(): Promise<{ status: string }> {
  return post("/api/sim/pause");
}

export function resume(): Promise<{ status: string }> {
  return post("/api/sim/resume");
}

export function reset(): Promise<{ status: string }> {
  return post("/api/sim/reset");
}

export function clearAll(): Promise<{ status: string; deleted?: number }> {
  return post("/api/sim/clear");
}

export function setClock(factor: number): Promise<{ status: string }> {
  return post("/api/sim/clock", { factor });
}
