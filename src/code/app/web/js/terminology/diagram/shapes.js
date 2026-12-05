// Small helpers for the diagram layouts (pure): boxes with wrapped labels, arrows. A layout is {w, h, shapes}; a shape
// is {type: rect | text | path, ...geometry, ref?: id it belongs to (shown with it), tone?: colour index, cls?: style}.
export const W = 720;                                  // drawn about the width of the card, so 1 unit ≈ 1 px on screen
const CHAR = 8.2;                                      // average width of a character at 15 px

/** Lines of at most `width` px for `text` (words kept whole). */
export function wrap(text, width, size = 15) {
  const max = Math.max(4, Math.floor(width / (CHAR * size / 15)));
  const out = [];
  let line = "";
  for (const word of String(text).split(/\s+/)) {
    if (line && (line + " " + word).length > max) { out.push(line); line = word; } else line = line ? `${line} ${word}` : word;
  }
  if (line) out.push(line);
  return out.length ? out : [""];
}

/** A rounded box in colour `tone` with its label centred (wrapped) and an optional small note under it. */
export function box(ref, x, y, w, h, label, { cls = "", note = "", size = 15, tone = 0 } = {}) {
  const lines = wrap(label, w - 20, size);
  const noteLines = note ? wrap(note, w - 16, 12.5).slice(0, 2) : [];
  const total = lines.length * (size + 4) + noteLines.length * 16;
  const top = y + h / 2 - total / 2 + size - 2;
  const out = [{ type: "rect", ref, x, y, w, h, rx: 12, tone, cls: `box ${cls}`.trim() }];
  lines.forEach((t, i) => out.push({ type: "text", ref, x: x + w / 2, y: top + i * (size + 4), text: t, size, anchor: "middle", tone, cls: "label" }));
  noteLines.forEach((t, i) => out.push({ type: "text", ref, x: x + w / 2, y: top + lines.length * (size + 4) + i * 16, text: t, size: 12.5, anchor: "middle", tone, cls: "note" }));
  return out;
}

/** The height a box needs for its label (and note) at width `w`. */
export const boxHeight = (label, w, min = 56, size = 15, note = "") =>
  Math.max(min, wrap(label, w - 20, size).length * (size + 4) + (note ? Math.min(2, wrap(note, w - 16, 12.5).length) * 16 : 0) + 24);

/** An arrow (curved by `bend` px) from (x1, y1) to (x2, y2) in colour `tone`, with an optional label at its middle. */
export function arrow(ref, x1, y1, x2, y2, label = "", tone = 0, bend = 0) {
  const mx = (x1 + x2) / 2, my = (y1 + y2) / 2 - bend;
  const out = [{ type: "path", ref, d: bend ? `M ${x1} ${y1} Q ${mx} ${my} ${x2} ${y2}` : `M ${x1} ${y1} L ${x2} ${y2}`, tone, cls: "edge", arrow: true }];
  if (label) out.push({ type: "text", ref, x: mx, y: (y1 + y2) / 2 - bend / 2 - 9, text: label, size: 12.5, anchor: "middle", tone, cls: "edge-label" });
  return out;
}

/** A smooth S-curve from (x1, y1) to (x2, y2): leaving and arriving horizontally (dir "h") or vertically ("v"). */
export function curve(ref, x1, y1, x2, y2, label = "", tone = 0, dir = "h") {
  const c = dir === "h" ? `C ${(x1 + x2) / 2} ${y1}, ${(x1 + x2) / 2} ${y2}, ${x2} ${y2}` : `C ${x1} ${(y1 + y2) / 2}, ${x2} ${(y1 + y2) / 2}, ${x2} ${y2}`;
  const out = [{ type: "path", ref, d: `M ${x1} ${y1} ${c}`, tone, cls: "edge", arrow: true }];
  if (label) out.push({ type: "text", ref, x: (x1 + x2) / 2, y: (y1 + y2) / 2 - 8, text: label, size: 12.5, anchor: "middle", tone, cls: "edge-label" });
  return out;
}
