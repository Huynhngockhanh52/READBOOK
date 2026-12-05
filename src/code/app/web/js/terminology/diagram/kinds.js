// Layouts of the 7 diagram kinds (pure). Each takes the diagram object and returns {w, h, shapes} (see shapes.js);
// `tone` gives each part its colour, as in the mock-up (one colour per entity, edges in the colour of their source).
import { W, arrow, box, boxHeight, curve, wrap } from "./shapes.js";

const PAD = 22;

/** Level of each node: 0 for those nothing points to, else one more than the deepest node pointing to it. */
function levels(d) {
  const lv = new Map(d.nodes.map((n) => [n.id, 0]));
  for (let round = 0; round < d.nodes.length; round++) {
    let moved = false;
    for (const [a, b] of d.edges || []) if (lv.has(a) && lv.has(b) && lv.get(b) < lv.get(a) + 1) { lv.set(b, lv.get(a) + 1); moved = true; }
    if (!moved) break;
  }
  return lv;
}

/** flow: a chain goes left to right in rows; a flow that branches is laid out in levels (flowLevels). */
function flow(d) {
  const lv = levels(d), count = new Map();
  for (const v of lv.values()) count.set(v, (count.get(v) || 0) + 1);
  return [...count.values()].some((n) => n > 1) ? flowLevels(d, lv) : flowChain(d);
}

/** Columns left to right (rows top to bottom when there are more than 4 levels), the nodes of a level stacked. */
function flowLevels(d, lv) {
  const cols = [];
  d.nodes.forEach((n, i) => { const v = lv.get(n.id); (cols[v] ||= []).push({ n, tone: i % 7 }); });
  const across = cols.length <= 4, shapes = [], at = new Map();
  const longest = Math.max(0, ...(d.edges || []).map((e) => String(e[2] || "").length));
  if (across) {
    const gap = Math.min(110, Math.max(48, longest * 7 + 22)), bw = (W - 2 * PAD - gap * (cols.length - 1)) / cols.length, vgap = 18;
    const hs = cols.map((c) => c.map(({ n }) => boxHeight(n.label, bw, 56, 15, n.note)));
    const colH = hs.map((h) => h.reduce((a, b) => a + b, 0) + vgap * (h.length - 1)), H = Math.max(...colH);
    cols.forEach((c, ci) => {
      let y = PAD + (H - colH[ci]) / 2;
      c.forEach((it, k) => { at.set(it.n.id, { ...it, x: PAD + ci * (bw + gap), y, w: bw, h: hs[ci][k] }); y += hs[ci][k] + vgap; });
    });
    for (const [a, b, label] of d.edges || []) {
      const p = at.get(a), q = at.get(b);
      if (p && q) shapes.push(...curve(b, p.x + p.w, p.y + p.h / 2, q.x, q.y + q.h / 2, label, p.tone, "h"));
    }
    for (const it of at.values()) shapes.push(...box(it.n.id, it.x, it.y, it.w, it.h, it.n.label, { note: it.n.note, tone: it.tone }));
    return { w: W, h: PAD * 2 + H, shapes };
  }
  const per = Math.max(...cols.map((c) => c.length)), gap = 18, bw = Math.min(200, (W - 2 * PAD - gap * (per - 1)) / per), rowGap = 58;
  const bh = Math.max(...d.nodes.map((n) => boxHeight(n.label, bw, 56, 15, n.note)));
  cols.forEach((c, ri) => {
    const span = c.length * bw + (c.length - 1) * gap, x0 = (W - span) / 2;
    c.forEach((it, k) => at.set(it.n.id, { ...it, x: x0 + k * (bw + gap), y: PAD + ri * (bh + rowGap), w: bw, h: bh }));
  });
  for (const [a, b, label] of d.edges || []) {
    const p = at.get(a), q = at.get(b);
    if (p && q) shapes.push(...curve(b, p.x + p.w / 2, p.y + p.h, q.x + q.w / 2, q.y, label, p.tone, "v"));
  }
  for (const it of at.values()) shapes.push(...box(it.n.id, it.x, it.y, it.w, it.h, it.n.label, { note: it.n.note, tone: it.tone }));
  return { w: W, h: PAD * 2 + cols.length * bh + (cols.length - 1) * rowGap, shapes };
}

