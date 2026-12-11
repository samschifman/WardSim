// SPDX-License-Identifier: Apache-2.0
/**
 * The embedding contract (H57; VIEWER_DESIGN §8.2; docs/full-hospital/EMBEDDING.md). The viewer,
 * in a frame, speaks to the page around it by `postMessage`, in the vocabulary of a video element.
 * It stores nothing of the other side's: markers it is given are drawn and forgotten.
 */
export const CONTRACT_VERSION = 1;

/** The small state every event carries, so a follower can extrapolate between updates. */
export interface PlayerState {
  runId: string;
  simTime: number;
  seq: number;
  wallTime: number | null;
  rate: number;
  paused: boolean;
  live: boolean;
}

export type OutEvent =
  | "ready"
  | "play"
  | "pause"
  | "ratechange"
  | "seeking"
  | "seeked"
  | "ended"
  | "timeupdate"
  | "durationchange"
  | "selectionchange"
  | "markerclick";

export const SUPPORTS = ["seek", "play", "pause", "setRate", "select", "setMarkers"] as const;

export interface Marker {
  id: string;
  simTime: number;
  simTimeEnd?: number;
  kind: string;
  label: string;
  href?: string;
}

export type InMessage =
  | { type: "seek"; simTime?: number; seq?: number }
  | { type: "play" }
  | { type: "pause" }
  | { type: "setRate"; rate: number }
  | { type: "select"; ref: string }
  | { type: "setMarkers"; markers: Marker[] };

/** Whether a page at this origin may embed and drive the viewer: on the allow-list, or the
 * viewer's own origin. */
export function allowed(origin: string, allowList: string[], own: string): boolean {
  return origin === own || allowList.includes(origin);
}

/** A message from the page around, if it is one of the contract's; anything else is ignored. */
export function readMessage(data: unknown): InMessage | null {
  if (!data || typeof data !== "object") return null;
  const m = data as Record<string, unknown>;
  switch (m.type) {
    case "seek": {
      // A number that is a number: NaN and Infinity are refused (U19).
      const simTime = Number.isFinite(m.simTime) ? (m.simTime as number) : undefined;
      const seq = Number.isFinite(m.seq) ? (m.seq as number) : undefined;
      return simTime !== undefined || seq !== undefined ? { type: "seek", simTime, seq } : null;
    }
    case "play":
    case "pause":
      return { type: m.type };
    case "setRate":
      return Number.isFinite(m.rate) && (m.rate as number) > 0 ? { type: "setRate", rate: m.rate as number } : null;
    case "select":
      return typeof m.ref === "string" ? { type: "select", ref: m.ref } : null;
    case "setMarkers":
      return { type: "setMarkers", markers: readMarkers(m.markers) };
    default:
      return null;
  }
}

/** Markers, from a message or a sidecar file: `{markers: [...]}` or a bare list. Malformed ones
 * are dropped. */
export function readMarkers(data: unknown): Marker[] {
  const list = Array.isArray(data) ? data : Array.isArray((data as { markers?: unknown })?.markers) ? (data as { markers: unknown[] }).markers : [];
  return list.flatMap((raw) => {
    const m = raw as Record<string, unknown>;
    if (typeof m?.id !== "string" || !Number.isFinite(m.simTime) || typeof m.label !== "string") return [];
    return [{
      id: m.id,
      simTime: m.simTime as number,
      simTimeEnd: Number.isFinite(m.simTimeEnd) ? (m.simTimeEnd as number) : undefined,
      kind: typeof m.kind === "string" ? m.kind : "marker",
      label: m.label,
      href: typeof m.href === "string" && /^https?:\/\//.test(m.href) ? m.href : undefined,
    }];
  });
}

/** A selection, from a reference the page around may use: "Patient/<id>", or the viewer's own. */
export function selectionOf(ref: string): string {
  return /^[A-Za-z]+:/.test(ref) ? ref : `resource:${ref}`;
}

export interface ViewerConfig {
  embedOrigins: string[];
  /** A link to an agent system's trace, with {traceId}: decision 10. */
  traceLink?: string;
}

export async function loadConfig(): Promise<ViewerConfig> {
  try {
    const res = await fetch("/viewer-config.json");
    if (!res.ok) return { embedOrigins: [] };
    const body = (await res.json()) as Partial<ViewerConfig>;
    return { embedOrigins: Array.isArray(body.embedOrigins) ? body.embedOrigins.map(String) : [], traceLink: body.traceLink };
  } catch {
    return { embedOrigins: [] };
  }
}
