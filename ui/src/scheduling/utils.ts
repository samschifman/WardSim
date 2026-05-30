// SPDX-License-Identifier: Apache-2.0

export const MS_PER_DAY = 86_400_000;

export function startOfDayAt6(date: Date): number {
  const d = new Date(date);
  d.setHours(6, 0, 0, 0);
  return d.getTime();
}