/** A chain: boxes left to right (up to 4 a row, the next row running back), arrows between them. */
function flowChain(d) {
  const longest = Math.max(0, ...(d.edges || []).map((e) => String(e[2] || "").length));
  const gap = Math.min(130, Math.max(54, longest * 7.4 + 24));
  let per = Math.min(4, d.nodes.length), bw = 0;
  for (; per > 1; per--) { bw = (W - 2 * PAD - gap * (per - 1)) / per; if (bw >= 124) break; }
  if (per === 1) bw = Math.min(260, W - 2 * PAD);
  const bh = Math.max(...d.nodes.map((n) => boxHeight(n.label, bw, 60, 15, n.note)));
  const rowGap = 74, at = new Map();
  d.nodes.forEach((n, i) => {
    const row = Math.floor(i / per), col = row % 2 ? per - 1 - (i % per) : i % per;     // snake: the next row runs back
    at.set(n.id, { x: PAD + col * (bw + gap), y: PAD + row * (bh + rowGap), n, tone: i % 7 });
  });
  const shapes = [];
  for (const [from, to, label] of d.edges || []) {
    const a = at.get(from), b = at.get(to);
    if (!a || !b) continue;
    if (a.y === b.y) {
      const right = b.x > a.x, far = Math.abs(b.x - a.x) > bw + gap + 1;
      if (far) shapes.push(...arrow(to, a.x + bw / 2, a.y, b.x + bw / 2, b.y, label, a.tone, 46));          // over the boxes between
      else shapes.push(...arrow(to, right ? a.x + bw : a.x, a.y + bh / 2, right ? b.x : b.x + bw, b.y + bh / 2, label, a.tone));
    } else {
      const down = b.y > a.y;
      shapes.push(...arrow(to, a.x + bw / 2, down ? a.y + bh : a.y, b.x + bw / 2, down ? b.y : b.y + bh, label, a.tone, a.x === b.x ? 0 : 18));
    }
  }
  for (const { x, y, n, tone } of at.values()) shapes.push(...box(n.id, x, y, bw, bh, n.label, { note: n.note, tone }));
  const rows = Math.ceil(d.nodes.length / per);
  return { w: W, h: PAD * 2 + rows * bh + (rows - 1) * rowGap, shapes };
}

/** layers: bands stacked bottom to top (the first layer at the bottom), each a little narrower than the one under it. */
function layers(d) {
  const bh = 60, gap = 10, n = d.layers.length, shapes = [];
  d.layers.forEach((l, i) => {
    const y = PAD + (n - 1 - i) * (bh + gap), w = W - 2 * PAD - i * 28;
    shapes.push(...box(l.id, (W - w) / 2, y, w, bh, l.label, { note: l.note, tone: i % 7, cls: "layer" }));
  });
  return { w: W, h: PAD * 2 + n * bh + (n - 1) * gap, shapes };
}

/** compare: two columns, a coloured title over each, one card per item. */
function compare(d) {
  const colW = (W - 3 * PAD) / 2, shapes = [];
  let h = 0;
  [d.a, d.b].forEach((side, c) => {
    const x = PAD + c * (colW + PAD), tone = c ? 5 : 0;
    shapes.push({ type: "rect", x: x + colW / 2 - 90, y: PAD, w: 180, h: 32, rx: 16, tone, cls: "pill" });
    shapes.push({ type: "text", x: x + colW / 2, y: PAD + 22, text: wrap(side.title, 170, 15)[0], size: 15, anchor: "middle", tone, cls: "pill-label" });
    let y = PAD + 46;
    for (const it of side.items) {
      const bh = boxHeight(it.text, colW, 50);
      shapes.push(...box(it.id, x, y, colW, bh, it.text, { tone }));
      y += bh + 10;
    }
    h = Math.max(h, y);
  });
  return { w: W, h: h + PAD - 10, shapes };
}

