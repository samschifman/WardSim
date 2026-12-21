// SPDX-License-Identifier: Apache-2.0
import { Component, type ErrorInfo, type ReactNode } from "react";

import "../viewer/viewer.css";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
}

/** A page that failed says so, in the viewer's look, with a way to reload and the way to the runs. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("ErrorBoundary caught:", error, info);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="viewer-message" role="alert">
        <h2>Something went wrong</h2>
        <p>An unexpected error occurred. Try reloading the page.</p>
        <p>
          <button type="button" onClick={() => window.location.reload()}>Reload</button> <a href="/viewer">See the runs</a>
        </p>
        <details>
          <summary>Details</summary>
          <pre>{this.state.error.message}</pre>
        </details>
      </div>
    );
  }
}
