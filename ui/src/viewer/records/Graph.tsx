// SPDX-License-Identifier: Apache-2.0
/** The record as a graph (H52; §4.7): each resource a node coloured by its FHIR type, the patient
 * a star in the middle, each reference an arrow; what the section filter leaves is drawn and the
 * rest dimmed. Drawn with vis-network. Past {@link LABELLED} nodes only the star is labelled —
 * labels on a few hundred nodes cannot help overlapping — and a key names the types by colour;
 * the selection is ringed and named under the graph. */
import { useEffect, useRef } from "react";
import { Network } from "vis-network/standalone";

import { colourOf } from "./colours";

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  centre?: boolean;
  dim?: boolean;
}


/** How many nodes a graph labels each of. */
const LABELLED = 40;

/** The viewer's own type, for the labels the graph draws itself. */
const FACE = '"Atkinson Hyperlegible", system-ui, sans-serif';

export function Graph({ nodes, edges, selected, onSelect }: {
  nodes: GraphNode[];
  edges: { from: string; to: string }[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const box = useRef<HTMLDivElement | null>(null);
  const network = useRef<Network | null>(null);
  const picked = useRef(onSelect);
  useEffect(() => {
    picked.current = onSelect;
  });
  // Laid out once for each shape of graph — which nodes, dimmed or not, and which arrows — not on
  // every render, nor every click (U15). Selecting moves the selection, not the layout.
  const shape = JSON.stringify([nodes.map((n) => [n.id, n.label, n.type, !!n.centre, !!n.dim]), edges]);
  useEffect(() => {
    if (!box.current) return;
    const types = [...new Set(nodes.map((n) => n.type))].sort();
    const labelAll = nodes.length <= LABELLED;
    const made = new Network(
      box.current,
      {
        nodes: nodes.map((n) => ({
          id: n.id,
          label: labelAll || n.centre ? n.label : undefined,
          title: n.id,
          shape: n.centre ? "star" : "dot",
          size: n.centre ? 22 : labelAll ? 10 : 8,
          borderWidth: 1,
          color: { background: colourOf(n.type, types), border: colourOf(n.type, types), highlight: { border: "#2F3FB8", background: colourOf(n.type, types) } },
          opacity: n.dim ? 0.25 : 1,
          font: { size: 12, face: FACE, color: n.dim ? "#9FB0B9" : "#14232B" },
        })),
        edges: edges.map((e) => ({
          from: e.from,
          to: e.to,
          arrows: "to",
          color: { color: "#9FB0B9", highlight: "#2F3FB8" },
          font: { size: 9 },
        })),
      },
      {
        physics: {
          solver: "barnesHut",
          barnesHut: { gravitationalConstant: -6000, springLength: 90, avoidOverlap: 1 },
          stabilization: { iterations: 400 },
        },
        layout: { improvedLayout: false },
        interaction: { hover: true },
      },
    );
    made.on("click", (params: { nodes: string[] }) => {
      if (params.nodes[0]) picked.current(params.nodes[0]);
    });
    network.current = made;
    return () => {
      made.destroy();
      network.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [shape]);
  useEffect(() => {
    const at = network.current as (Network & { selectNodes?: (ids: string[]) => void; unselectAll?: () => void }) | null;
    if (!at) return;
    if (selected && nodes.some((n) => n.id === selected)) at.selectNodes?.([selected]);
    else at.unselectAll?.();
  }, [selected, shape, nodes]);
  const types = [...new Set(nodes.map((n) => n.type))].sort();
  return (
    <div className="viewer-graph-wrap">
      <div ref={box} className="viewer-graph" aria-label="The record as a graph" role="img" />
      <div className="viewer-graph-key" aria-label="Types">
        {types.map((t) => (
          <span key={t}><span className="viewer-swatch" style={{ background: colourOf(t, types), display: "inline-block", width: 11, height: 11, minWidth: 11, borderRadius: 6 }} /> {t}</span>
        ))}
      </div>
      {selected ? <div className="viewer-muted">Selected: {selected}</div> : null}
    </div>
  );
}
