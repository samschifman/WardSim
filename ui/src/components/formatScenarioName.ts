// SPDX-License-Identifier: Apache-2.0
export function formatScenarioName(id: string): string {
  return id
    .replace(/[-_]/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}
