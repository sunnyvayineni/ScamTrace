import type { Reason } from "./api";

export type Piece = { text: string; notes: number[]; ends: number[] };   // ends: notes whose number is printed after this piece

/** Cuts a message into plain and highlighted pieces.
 *  The server counts whole characters, but JavaScript counts an emoji as two, so we split
 *  into real characters first. Otherwise every highlight after an emoji would be off. */
export function cut(text: string, reasons: Pick<Reason, "spans">[]): Piece[] {
  const chars = Array.from(text);
  const edges = new Set([0, chars.length]);
  reasons.forEach((r) => r.spans.forEach(([a, b]) => { edges.add(Math.min(a, chars.length)); edges.add(Math.min(b, chars.length)); }));
  const sorted = [...edges].sort((a, b) => a - b);
  return sorted.slice(0, -1).map((start, i) => ({
    ends: reasons.flatMap((r, n) => (r.spans[0] && Math.min(r.spans[0][1], chars.length) === sorted[i + 1] ? [n + 1] : [])),
    text: chars.slice(start, sorted[i + 1]).join(""),
    notes: reasons.flatMap((r, n) => (r.spans.some(([a, b]) => a <= start && sorted[i + 1] <= b) ? [n + 1] : [])),
  }));
}
