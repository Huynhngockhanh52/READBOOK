// Editing a table of contents in memory (pure; every function returns new rows, the input is not changed).
// A row is {level 1..3, kind chuong | muc | phu_luc | bo_qua, title, page}.
const clone = (rows) => rows.map((r) => ({ ...r }));
const MAX = 3;

/** Indent (d = +1) or outdent (d = -1) the rows at `idx`; chương ↔ mục follow the level, phụ lục / bỏ qua stay. */
export function indent(rows, idx, d) {
  const out = clone(rows);
  for (const i of idx) {
    const r = out[i];
    if (!r) continue;
    r.level = Math.max(1, Math.min(MAX, r.level + d));
    if (r.kind === "chuong" && r.level > 1) r.kind = "muc";
    if (r.kind === "muc" && r.level === 1) r.kind = "chuong";
  }
  return out;
}

/** Move the selected rows as one block by d (-1 up, +1 down). → {rows, sel} (the new positions of the block). */
export function move(rows, idx, d) {
  const sel = [...idx].sort((a, b) => a - b);
  if (!sel.length || (d < 0 && sel[0] === 0) || (d > 0 && sel[sel.length - 1] === rows.length - 1)) return { rows: clone(rows), sel };
  const block = sel.map((i) => ({ ...rows[i] }));
  const rest = clone(rows).filter((_, i) => !sel.includes(i));
  const at = sel[0] + d;
  rest.splice(at, 0, ...block);
  return { rows: rest, sel: block.map((_, k) => at + k) };
}

/** Join row i with the next one: "1" + "Intro" → "1. Intro"; the page of the next row wins when it has one. */
export function mergeDown(rows, i) {
  if (i < 0 || i >= rows.length - 1) return clone(rows);
  const out = clone(rows), a = out[i], b = out[i + 1];
  const sep = /^\d+$/.test(a.title.trim()) ? ". " : " · ";
  out.splice(i, 2, { ...a, title: `${a.title.trim()}${sep}${b.title.trim()}`, page: b.page ?? a.page });
  return out;
}

/** A new row after i, at the same level ("Mục mới"). */
export function insertAfter(rows, i) {
  const out = clone(rows), ref = out[i] || { level: 1 };
  out.splice(i + 1, 0, { level: ref.level, kind: ref.level === 1 ? "chuong" : "muc", title: "Mục mới", page: null });
  return out;
}

export const removeRows = (rows, idx) => clone(rows).filter((_, i) => !idx.includes(i));
export const setKind = (rows, idx, kind) => clone(rows).map((r, i) => (idx.includes(i) ? { ...r, kind } : r));
