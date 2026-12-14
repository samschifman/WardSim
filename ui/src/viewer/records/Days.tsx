// SPDX-License-Identifier: Apache-2.0
/** Their days (H52; §4.7a): one row a day, midnight to midnight, each span shaded by status, the
 * playhead on it. Selecting a moment moves the playhead there. */
import { byDay, type Span } from "../model/spans";
import { formatClock } from "../timeline/clock";

const SHADES = ["#FFFFFF", "#16213A", "#8A99A1", "#D5DBE6", "#5B6785", "#EEF1F6"];

export function Days({ spans, start, t, seek }: { spans: Span[]; start: string | null | undefined; t: number; seek: (t: number) => void }) {
  const statuses = [...new Set(spans.map((s) => s.status))];
  const shade = (status: string) => SHADES[statuses.indexOf(status) % SHADES.length];
  const days = byDay(spans);
  return (
    <div className="viewer-days" aria-label="Their days">
      <div className="viewer-days-key">
        {statuses.map((s) => (
          <span key={s}><span className="viewer-swatch" style={{ background: shade(s), border: "1.5px solid #566C78", borderRadius: 2, display: "inline-block", width: 14, height: 12 }} /> {s}</span>
        ))}
      </div>
      {days.map(({ day, spans: row }) => (
        <div key={day} className="viewer-day">
          <span className="viewer-day-label">{formatClock(start, day * 86400).split(" ").slice(0, 4).join(" ")}</span>
          <div
            className="viewer-day-bar"
            role="button"
            tabIndex={0}
            aria-label={`day ${day + 1}`}
            onClick={(e) => {
              const box = e.currentTarget.getBoundingClientRect();
              seek(day * 86400 + Math.max(0, Math.min(1, (e.clientX - box.left) / (box.width || 1))) * 86400);
            }}
            onKeyDown={(e) => { if (e.key === "Enter") seek(day * 86400); }}
          >
            {row.map((s) => (
              <span key={s.from} title={`${s.status}`} style={{ left: `${((s.from - day * 86400) / 864)}%`, width: `${(s.to - s.from) / 864}%`, background: shade(s.status) }} />
            ))}
            {t >= day * 86400 && t < (day + 1) * 86400 ? <span className="viewer-day-playhead" style={{ left: `${(t - day * 86400) / 864}%` }} /> : null}
          </div>
        </div>
      ))}
    </div>
  );
}