/** bars: horizontal bars, label on the left, value at the end; the longest value fills the width. */
function bars(d) {
  const lw = 170, bh = 30, gap = 14, max = Math.max(...d.items.map((x) => Math.abs(x.value))) || 1, shapes = [];
  const full = W - 2 * PAD - lw - 70, pct = d.unit === "%" && max <= 1;
  d.items.forEach((it, i) => {
    const y = PAD + i * (bh + gap), w = Math.max(6, (Math.abs(it.value) / max) * full);
    shapes.push({ type: "text", ref: it.id, x: PAD + lw - 12, y: y + bh / 2 + 5, text: wrap(it.label, lw - 12)[0], size: 15, anchor: "end", cls: "label" });
    shapes.push({ type: "rect", ref: it.id, x: PAD + lw, y, w, h: bh, rx: 8, tone: i % 7, cls: "bar" });
    const shown = pct ? `${Math.round(it.value * 100)}%` : `${it.value}${d.unit && d.unit !== "%" ? ` ${d.unit}` : d.unit || ""}`;
    shapes.push({ type: "text", ref: it.id, x: PAD + lw + w + 10, y: y + bh / 2 + 5, text: shown, size: 14, anchor: "start", tone: i % 7, cls: "value" });
  });
  return { w: W, h: PAD * 2 + d.items.length * (bh + gap) - gap, shapes };
}

/** matrix: a grid with row and column headers; ids r<i>c<j> per cell, row<i> / col<j> for whole lines. */
function matrix(d) {
  const hw = 150, cw = Math.min(150, (W - 2 * PAD - hw) / d.cols.length), ch = 46, shapes = [];
  const x0 = PAD + hw, y0 = PAD + 36;
  d.cols.forEach((c, j) => shapes.push({ type: "text", ref: `col${j}`, x: x0 + j * cw + cw / 2, y: PAD + 22, text: wrap(c, cw - 8, 14)[0], size: 14, anchor: "middle", tone: 0, cls: "head" }));
  d.rows.forEach((r, i) => {
    shapes.push({ type: "text", ref: `row${i}`, x: x0 - 12, y: y0 + i * ch + ch / 2 + 5, text: wrap(r, hw - 12, 14)[0], size: 14, anchor: "end", tone: 5, cls: "head" });
    d.cols.forEach((_, j) => {
      const x = x0 + j * cw, y = y0 + i * ch;
      shapes.push({ type: "rect", ref: `r${i}c${j}`, x, y, w: cw - 6, h: ch - 6, rx: 8, tone: (i + j) % 2 ? 2 : 0, cls: "cell" });
      shapes.push({ type: "text", ref: `r${i}c${j}`, x: x + cw / 2 - 3, y: y + ch / 2 + 2, text: wrap(d.cells[i][j], cw - 14, 14)[0], size: 14, anchor: "middle", cls: "label" });
    });
  });
  return { w: W, h: y0 + d.rows.length * ch + PAD - 6, shapes };
}

/** timeline: a line across, events spaced evenly, labels alternating above and below. */
function timeline(d) {
  const n = d.events.length, y = 130, step = (W - 2 * PAD - 70) / Math.max(1, n - 1), shapes = [];
  shapes.push({ type: "path", d: `M ${PAD} ${y} L ${W - PAD} ${y}`, cls: "axis", arrow: true });
  d.events.forEach((e, i) => {
    const x = PAD + 35 + i * step, up = i % 2 === 0, lines = wrap(e.label, Math.min(160, step + 20), 14);
    shapes.push({ type: "rect", ref: e.id, x: x - 9, y: y - 9, w: 18, h: 18, rx: 9, tone: i % 7, cls: "dot" });
    shapes.push({ type: "text", ref: e.id, x, y: up ? y - 26 - lines.length * 18 : y + 34, text: e.when, size: 15, anchor: "middle", tone: i % 7, cls: "when" });
    lines.forEach((t, k) => shapes.push({ type: "text", ref: e.id, x, y: up ? y - 24 - (lines.length - 1 - k) * 18 : y + 54 + k * 18, text: t, size: 14, anchor: "middle", cls: "label" }));
  });
  return { w: W, h: 260, shapes };
}

