// SPDX-License-Identifier: Apache-2.0
/** The simulated moment in a header: its date, and its time of day the largest thing there. */
export function Clock({ text }: { text: string }) {
  const at = text.lastIndexOf(" ");
  return (
    <span className="viewer-clock" aria-label="Simulated time">
      {at > 0 ? (
        <>
          <span className="viewer-clock-date">{text.slice(0, at)}</span> <span className="viewer-clock-time">{text.slice(at + 1)}</span>
        </>
      ) : (
        text
      )}
    </span>
  );
}
