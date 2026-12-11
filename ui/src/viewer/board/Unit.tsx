// SPDX-License-Identifier: Apache-2.0
/** One unit, at three sizes (H49; VIEWER_DESIGN §4a, §4.6): a tile, a panel, and expanded — the
 * unit's own tracking board. The same function for every unit: it draws whatever parts a unit
 * has and never asks what kind of unit it is. */
import type { Layout, Truth } from "../model/types";
import { useAcuityStep, useSelected } from "../look";
import { type PlaceCell, type UnitModel, acuityOf, devicesAt } from "../model/units";
import { age, capitalise } from "./format";
import { Dots, Squares, Token } from "./marks";

import type { Size } from "./legendItems";

export type { Size };

interface Props {
  unit: UnitModel;
  layout: Layout;
  truth: Truth;
  size: Size;
  onSelect?: (selection: string) => void;
  onExpand?: (unit: string | null) => void;
}

function Heading({ unit, onSelect, onExpand, expanded }: Pick<Props, "unit" | "onSelect" | "onExpand"> & { expanded: boolean }) {
  return (
    <h3 className="viewer-unit-head">
      <button type="button" className="viewer-link" onClick={() => onSelect?.(`unit:${unit.unit}`)}>{unit.name}</button>
      <span className="viewer-unit-figures"> <b>{unit.placesInUse}</b>/{unit.placesTotal} in use · <b>{unit.waiting.length}</b> waiting</span>
      {onExpand ? (
        <button type="button" className="viewer-expand" onClick={() => onExpand(expanded ? null : unit.unit)}>
          {expanded ? "Show all units" : "Expand"}
        </button>
      ) : null}
    </h3>
  );
}

function Tile({ unit, onSelect, onExpand }: Props) {
  const share = unit.placesTotal ? unit.placesInUse / unit.placesTotal : 0;
  const short = unit.staff.filter((r) => r.rostered > present(r.dots));
  return (
    <section className="viewer-unit viewer-tile" aria-label={unit.name}>
      <h3 className="viewer-unit-head">
        <button type="button" className="viewer-link" onClick={() => onSelect?.(`unit:${unit.unit}`)}>{unit.name}</button>
        {onExpand ? <button type="button" className="viewer-expand" onClick={() => onExpand(unit.unit)}>Expand</button> : null}
      </h3>
      <div className="viewer-usebar" role="img" aria-label={`${unit.placesInUse} of ${unit.placesTotal} places in use`}>
        <div style={{ width: `${Math.round(share * 100)}%` }} />
      </div>
      <div className="viewer-tile-facts">
        <span><b>{unit.placesInUse}</b>/{unit.placesTotal} in use · <b>{unit.waiting.length}</b> waiting · <b>{unit.heldElsewhere.length}</b> held elsewhere for here</span>
        <span>{short.length ? `fewer than rostered: ${short.map((r) => capitalise(r.role)).join(", ")}` : "staffed as rostered"}</span>
      </div>
    </section>
  );
}

/** Of a role's dots, those rostered here and here: on shift, not absent, not from elsewhere. */
function present(dots: UnitModel["staff"][number]["dots"]): number {
  return dots.filter((d) => d.status !== "absent" && !d.late && !d.visiting).length;
}

/** How closely a unit's places are drawn: the more it has for its width, the smaller each. */
function density(unit: UnitModel): string {
  const across = unit.placesTotal / Math.max(1, unit.at.width);
  return across > 60 ? " denser" : across > 30 ? " dense" : "";
}

function grid(unit: UnitModel) {
  return { gridColumn: `${unit.at.col} / span ${unit.at.width}`, gridRow: `${unit.at.row} / span ${unit.at.height}` };
}

