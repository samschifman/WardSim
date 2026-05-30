// SPDX-License-Identifier: Apache-2.0
import type {
  ClockResponse,
  EventsResponse,
  MetricsSnapshot,
  ScenariosResponse,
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

export function getMetrics(): Promise<MetricsSnapshot> {
  return request<MetricsSnapshot>("/api/sim/metrics");
}

export function getScenarios(): Promise<ScenariosResponse> {
  return request<ScenariosResponse>("/api/scenarios");
}

export function getEvents(since = 0): Promise<EventsResponse> {
  return request<EventsResponse>(`/api/events?since=${since}`);
}

export function selectScenario(
  scenario: string,
  opts?: { factor?: number; rngSeed?: number },
): Promise<{ status: string }> {
  return post("/api/sim/scenario", { scenario, ...opts });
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

export function step(): Promise<{ status: string; advanced?: boolean }> {
  return post("/api/sim/step");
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
