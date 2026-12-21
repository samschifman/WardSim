// SPDX-License-Identifier: Apache-2.0
/** The legend (H49): grouped, and listing only the marks drawn on screen now. */
import { useContext } from "react";

import { LookContext } from "../look";
import type { UnitModel } from "../model/units";
import { type Size, legendItems } from "./legendItems";

export function Legend({ units, size }: { units: UnitModel[]; size: Size }) {
  const { acuityValues, acuityWord, lens, scoreKey, scores } = useContext(LookContext);
  const items = legendItems(units, size, acuityValues, { acuityWord, lens, scoreKey, marked: !!scores?.size });
  const groups = [...new Set(items.map((i) => i.group))];
  return (
    <aside className="viewer-legend" aria-label="Legend">
      {groups.map((g) => (
        <div key={g} className="viewer-legend-group">
          <strong>{g}</strong>
          {items.filter((i) => i.group === g).map((i) => (
            <span key={i.key} className="viewer-legend-item">
              <span className={`${i.className} viewer-swatch`} aria-hidden /> {i.label}
            </span>
          ))}
        </div>
      ))}
    </aside>
  );
}
