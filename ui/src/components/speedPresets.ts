// SPDX-License-Identifier: Apache-2.0

export const DEFAULT_FACTOR = 60;

export const SPEED_PRESETS: { label: string; value: string }[] = [
  { label: "Real-time", value: "1" },
  { label: "1 sec = 1 min", value: "60" },
  { label: "1 sec = 5 min", value: "300" },
  { label: "1 sec = 15 min", value: "900" },
  { label: "1 sec = 1 hour", value: "3600" },
  { label: "1 sec = 4 hours", value: "14400" },
  { label: "1 sec = 12 hours", value: "43200" },
  { label: "1 sec = 1 day", value: "86400" },
  { label: "1 sec = 2 days", value: "172800" },
  { label: "1 sec = 1 week", value: "604800" },
];

export function factorToPresetValue(factor: number): string {
  let closest = SPEED_PRESETS[0];
  let minDist = Infinity;
  for (const preset of SPEED_PRESETS) {
    const dist = Math.abs(factor - Number(preset.value));
    if (dist < minDist) {
      minDist = dist;
      closest = preset;
    }
  }
  return closest.value;
}
