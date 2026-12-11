// SPDX-License-Identifier: Apache-2.0
/**
 * The address: everything a link must carry to open the viewer where it was — the run (in the
 * path), the moment, the view, the lens, the selection and the open record (VIEWER_DESIGN §12c).
 * A moment is simulated seconds from the start of the run.
 */
export type Lens = "truth" | "record" | "difference";
export type View = "board" | "patients" | "staff" | "equipment" | "requests" | "agents" | "activity" | "measures";

export interface Address {
  t: number;
  view: View;
  lens: Lens;
  /** "kind:id", such as "place:ed-1/treatment-bay-3" */
  selection: string | null;
  record: string | null;
  /** The one unit expanded on the board, if any (§4.6). */
  expand: string | null;
  /** How the panel got to the selection: earlier selections, oldest first. At most
   * {@link TRAIL_LENGTH}; a leading "…" says older steps have dropped off. */
  trail: string[];
}

export const TRAIL_LENGTH = 4;
export const DROPPED = "…";

/** The trail after following a link from the selection shown to another. */
export function extendTrail(trail: string[], from: string | null): string[] {
  if (!from) return trail;
  const kept = trail.filter((t) => t !== DROPPED);
  const next = [...kept, from];
  if (next.length <= TRAIL_LENGTH) return trail[0] === DROPPED ? [DROPPED, ...next] : next;
  return [DROPPED, ...next.slice(-TRAIL_LENGTH)];
}

export const DEFAULT_ADDRESS: Address = {
  t: 0,
  view: "board",
  lens: "truth",
  selection: null,
  record: null,
  expand: null,
  trail: [],
};

const LENSES: Lens[] = ["truth", "record", "difference"];
const VIEWS: View[] = ["board", "patients", "staff", "equipment", "requests", "agents", "activity", "measures"];

export function readAddress(params: URLSearchParams): Address {
  const t = Number(params.get("t"));
  const lens = params.get("lens") as Lens | null;
  const view = params.get("view") as View | null;
  return {
    t: Number.isFinite(t) && t >= 0 ? t : 0,
    view: view && VIEWS.includes(view) ? view : "board",
    lens: lens && LENSES.includes(lens) ? lens : "truth",
    selection: params.get("sel"),
    record: params.get("rec"),
    expand: params.get("unit"),
    trail: (params.get("trail") ?? "").split("|").filter(Boolean),
  };
}

/** The search part of a link, leaving out what is at its default. */
export function writeAddress(address: Address): URLSearchParams {
  const params = new URLSearchParams();
  params.set("t", String(Math.round(address.t)));
  if (address.view !== "board") params.set("view", address.view);
  if (address.lens !== "truth") params.set("lens", address.lens);
  if (address.selection) params.set("sel", address.selection);
  if (address.record) params.set("rec", address.record);
  if (address.expand) params.set("unit", address.expand);
  if (address.trail.length) params.set("trail", address.trail.join("|"));
  return params;
}
