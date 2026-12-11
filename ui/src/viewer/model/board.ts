// SPDX-License-Identifier: Apache-2.0
/**
 * The board at its simplest (H48): each unit the layout names, its places by kind in the
 * layout's order, and who holds each. One function for every unit: nothing here knows what kind
 * of unit, place or role anything is (rule 2). Words come from the layout, names from the record.
 */
import { sha256Hex } from "./sha256";
import type { FhirResource, Layout, Truth } from "./types";

export interface PlaceCell {
  id: string;
  /** What staff call it, from its Location in the record; its id until that is written. */
  name: string;
  status: string;
  state: string;
  staffed: boolean;
  /** The patient whose case holds it, if a patient's case holds it. */
  holder: string | null;
  /** Work holding it that is not about a patient — a room being turned over, say: the chain. */
  work?: string;
  /** Held for someone on their way (H41). */
  reserved: boolean;
  /** Under the Difference lens: what the place's Location says (O, U or C), where it differs. */
  says?: string;
}

export interface KindRow {
  kind: string;
  label: string;
  places: PlaceCell[];
  inUse: number;
}

export interface UnitPanel {
  unit: string;
  name: string;
  at: { col: number; row: number; width: number; height: number };
  kinds: KindRow[];
}

export function recordId(entityId: string): string {
  const safe = entityId.replace(/[^A-Za-z0-9\-.]/g, "-");
  if (safe.length <= 64) return safe;
  // The engine's rule exactly (wardsim_record.ids): 53 characters and a digest of the whole id,
  // so a long id finds its resource (U20).
  return `${safe.slice(0, 53)}-${sha256Hex(entityId).slice(0, 10)}`;
}

function str(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function numberIn(id: string): number {
  const m = /(\d+)$/.exec(id);
  return m ? Number(m[1]) : 0;
}

export function boardModel(layout: Layout, truth: Truth, record: Record<string, FhirResource>): UnitPanel[] {
  const places = Object.values(truth.place ?? {});
  const cases = truth.case ?? {};
  return layout.board.map((spec) => {
    const location = record[`Location/${recordId(spec.unit)}`];
    const kinds = spec.places.map((words) => {
      const cells = places
        .filter((p) => p.unit === spec.unit && p.place_kind === words.kind)
        .sort((a, b) => numberIn(a.id) - numberIn(b.id) || a.id.localeCompare(b.id))
        .map((p): PlaceCell => {
          const owner = str(p.owner);
          const holding = owner ? cases[owner] : undefined;
          const named = record[`Location/${recordId(p.id)}`];
          return {
            id: p.id,
            name: str(named?.name) || p.id.split("/").pop() || p.id,
            status: str(p.status),
            state: str(p.state),
            staffed: p.staffed !== false,
            holder:
              holding && (holding.subject_kind ?? "patient") === "patient"
                ? str(holding.subject)
                : owner.startsWith("reserved:")
                  ? owner.slice(9)
                  : null,
            work: holding && (holding.subject_kind ?? "patient") !== "patient" ? str(holding.chain) : undefined,
            reserved: owner.startsWith("reserved:"),
          };
        });
      return { kind: words.kind, label: words.label, places: cells, inUse: cells.filter((c) => c.status === "held").length };
    });
    return {
      unit: spec.unit,
      name: str(location?.name) || spec.unit,
      at: { col: spec.at.col, row: spec.at.row, width: spec.at.width ?? 1, height: spec.at.height ?? 1 },
      kinds,
    };
  });
}
