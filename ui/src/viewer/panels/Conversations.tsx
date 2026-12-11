// SPDX-License-Identifier: Apache-2.0
/** A conversation (H55; §4d): the question and the reply together, as one exchange — on a person
 * and on a patient, from the messages in their history. */
import type { Exchange } from "../model/exchanges";
import { formatClock } from "../timeline/clock";
import { designator } from "./identity";

export function Conversations({ exchanges, start, max = 8 }: { exchanges: Exchange[]; start: string | null | undefined; max?: number }) {
  if (!exchanges.length) return null;
  return (
    <>
      <h5>Conversations</h5>
      <ol className="viewer-conversations">
        {exchanges.slice(0, max).map((x) => (
          <li key={x.id} className="viewer-exchange" aria-label={`exchange between ${x.sender} and ${designator(x.owner)}`}>
            <div className="viewer-ask">
              <span className="viewer-time">{formatClock(start, x.sent).split(" ").pop()}</span> <strong>{x.sender}</strong> asked {designator(x.owner)}: “{x.question || x.purpose}”
            </div>
            <div className="viewer-answer">
              {x.answered != null ? (
                <>
                  <span className="viewer-time">{formatClock(start, x.answered).split(" ").pop()}</span> <strong>{designator(x.owner)}</strong> replied: “{x.reply}”
                </>
              ) : (
                <em>no reply yet</em>
              )}
            </div>
          </li>
        ))}
      </ol>
      {exchanges.length > max ? <p className="viewer-muted">and {exchanges.length - max} more</p> : null}
    </>
  );
}
