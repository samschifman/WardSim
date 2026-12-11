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

export function Graph({ nodes, edges, selected, onSelect }: {
  nodes: GraphNode[];
  edges: { from: string; to: string }[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  const box = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!box.current) return;
    const types = [...new Set(nodes.map((n) => n.type))].sort();
    const labelAll = nodes.length <= LABELLED;
    const network = new Network(
      box.current,
      {
        nodes: nodes.map((n) => ({
          id: n.id,
          label: labelAll || n.centre ? n.label : undefined,
          title: n.id,
          shape: n.centre ? "star" : "dot",
          size: n.centre ? 22 : labelAll ? 10 : 8,
          borderWidth: n.id === selected ? 4 : 1,
          color: { background: colourOf(n.type, types), border: n.id === selected ? "#000" : colourOf(n.type, types) },
          opacity: n.dim ? 0.25 : 1,
          font: { size: 11, color: n.dim ? "#bbb" : "#222" },
        })),
        edges: edges.map((e) => ({
          from: e.from,
          to: e.to,
          arrows: "to",
          color: { color: "#9aa5b1" },
          label: selected && (e.from === selected || e.to === selected) ? "refers to" : undefined,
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
    network.on("click", (params: { nodes: string[] }) => {
      if (params.nodes[0]) onSelect(params.nodes[0]);
    });
    return () => network.destroy();
  }, [nodes, edges, selected, onSelect]);
  const types = [...new Set(nodes.map((n) => n.type))].sort();
  return (
    <div className="viewer-graph-wrap">
      <div ref={box} className="viewer-graph" aria-label="The record as a graph" role="img" />
      <div className="viewer-graph-key" aria-label="Types">
        {types.map((t) => (
          <span key={t}><span className="viewer-swatch" style={{ background: colourOf(t, types), display: "inline-block", width: 10, height: 10, borderRadius: 5 }} /> {t}</span>
        ))}
      </div>
      {selected ? <div className="viewer-muted">Selected: {selected}</div> : null}
    </div>
  );
}
