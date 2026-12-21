// SPDX-License-Identifier: Apache-2.0
/** What a dead address shows (0.10.1, N7), and what a run that cannot be opened shows (N8): what
 * was not found, in plain words, and the way to the run list. */
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { TopBar } from "./TopBar";
import { useTitle } from "./useTitle";
import "../viewer/viewer.css";

export function Missing({ title, detail, children }: { title: ReactNode; detail?: ReactNode; children?: ReactNode }) {
  return (
    <div className="viewer-missing" role="alert">
      <h2>{title}</h2>
      {detail ? <p>{detail}</p> : null}
      <div className="viewer-actions">
        <Link className="viewer-go" to="/viewer">See the runs</Link>
        {children}
      </div>
    </div>
  );
}

export function NotFound() {
  useTitle("Not found");
  return (
    <div className="viewer viewer-page">
      <TopBar />
      <main className="viewer-stage">
        <Missing title="There is no page here" detail={`Nothing is at ${window.location.pathname}. The address may be mistyped, or the page may have moved.`} />
      </main>
    </div>
  );
}
