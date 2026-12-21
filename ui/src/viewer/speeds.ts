// SPDX-License-Identifier: Apache-2.0
/** The speeds offered, in simulated seconds a wall second; `0` is as fast as it goes. */
const SPEEDS: { factor: number; label: string }[] = [
  { factor: 0, label: "as fast as it goes" },
  { factor: 1, label: "real time" },
  { factor: 60, label: "a minute a second" },
  { factor: 600, label: "ten minutes a second" },
  { factor: 3600, label: "an hour a second" },
];

/** The options for a clock at `factor`: the usual ones, and the clock's own if it is another. */
export function speedOptions(factor: number | null): { factor: number; label: string }[] {
  if (factor == null || SPEEDS.some((s) => s.factor === factor)) return SPEEDS;
  return [...SPEEDS, { factor, label: `${factor} simulated seconds a second` }];
}
