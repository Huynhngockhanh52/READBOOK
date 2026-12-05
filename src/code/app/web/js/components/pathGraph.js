// Learning-path graph of one branch: one lane per level (Cơ bản → Trung cấp → Chuyên sâu), a card per book,
// and running dashed arrows "read A before B". Hovering a book lights up every path through it.
// In editable mode (admin page) clicking book A then book B asks to add A → B, clicking an arrow asks to remove it.
import { isAdmin, LEVEL_LABELS } from "../store.js";
import { h, placeholderColour } from "../utils.js";

const NS = "http://www.w3.org/2000/svg";
const LEVELS = Object.keys(LEVEL_LABELS);
const W = 224, H = 66;          // card size
const GAP_X = 70, GAP_Y = 16;   // between columns / cards (the arrows run in GAP_X)
const LANE_PAD = 12, LANE_GAP = 10, TOP = 40, PAD = 16;
let seq = 0;

function s(tag, attrs = {}, ...kids) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) el.setAttribute(k, v);
  el.append(...kids.flat(Infinity).filter(Boolean));
  return el;
}

/** Topological order (the server keeps every branch free of loops; any leftover is appended). */
function topoOrder(ids, edges) {
  const indeg = new Map(ids.map((id) => [id, 0]));
  const next = new Map(ids.map((id) => [id, []]));
  for (const e of edges) { indeg.set(e.to_id, indeg.get(e.to_id) + 1); next.get(e.from_id).push(e.to_id); }
  const todo = ids.filter((id) => indeg.get(id) === 0), out = [];
  while (todo.length) {
    const id = todo.shift();
    out.push(id);
    for (const n of next.get(id)) { indeg.set(n, indeg.get(n) - 1); if (indeg.get(n) === 0) todo.push(n); }
  }
  return out.concat(ids.filter((id) => !out.includes(id)));
}

/** Columns: each level is a lane; a book that follows another book of the same level moves one column right.
 *  With `steps` from the admin's board ({book id: step}), those steps are the columns and the given order is kept. */
function layout(books, edges, steps) {
  const manual = steps && books.some((b) => (steps[b.id] ?? 0) > 0);
  const byId = new Map(books.map((b) => [b.id, b]));
  const lvl = (id) => LEVELS.indexOf(byId.get(id).level);
  const sub = new Map(books.map((b) => [b.id, 0]));
  const preds = new Map(books.map((b) => [b.id, []]));
  for (const e of edges) preds.get(e.to_id).push(e.from_id);
  if (manual) {
    for (const level of LEVELS) {
      const inLevel = books.filter((b) => b.level === level);
      const used = [...new Set(inLevel.map((b) => steps[b.id] ?? 0))].sort((a, b) => a - b);
      for (const b of inLevel) sub.set(b.id, used.indexOf(steps[b.id] ?? 0));
    }
  } else {
    for (const id of topoOrder(books.map((b) => b.id), edges)) {
      for (const p of preds.get(id)) if (lvl(p) === lvl(id)) sub.set(id, Math.max(sub.get(id), sub.get(p) + 1));
    }
  }
  const given = new Map(books.map((b, i) => [b.id, i]));
  const lanes = LEVELS.map((level, i) => ({ level, i, cols: [] })).filter((ln) => books.some((b) => lvl(b.id) === ln.i));
  for (const ln of lanes) {
    const width = 1 + Math.max(...books.filter((b) => lvl(b.id) === ln.i).map((b) => sub.get(b.id)));
    ln.cols = Array.from({ length: width }, () => []);
    for (const b of books) if (lvl(b.id) === ln.i) ln.cols[sub.get(b.id)].push(b);
  }
  // x of every column, lane rectangles around their columns
  // between the last card of a lane and the first card of the next there is GAP_X + LANE_GAP for the arrows
  let x = PAD;
  const columns = [];
  for (const ln of lanes) {
    ln.x = x;
    let cx = x + LANE_PAD;
    for (const col of ln.cols) { columns.push({ x: cx, books: col }); cx += W + GAP_X; }
    ln.w = cx - GAP_X + LANE_PAD - ln.x;
    x = ln.x + ln.w + GAP_X + LANE_GAP - 2 * LANE_PAD;
  }
  const last = lanes[lanes.length - 1];
  const rows = Math.max(1, ...columns.map((c) => c.books.length));
  const height = TOP + rows * (H + GAP_Y) - GAP_Y + PAD;
  // order each column by the average height of its predecessors (fewer crossings), then year and title
  const pos = new Map();
  for (const col of columns) {
    const key = (b) => {
      const ys = preds.get(b.id).map((p) => pos.get(p)?.y).filter((y) => y != null);
      return ys.length ? ys.reduce((a, c) => a + c, 0) / ys.length : Infinity;
    };
    if (manual) col.books.sort((a, b) => given.get(a.id) - given.get(b.id));
    else col.books.sort((a, b) => key(a) - key(b) || (a.year || 0) - (b.year || 0) || a.title.localeCompare(b.title));
    const offset = ((rows - col.books.length) * (H + GAP_Y)) / 2;
    col.books.forEach((b, i) => pos.set(b.id, { x: col.x, y: TOP + offset + i * (H + GAP_Y) }));
  }
  return { lanes, pos, width: (last ? last.x + last.w : 0) + PAD, height };
}

