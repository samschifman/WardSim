// SPDX-License-Identifier: Apache-2.0
/** The record page shell (H52; VIEWER_DESIGN §4.7): a one-line banner that says what kind of
 * record it is; sections as counts that filter; a list; a visual beside it; and a Back that says
 * where it goes. */
import type { ReactNode } from "react";

export interface Section {
  key: string;
  label: string;
  count: number;
}

export function RecordShell({ kind, banner, sections, active, onSection, list, visual, back }: {
  kind: string;
  banner: ReactNode;
  sections: Section[];
  active: string;
  onSection: (key: string) => void;
  list: ReactNode;
  visual: ReactNode;
  back: { label: string; go: () => void };
}) {
  return (
    <section className="viewer-record" aria-label={`${kind} record`}>
      <div className="viewer-record-banner">
        <button type="button" onClick={back.go}>← {back.label}</button>
        <span className="viewer-card-kind">{kind} record</span>
        <span className="viewer-record-who">{banner}</span>
      </div>
      <div className="viewer-record-sections" role="tablist" aria-label="Sections">
        {sections.map((s) => (
          <button key={s.key} type="button" role="tab" aria-selected={active === s.key} onClick={() => onSection(s.key)}>
            {s.label} <span className="viewer-count">{s.count}</span>
          </button>
        ))}
      </div>
      <div className="viewer-record-body">
        <div className="viewer-record-list">{list}</div>
        <div className="viewer-record-visual">{visual}</div>
      </div>
    </section>
  );
}
