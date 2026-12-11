// SPDX-License-Identifier: Apache-2.0
/** A selection is "kind:id": one thing, of any kind (VIEWER_DESIGN §4.4). */
export function parseSelection(selection: string): { kind: string; id: string } {
  const at = selection.indexOf(":");
  return at < 0 ? { kind: "", id: selection } : { kind: selection.slice(0, at), id: selection.slice(at + 1) };
}