function edgePath(a, b) {
  const x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x - 3, y2 = b.y + H / 2;
  const c = x2 > x1 + 20 ? (x2 - x1) / 2 : 90;          // a backwards arrow loops around
  return `M${x1},${y1} C${x1 + c},${y1} ${x2 - c},${y2} ${x2},${y2}`;
}

function card(book, onNode, lit) {
  const done = isAdmin() && book.status === "da_doc";
  return h("button", { class: `pg-card${lit ? (lit(book) ? " hot" : " dim") : ""}`, type: "button", "data-node": book.id, title: book.title,
    onClick: () => onNode?.(book.id) },
    h("span", { class: "pg-cover" }, book.cover
      ? h("img", { src: `/covers/${book.cover}`, alt: "", loading: "lazy" })
      : h("span", { class: "rm-ph", style: `background:${placeholderColour(book.title)}` })),
    h("span", { class: "pg-txt" },
      h("span", { class: "pg-title" }, book.title),
      h("span", { class: "pg-meta" }, book.year || "", done ? h("span", { class: "pg-done" }, "  đã đọc") : null)));
}

/**
 * books: the branch's books that have a level; links: {id, from_id, to_id, note}.
 * opts: { editable, selected, onNode(id), onEdge(link), label }
 */
export function pathGraph(books, links, opts = {}) {
  const ids = new Set(books.map((b) => b.id));
  const edges = links.filter((l) => ids.has(l.from_id) && ids.has(l.to_id));
  const { lanes, pos, width, height } = layout(books, edges, opts.steps);
  const uid = `pg${++seq}`;
  const titleOf = new Map(books.map((b) => [b.id, b.title]));

  const tip = (id, cls) => s("marker", { id, viewBox: "0 0 10 10", refX: "8", refY: "5", markerUnits: "userSpaceOnUse",
    markerWidth: "11", markerHeight: "11", orient: "auto" }, s("path", { d: "M0,0 L10,5 L0,10 z", class: cls }));
  const svg = s("svg", { class: `pg-svg${opts.editable ? " editable" : ""}`, width, height, viewBox: `0 0 ${width} ${height}`,
    role: "group", "aria-label": opts.label || "Lộ trình học" },
    s("defs", {}, tip(`${uid}-a`, "pg-tip"), tip(`${uid}-on`, "pg-tip on")),
    lanes.map((ln) => [
      s("rect", { class: "pg-lane", x: ln.x, y: 6, width: ln.w, height: height - 10, rx: 12 }),
      s("text", { class: "pg-lane-t", x: ln.x + LANE_PAD, y: 27 },
        `${LEVEL_LABELS[ln.level]} (${ln.cols.reduce((n, c) => n + c.length, 0)})`),
    ]));

  const edgeEls = edges.map((l) => {
    const d = edgePath(pos.get(l.from_id), pos.get(l.to_id));
    const line = s("path", { class: "pg-edge flow", d, "marker-end": `url(#${uid}-a)`, "data-from": l.from_id, "data-to": l.to_id });
    const hit = s("path", { class: "pg-hit", d },
      s("title", {}, `${titleOf.get(l.from_id)} → ${titleOf.get(l.to_id)}${l.note ? `\n${l.note}` : ""}`
        + (opts.editable ? "\n(bấm để xoá mũi tên)" : "")));
    if (opts.editable) hit.addEventListener("click", () => opts.onEdge?.(l));
    svg.append(hit, line);
    return { l, line };
  });

  const nodeEls = new Map();
  for (const b of books) {
    const p = pos.get(b.id);
    const g = s("g", { class: `pg-node${opts.selected === b.id ? " sel" : ""}` },
      s("foreignObject", { x: p.x, y: p.y, width: W, height: H }, card(b, opts.onNode, opts.lit)));
    nodeEls.set(b.id, g);
    svg.append(g);
  }

  // hover / focus: light up the whole chain through a book
  const up = new Map(books.map((b) => [b.id, []])), down = new Map(books.map((b) => [b.id, []]));
  for (const e of edges) { up.get(e.to_id).push(e.from_id); down.get(e.from_id).push(e.to_id); }
  const reach = (start, adj) => {
    const seen = new Set(), todo = [...adj.get(start)];
    while (todo.length) { const n = todo.pop(); if (!seen.has(n)) { seen.add(n); todo.push(...adj.get(n)); } }
    return seen;
  };
  const light = (id) => {
    if (id == null) {
      svg.classList.remove("hovering");
      nodeEls.forEach((g) => g.classList.remove("on"));
      edgeEls.forEach(({ line }) => { line.classList.remove("on"); line.setAttribute("marker-end", `url(#${uid}-a)`); });
      return;
    }
    const before = reach(id, up), after = reach(id, down);
    svg.classList.add("hovering");
    nodeEls.forEach((g, n) => g.classList.toggle("on", n === id || before.has(n) || after.has(n)));
    edgeEls.forEach(({ l, line }) => {
      const on = (before.has(l.from_id) && (l.to_id === id || before.has(l.to_id)))
        || ((l.from_id === id || after.has(l.from_id)) && after.has(l.to_id));
      line.classList.toggle("on", on);
      line.setAttribute("marker-end", `url(#${uid}-${on ? "on" : "a"})`);
    });
  };
  nodeEls.forEach((g, id) => {
    g.addEventListener("pointerenter", () => light(id));
    g.addEventListener("pointerleave", () => light(null));
    g.addEventListener("focusin", () => light(id));
    g.addEventListener("focusout", () => light(null));
  });

  return h("div", { class: "pg-scroll" }, svg);
}
