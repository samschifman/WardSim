// SPDX-License-Identifier: Apache-2.0
/** The board (H49): the hospital line, every unit at the size chosen — or one unit expanded —
 * and a legend that lists only what is on screen. */
import type { Layout, Truth } from "../model/types";
import type { HospitalLine, UnitModel } from "../model/units";
import { Legend } from "./Legend";
import { type Size, Unit } from "./Unit";

export function Board({ units, layout, truth, line, size, expanded, onSelect, onExpand, extra }: {
  units: UnitModel[];
  layout: Layout;
  truth: Truth;
  line: HospitalLine;
  size: Exclude<Size, "expanded">;
  expanded: string | null;
  onSelect?: (selection: string) => void;
  onExpand?: (unit: string | null) => void;
  /** More to show with an expanded unit — its day of bookings, say. */
  extra?: (unit: string) => React.ReactNode;
}) {
  const one = expanded ? units.find((u) => u.unit === expanded) : undefined;
  const shown = one ? [one] : units;
  return (
    <div className="viewer-board-wrap">
      <div className="viewer-hospital-line" aria-label="The hospital">
        <span><b>{line.inBuilding}</b> in the building</span>
        <span><b>{line.arrivedLastHour}</b> arrived in the last hour</span>
        <span><b>{line.movingBetweenUnits}</b> waiting to move between units</span>
        <span><b>{line.placesFree}</b> places free</span>
        <span><b>{line.staffAbsent}</b> staff absent</span>
      </div>
      {one ? (
        <>
          <Unit unit={one} layout={layout} truth={truth} size="expanded" onSelect={onSelect} onExpand={onExpand} />
          {extra?.(one.unit)}
        </>
      ) : (
        <div className={`viewer-board size-${size}`}>
          {units.map((unit) => (
            <Unit key={unit.unit} unit={unit} layout={layout} truth={truth} size={size} onSelect={onSelect} onExpand={onExpand} />
          ))}
        </div>
      )}
      <Legend units={shown} size={one ? "expanded" : size} />
    </div>
  );
}
