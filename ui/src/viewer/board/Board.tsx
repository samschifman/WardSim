// SPDX-License-Identifier: Apache-2.0
/** The board at its simplest (H48): a panel a unit, its places by kind, and who holds each.
 * Under the Truth lens. Colour never carries meaning alone: a held place shows who holds it. */
import type { UnitPanel } from "../model/board";

export function Board({ panels, onSelect }: { panels: UnitPanel[]; onSelect?: (selection: string) => void }) {
  return (
    <div className="viewer-board">
      {panels.map((panel) => (
        <section
          key={panel.unit}
          className="viewer-unit"
          aria-label={panel.name}
          style={{ gridColumn: `${panel.at.col} / span ${panel.at.width}`, gridRow: `${panel.at.row} / span ${panel.at.height}` }}
        >
          <h3>
            <button type="button" className="viewer-link" onClick={() => onSelect?.(`unit:${panel.unit}`)}>{panel.name}</button>
          </h3>
          {panel.kinds.map((row) => (
            <div key={row.kind} className="viewer-kind">
              <div className="viewer-kind-label">
                {row.label} <span className="viewer-count">{row.inUse}/{row.places.length}</span>
              </div>
              <div className="viewer-cells">
                {row.places.map((cell) => (
                  <button
                    type="button"
                    key={cell.id}
                    className={`viewer-cell ${cell.status === "held" ? "held" : "free"}${cell.staffed ? "" : " unstaffed"}`}
                    title={`${cell.name}${cell.holder ? ` — ${cell.holder}` : ""}${cell.state ? ` · ${cell.state}` : ""}`}
                    aria-label={`${cell.name}: ${cell.holder ? `held by ${cell.holder}` : "free"}${cell.state ? `, ${cell.state}` : ""}`}
                    onClick={() => onSelect?.(`place:${cell.id}`)}
                  >
                    {cell.holder ? cell.holder.split("/").pop() : ""}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </section>
      ))}
    </div>
  );
}