/** tree: top-down; leaves spread evenly, each parent centred over its children; a colour per top branch. */
function tree(d) {
  const bw = 150, bh = 54, gapX = 16, rowH = 96, shapes = [], spots = [];
  let leaf = 0;
  const place = (node, depth, tone) => {
    const kids = node.children || [];
    const xs = kids.map((k, i) => place(k, depth + 1, depth === 0 ? (i + 1) % 7 : tone));
    const x = kids.length ? (xs[0] + xs[xs.length - 1]) / 2 : leaf++ * (bw + gapX);
    spots.push({ node, x, y: depth * rowH, tone });
    xs.forEach((cx, i) => spots.push({ edge: [node.id, kids[i].id], from: [x, depth * rowH], to: [cx, (depth + 1) * rowH], tone: depth === 0 ? (i + 1) % 7 : tone }));
    return x;
  };
  place(d.root, 0, 0);
  const span = Math.max(...spots.filter((s) => s.node).map((s) => s.x)) + bw;
  const scale = Math.min(1, (W - 2 * PAD) / span), off = (W - span * scale) / 2;
  const X = (x) => off + x * scale, w = bw * scale;
  let depth = 0;
  for (const s of spots) if (s.edge) shapes.push(...arrow(s.edge[1], X(s.from[0]) + w / 2, PAD + s.from[1] + bh, X(s.to[0]) + w / 2, PAD + s.to[1], "", s.tone));
  for (const s of spots) if (s.node) { shapes.push(...box(s.node.id, X(s.x), PAD + s.y, w, bh, s.node.label, { size: scale < 0.85 ? 13.5 : 15, tone: s.tone })); depth = Math.max(depth, s.y); }
  return { w: W, h: PAD * 2 + depth + bh, shapes };
}

/** weigh (as the attention mock-up): the query on top, an arc to every item (thicker = higher score), coloured chips
 * under the items, the best `top` items flowing into a bar (the query first when merge_query), the result under it.
 * Parts: each item, "query", "scores" (arcs + numbers), "chips", "merge" (flows + bar), "result". */