function Places({ unit, layout, truth, onSelect, rows }: Props & { rows: boolean }) {
  return (
    <>
      {unit.kinds.map((row) =>
        rows ? (
          <table key={row.kind} className="viewer-place-table">
            <caption>{row.label} · {row.inUse}/{row.places.length}</caption>
            <thead>
              <tr><th>Place</th><th>State</th><th>Who</th><th>Equipment</th></tr>
            </thead>
            <tbody>
              {row.places.map((cell) => (
                <tr key={cell.id}>
                  <td><button type="button" className="viewer-link" onClick={() => onSelect?.(`place:${cell.id}`)}>{cell.name}</button>{cell.staffed ? "" : " (not staffed)"}</td>
                  <td>{cell.state}</td>
                  <td>{cell.holder ? <Token subject={cell.holder} acuity={acuityOf(layout, truth, cell.holder)} mark={cell.reserved ? "transit" : null} onSelect={onSelect} /> : cell.work ? <em>{cell.work}</em> : ""}</td>
                  <td>{devicesAt(truth, cell.id).map((d) => (
                    <button type="button" key={d} className="viewer-link" onClick={() => onSelect?.(`device:${d}`)}>{d.split("/").pop()} </button>
                  ))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div key={row.kind} className="viewer-kind">
            <div className="viewer-kind-label">{row.label} <span className="viewer-count">{row.inUse}/{row.places.length}</span></div>
            <div className="viewer-cells">
              {row.places.map((cell) => (
                <Cell key={cell.id} cell={cell} acuity={acuityOf(layout, truth, cell.holder)} kit={devicesAt(truth, cell.id)} onSelect={onSelect} />
              ))}
            </div>
          </div>
        ),
      )}
    </>
  );
}

function Blocks({ unit, layout, truth, onSelect, size }: Props) {
  const expanded = size === "expanded";
  return (
    <>
      {unit.waiting.length ? (
        <div className="viewer-block">
          <div className="viewer-block-head">Waiting here · {unit.waiting.length} · oldest {age(unit.waiting[0].waited)}</div>
          {expanded ? (
            <table className="viewer-place-table"><tbody>
              {unit.waiting.map((w) => (
                <tr key={`${w.subject}-${w.step}`}><td><Token subject={w.subject} kind={w.kind} acuity={w.kind === "patient" ? acuityOf(layout, truth, w.subject) : null} waited={w.waited} onSelect={onSelect} /></td><td>{w.step}</td><td>{age(w.waited)}</td></tr>
              ))}
            </tbody></table>
          ) : (
            <div className="viewer-cells">
              {unit.waiting.map((w) => (
                <Token key={`${w.subject}-${w.step}`} subject={w.subject} kind={w.kind} acuity={w.kind === "patient" ? acuityOf(layout, truth, w.subject) : null} waited={w.waited} onSelect={onSelect} />
              ))}
            </div>
          )}
        </div>
      ) : null}
      {unit.heldElsewhere.length ? (
        <div className="viewer-block">
          <div className="viewer-block-head">Waiting elsewhere for a place here · {unit.heldElsewhere.length}</div>
          <div className="viewer-cells">
            {unit.heldElsewhere.map((h) => (
              <span key={h.subject} title={h.from ? `in ${h.from}` : undefined}>
                <Token subject={h.subject} acuity={acuityOf(layout, truth, h.subject)} mark="elsewhere" onSelect={onSelect} />
                {h.from ? <span className="viewer-muted"> in {h.from}</span> : null}
              </span>
            ))}
          </div>
        </div>
      ) : null}
      {unit.onTheirWay.length ? (
        <div className="viewer-block viewer-lane" aria-label="On their way here">
          <div className="viewer-block-head">On their way here · {unit.onTheirWay.length}</div>
          <div className="viewer-cells">
            {unit.onTheirWay.map((h) => (
              <Token key={h.subject} subject={h.subject} acuity={acuityOf(layout, truth, h.subject)} mark="transit" onSelect={onSelect} />
            ))}
          </div>
        </div>
      ) : null}
      {unit.leftLastHour.length ? (
        <div className="viewer-block viewer-lane" aria-label="Left in the last hour">
          <div className="viewer-block-head">Left in the last hour · {unit.leftLastHour.length}</div>
          <div className="viewer-cells">
            {unit.leftLastHour.map((h) => (
              <Token key={h.subject} subject={h.subject} acuity={acuityOf(layout, truth, h.subject)} onSelect={onSelect} />
            ))}
          </div>
        </div>
      ) : null}
      <Places unit={unit} layout={layout} truth={truth} size={size} onSelect={onSelect} rows={expanded} />
      {unit.staff.length ? (
        <div className="viewer-block">
          <div className="viewer-block-head">Staff</div>
          {unit.staff.map((r) => {
            const here = present(r.dots);
            return (
              <div key={r.role} className="viewer-staff-row">
                <span className="viewer-role">{capitalise(r.role)}</span>
                <span className="viewer-staff-marks">
                  <Dots dots={r.dots} onSelect={onSelect} />
                  <span className="viewer-count">{r.free} free</span>
                  {r.rostered > here || r.absent ? <span className="viewer-note">{here} of {r.rostered} rostered{r.absent ? `, ${r.absent} absent` : ""}</span> : null}
                </span>
                {expanded ? (
                  <ul className="viewer-names">
                    {r.dots.map((d) => (
                      <li key={d.id}>
                        <button type="button" className="viewer-link" onClick={() => onSelect?.(`person:${d.id}`)}>{d.id.split("/").slice(1).join("/")}</button> — {d.status}{d.messages ? `, ${d.messages} messages waiting` : ""}
                      </li>
                    ))}
                  </ul>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : null}
      {unit.kit.length ? (
        <div className="viewer-block">
          <div className="viewer-block-head">Equipment</div>
          {unit.kit.map((k) => (
            <div key={`${k.kind}-${k.owner ?? ""}`} className="viewer-staff-row">
              <span className="viewer-role">{k.label}{k.owner ? ` (from ${k.owner})` : ""}</span>
              <span className="viewer-staff-marks">
                <Squares devices={k.devices} onSelect={onSelect} />
                <span className="viewer-count">
                  {k.devices.length === 1 ? k.devices[0].status.replace(/_/g, " ") : `${k.free} free${k.outOfService ? ` · ${k.outOfService} out of service` : ""}`}
                </span>
              </span>
            </div>
          ))}
        </div>
      ) : null}
      {expanded && unit.waitingOn.length ? (
        <div className="viewer-block">
          <div className="viewer-block-head">What patients are waiting for</div>
          <ul className="viewer-names">{unit.waitingOn.map((w) => <li key={w.cause}>{w.cause}: {w.count}</li>)}</ul>
        </div>
      ) : null}
      {unit.askedOfOthers.length || unit.askedOfThis.length ? (
        <div className="viewer-block">
          {unit.askedOfOthers.length ? <div className="viewer-block-head">Requests sent</div> : null}
          {unit.askedOfOthers.map((a) => (
            <div key={a.service} className="viewer-asked">{a.service}{a.standIn ? " (stand-in)" : ""} {a.count} · oldest {age(a.oldest)}</div>
          ))}
          {unit.askedOfThis.length ? <div className="viewer-block-head">Requests received</div> : null}
          {unit.askedOfThis.map((a) => (
            <div key={a.service} className="viewer-asked">{a.service} {a.count} · oldest {age(a.oldest)}</div>
          ))}
        </div>
      ) : null}
    </>
  );
}

export function Unit(props: Props) {
  const { unit, size, onSelect, onExpand } = props;
  if (size === "tile") return <Tile {...props} />;
  if (size === "expanded") {
    return (
      <section className="viewer-unit viewer-expanded" aria-label={unit.name}>
        <div className="viewer-expanded-head"><Heading unit={unit} onSelect={onSelect} onExpand={onExpand} expanded /></div>
        <div className="viewer-expanded-body">
          <div className="viewer-expanded-col"><Places {...props} rows /></div>
          <div className="viewer-expanded-col"><Blocks {...props} unit={{ ...unit, kinds: [] }} /></div>
        </div>
      </section>
    );
  }
  return (
    <section className={`viewer-unit${density(unit)}`} aria-label={unit.name} style={grid(unit)}>
      <Heading unit={unit} onSelect={onSelect} onExpand={onExpand} expanded={false} />
      <Blocks {...props} />
    </section>
  );
}

/** One place on the board (H49): who holds it, in their acuity's colour and numeral, what state
 * it is in, and whether it is the one selected (V1, V2). */
function Cell({ cell, acuity, kit, onSelect }: {
  cell: PlaceCell;
  acuity: string | null;
  kit: string[];
  onSelect?: (selection: string) => void;
}) {
  const selected = useSelected(`place:${cell.id}`);
  const step = useAcuityStep(acuity);
  const state = cell.state ? ` state-${String(cell.state).replace(/[^a-z0-9-]/gi, "")}` : "";
  return (
    <button
      type="button"
      className={`viewer-cell ${cell.status === "held" ? "held" : "free"}${cell.holder ? " occupied" : ""}${cell.work && !cell.holder ? " working" : ""}${state}${cell.staffed ? "" : " unstaffed"}${cell.reserved ? " reserved" : ""}${cell.says ? " differs" : ""}${selected ? " selected" : ""}`}
      aria-current={selected || undefined}
      title={`${cell.name}${cell.holder ? ` — ${cell.holder}` : ""}${cell.state ? ` · ${cell.state}` : ""}`}
      aria-label={`${cell.name}: ${cell.holder ? `${cell.reserved ? "held for" : "held by"} ${cell.holder}` : cell.work ? `in use: ${cell.work}` : "free"}${cell.state ? `, ${cell.state}` : ""}${cell.staffed ? "" : ", not staffed"}${kit.length ? `, ${kit.length} devices` : ""}${cell.says ? `, the record says ${cell.says}` : ""}`}
      onClick={() => onSelect?.(`place:${cell.id}`)}
    >
      {/* Keyed by who holds it, so a change of holder is drawn anew and briefly ringed. */}
      {cell.holder ? <span key={cell.holder} className={`viewer-acuity acuity-${step}`}>{acuity ?? ""}</span> : null}
      {cell.holder ? <span className="viewer-token-id">{cell.holder.split("/").pop()}</span> : cell.work ? <span className="viewer-cell-work" aria-hidden>·</span> : null}
      {kit.length ? <span className="viewer-kitmark" aria-hidden /> : null}
    </button>
  );
}
