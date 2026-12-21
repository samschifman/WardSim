// SPDX-License-Identifier: Apache-2.0
/**
 * The one bar every page has (0.10.1; decision 434): WardSim, Runs, Record, what this page is as a
 * trail, and the clock where there is one. Drawn with the viewer's header classes. A page that
 * embeds the viewer (`?embed=1`) draws none of it.
 */
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

export type Place = "runs" | "record" | null;

export function TopBar({
  current = null,
  trail,
  clock,
  children,
}: {
  /** Which of Runs and Record this page is, if either. */
  current?: Place;
  /** What this page is: every part but the last a link. */
  trail?: ReactNode;
  /** The simulated clock, where the page has one. */
  clock?: ReactNode;
  /** A second row of controls (the viewer's View, Lens and Size). */
  children?: ReactNode;
}) {
  return (
    <header className="viewer-header viewer-topbar">
      <Link className="viewer-brand" to="/viewer">WardSim</Link>
      <nav className="viewer-places" aria-label="WardSim">
        <Link to="/viewer" aria-current={current === "runs" ? "page" : undefined}>Runs</Link>
        <Link to="/ehr" aria-current={current === "record" ? "page" : undefined}>Record</Link>
      </nav>
      {trail ? <span className="viewer-run viewer-trail-bar">{trail}</span> : null}
      {clock}
      {children ? <div className="viewer-header-row">{children}</div> : null}
    </header>
  );
}

/** The parts of a trail, a separator between each. */
export function Trail({ parts }: { parts: ReactNode[] }) {
  return (
    <>
      {parts.map((p, i) => (
        <span key={i}>
          {i > 0 ? <span className="viewer-trail-sep" aria-hidden="true">›</span> : null}
          {p}
        </span>
      ))}
    </>
  );
}
