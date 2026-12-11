// SPDX-License-Identifier: Apache-2.0
/** A clip (H58; VIEWER_DESIGN §9): a run, a start, an end, a speed, a lens and a selection — as a
 * link someone else can open to see the same stretch, and as a file. */
import type { Lens, View } from "./store/address";

export interface Clip {
  format: "wardsim-clip";
  version: 1;
  run: string;
  start: number;
  end: number;
  /** Simulated seconds a wall second. */
  rate: number;
  lens: Lens;
  view: View;
  selection: string | null;
}

export function clipLink(clip: Clip, origin = ""): string {
  const params = new URLSearchParams();
  params.set("t", String(Math.round(clip.start)));
  params.set("clip", `${Math.round(clip.start)}-${Math.round(clip.end)}`);
  params.set("rate", String(clip.rate));
  if (clip.lens !== "truth") params.set("lens", clip.lens);
  if (clip.view !== "board") params.set("view", clip.view);
  if (clip.selection) params.set("sel", clip.selection);
  return `${origin}/viewer/${encodeURIComponent(clip.run)}?${params.toString()}`;
}

/** The stretch a link plays, if it is a clip's. */
export function readClip(params: URLSearchParams): { start: number; end: number; rate: number } | null {
  const m = /^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$/.exec(params.get("clip") ?? "");
  if (!m) return null;
  const start = Number(m[1]);
  const end = Number(m[2]);
  const rate = Number(params.get("rate") ?? 600);
  if (!(end > start)) return null;
  return { start, end, rate: rate > 0 ? rate : 600 };
}

/** A clip file, checked: anything else is refused. */
export function readClipFile(text: string): Clip {
  const data = JSON.parse(text) as Partial<Clip>;
  if (data.format !== "wardsim-clip" || data.version !== 1 || typeof data.run !== "string") {
    throw new Error("not a WardSim clip file");
  }
  if (typeof data.start !== "number" || typeof data.end !== "number" || !(data.end > data.start)) {
    throw new Error("a clip needs a start before its end");
  }
  return {
    format: "wardsim-clip",
    version: 1,
    run: data.run,
    start: data.start,
    end: data.end,
    rate: typeof data.rate === "number" && data.rate > 0 ? data.rate : 600,
    lens: (data.lens as Lens) ?? "truth",
    view: (data.view as View) ?? "board",
    selection: typeof data.selection === "string" ? data.selection : null,
  };
}