function weigh(d) {
  const TONES = [0, 1, 2, 3, 4, 6], QT = 5, RT = 2, n = d.items.length, gap = 10;
  const tone = (i) => TONES[i % TONES.length];
  const want = d.items.map((it) => Math.max(72, String(it.label).length * 8.2 + 26));
  const k = Math.min(1, (W - 2 * PAD - gap * (n - 1)) / want.reduce((a, b) => a + b, 0));
  const ws = want.map((w) => w * k), size = k < 0.8 ? 13.5 : 15;
  const ih = Math.max(...d.items.map((it, i) => boxHeight(it.label, ws[i], 44, size)));
  const qw = Math.min(W - 2 * PAD, Math.max(140, String(d.query).length * 8.6 + 40)), qh = boxHeight(d.query, qw, 42), qx = W / 2;
  const ty = PAD + qh + 62, maxS = Math.max(...d.items.map((it) => Math.abs(it.score))) || 1;
  let x = (W - ws.reduce((a, b) => a + b, 0) - gap * (n - 1)) / 2;
  const at = d.items.map((it, i) => { const o = { it, i, x, w: ws[i], cx: x + ws[i] / 2, tone: tone(i), norm: Math.abs(it.score) / maxS }; x += ws[i] + gap; return o; });
  const fmt = (v) => (d.unit === "%" ? `${Math.round(v * 100)}%` : String(v).replace(".", ","));
  const shapes = [];
  for (const o of at) {                                                       // arcs from the query to every item
    const y1 = PAD + qh, y2 = ty - 2, m = (y1 + y2) / 2;
    shapes.push({ type: "path", ref: "scores", d: `M ${qx} ${y1} C ${qx} ${m + 6}, ${o.cx} ${m - 6}, ${o.cx} ${y2}`, tone: 0, cls: "arc",
      width: Math.max(1.2, o.norm * 9), opacity: 0.25 + 0.75 * o.norm });
  }
  shapes.push(...box("query", (W - qw) / 2, PAD, qw, qh, d.query, { tone: QT }));
  for (const o of at) shapes.push(...box(o.it.id, o.x, ty, o.w, ih, o.it.label, { size, tone: o.tone }));
  for (const o of at) shapes.push({ type: "text", ref: "scores", x: o.cx + (o.cx < qx ? -16 : 16), y: ty - 9, text: fmt(o.it.score), size: 13, anchor: "middle", tone: 0, cls: "edge-label" });
  let below = ty + ih;
  if (d.chips) {                                                              // the vector of each item: lettered or plain chips
    // short marks (Q, K, V) go inside the chips; longer words become the caption under plain chips
    const marks = Array.isArray(d.chips) ? d.chips.slice(0, 4).map(String) : null;
    const letters = marks && marks.every((m) => m.length <= 3) ? marks : null, caption = marks && !letters ? marks.join(" → ") : d.chips;
    const cw = letters ? 19 : 12, cnt = letters ? letters.length : 4;
    for (const o of at) for (let j = 0; j < cnt; j++) {
      const cx = o.cx - (cnt * (cw + 2)) / 2 + j * (cw + 2);
      shapes.push({ type: "rect", ref: "chips", x: cx, y: below + 7, w: cw, h: 15, rx: 3, tone: letters ? [QT, 0, RT, 3][j] : o.tone, cls: "chip",
        opacity: letters ? 1 : 0.45 + 0.15 * ((o.i + j) % 4) });
      if (letters) shapes.push({ type: "text", ref: "chips", x: cx + cw / 2, y: below + 18.5, text: letters[j], size: 10.5, anchor: "middle", cls: "chip-label" });
    }
    if (!letters) shapes.push({ type: "text", ref: "chips", x: at[n - 1].x + at[n - 1].w, y: below + 38, text: `↑ ${caption}`, size: 12.5, anchor: "end", cls: "note" });
    below += letters ? 26 : 42;
  }
  const taken = [...at].sort((a, b) => b.it.score - a.it.score).slice(0, d.top || n);
  const sum = taken.reduce((a, o) => a + Math.abs(o.it.score), 0) || 1;
  const merge = String(d.merge || ""), lw = merge ? Math.min(210, merge.length * 8 + 22) : 0;
  const bx = PAD + lw, bw = W - PAD - bx, by = below + 72, qShare = d.merge_query ? 0.22 : 0;
  let acc = bx;
  const segs = [];
  if (d.merge_query) { segs.push({ x: acc, w: qShare * bw, tone: QT, text: "Câu hỏi" }); acc += qShare * bw; }
  for (const o of taken) {
    const share = (Math.abs(o.it.score) / sum) * (1 - qShare);
    segs.push({ x: acc, w: share * bw, tone: o.tone, o, share, text: String(o.it.label) });
    acc += share * bw;
  }
  for (const g of segs) if (g.o) {                                            // flows from the taken items into their segment
    const x1 = g.o.cx, y1 = below + 2, x2 = g.x + g.w / 2, m = (y1 + by) / 2;
    shapes.push({ type: "path", ref: "merge", d: `M ${x1} ${y1} C ${x1} ${m + 8}, ${x2} ${m - 8}, ${x2} ${by}`, tone: g.tone, cls: "flow",
      width: Math.max(1.5, g.share * 14), opacity: 0.4 + 0.6 * Math.min(1, g.share * 2) });
  }
  if (taken.length < n) for (const o of taken) shapes.push({ type: "rect", ref: "merge", x: o.x - 3, y: ty - 3, w: o.w + 6, h: ih + 6, rx: 14, tone: 0, cls: "pick" });
  for (const g of segs) {
    shapes.push({ type: "rect", ref: "merge", x: g.x, y: by, w: Math.max(2, g.w - 2), h: 30, rx: 3, tone: g.tone, cls: "seg" });
    const pct = d.merge_query ? "" : `${Math.round(g.share * 100)}%`, room = g.w - 12;
    const label = room > 70 ? wrap(g.text, room - (pct ? 34 : 0), 12.5)[0] : "";
    const text = [label, room > 26 ? pct : ""].filter(Boolean).join(" ");
    if (text) shapes.push({ type: "text", ref: "merge", x: g.x + g.w / 2, y: by + 19.5, text, size: 12.5, anchor: "middle", cls: "inbar" });
  }
  if (merge) shapes.push({ type: "text", ref: "merge", x: bx - 10, y: by + 20, text: `${merge} =`, size: 14, anchor: "end", cls: "label" });
  let h = by + 30;
  if (d.result) {
    const rw = Math.min(W - 2 * PAD, String(d.result).length * 8.2 + 44), rh = boxHeight(d.result, rw, 42), ry = by + 30 + 30;
    shapes.push({ type: "path", ref: "result", d: `M ${W / 2} ${by + 30} L ${W / 2} ${ry - 2}`, tone: RT, cls: "flow", width: 3 });
    shapes.push(...box("result", (W - rw) / 2, ry, rw, rh, d.result, { tone: RT }));
    h = ry + rh;
  }
  return { w: W, h: h + PAD, shapes };
}

export const KINDS = { flow, layers, compare, bars, matrix, timeline, tree, weigh };
