// "budget" (as the context-engineering mock-up): a context window as a fixed budget. The parts that want in are
// listed with their size; `fill` pours them all into the window (what does not fit is cut, maybe the question), each
// stage then shrinks some parts (select, compress, trim) until it fits with room left. Pure part tested, as predict.js.
import { mix } from "../draw.js";
import { el, text, tween } from "./svg.js";

export const W = 720;

/** Sizes of the parts after the first n stages. */
function sizesAfter(d, n) {
  const z = d.parts.map((p) => p.size);
  (d.stages || []).slice(0, n).forEach((s) => d.parts.forEach((p, i) => { if (s.sizes?.[p.id] != null) z[i] = s.sizes[p.id]; }));
  return z;
}

/** The scale (the fullest state fills the width), where the limit, the bar, the list of parts go. */
export function budgetLayout(d) {
  const X0 = 24, n = (d.stages || []).length, sum = (z) => z.reduce((a, b) => a + b, 0);
  const most = Math.max(d.capacity, ...Array.from({ length: n + 1 }, (_, i) => sum(sizesAfter(d, i))));
  const px = (W - 2 * X0) / most, RY = 176, rowH = 26;
  return { W, X0, px, limit: X0 + d.capacity * px, BY: 58, BH: 44, RY, rowH, H: Math.max(RY + d.parts.length * rowH, RY + 130) + 8 };
}

/** What step k shows (k = -1: before the first step): poured in yet, after which stage, sizes, total, overflow. */
export function budgetState(d, k) {
  const named = (s) => [...(s.show || []), ...(s.focus ? [s.focus] : [])];
  const ever = new Set((d.steps || []).flatMap(named));
  const vis = new Set(["fill", ...(d.stages || []).map((s) => s.id)].filter((x) => !ever.has(x)));
  (d.steps || []).slice(0, Math.max(0, k + 1)).forEach((s) => named(s).forEach((x) => vis.add(x)));
  let stage = 0;
  (d.stages || []).forEach((s, i) => { if (vis.has(s.id)) stage = i + 1; });
  const filled = vis.has("fill") || stage > 0, sizes = sizesAfter(d, stage), total = sizes.reduce((a, b) => a + b, 0);
  const ki = d.parts.findIndex((p) => p.id === d.key), keyEnd = sizes.slice(0, ki + 1).reduce((a, b) => a + b, 0);
  return { filled, stage, sizes, total, over: filled ? Math.max(0, total - d.capacity) : 0,
    keyCut: filled && ki >= 0 && keyEnd > d.capacity, focus: (k >= 0 && d.steps?.[k]?.focus) || null };
}

/** The SVG of a budget diagram and set(k, t), as predictScene. */
export function budgetScene(d, pal, extraH = 0) {
  const L = budgetLayout(d), H = L.H + extraH, cap = d.capacity, unit = d.unit ?? "K", good = pal.tones[2], focus = pal.focus;
  const fmt = (v) => `${Math.round(v * 10) / 10}${unit}`;
  const ki = d.parts.findIndex((p) => p.id === d.key), keyName = ki >= 0 ? d.parts[ki].label : "";
  const tone = (i) => (i === ki ? focus : pal.tones[i % pal.tones.length]);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "dg-svg", role: "img" });
  el("rect", { x: 0, y: 0, width: W, height: H, fill: pal.bg }, svg);
  text(svg, L.X0, L.BY - 32, d.window || "Context window của một lần gọi model", { "font-size": 13, fill: pal.muted });
  el("rect", { x: L.X0, y: L.BY, width: cap * L.px, height: L.BH, rx: 6, fill: mix(pal.muted, pal.bg, 0.92), stroke: pal.axis }, svg);
  [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
    const x = L.X0 + cap * f * L.px;
    el("line", { x1: x, x2: x, y1: L.BY + L.BH, y2: L.BY + L.BH + 6, stroke: pal.axis }, svg);
    text(svg, x, L.BY + L.BH + 20, f ? fmt(cap * f) : "0", { "text-anchor": "middle", "font-size": 12, fill: pal.muted });
  });
  const bar = (attrs) => el("rect", { x: 0, y: L.BY, width: 1, height: L.BH, ...attrs }, svg);
  const segs = d.parts.map((p, i) => ({
    rect: bar({ fill: tone(i) }),
    label: text(svg, 0, L.BY + L.BH / 2 + 5, p.short || p.label, { "text-anchor": "middle", "font-size": 12.5, "font-weight": 600, fill: "#fff" }),
  }));
  const room = bar({ y: L.BY + 7, height: L.BH - 14, fill: good, "fill-opacity": 0.14, stroke: good, "stroke-dasharray": "4 3", "vector-effect": "non-scaling-stroke" });
  const roomT = text(svg, 0, L.BY + L.BH / 2 + 5, "", { "text-anchor": "middle", "font-size": 12.5, "font-weight": 600, fill: good });
  const over = bar({ fill: focus, "fill-opacity": 0.3, stroke: focus, "stroke-width": 1.6, "stroke-dasharray": "5 3", "vector-effect": "non-scaling-stroke" });
  const overT = text(svg, L.limit + 8, L.BY - 8, "", { "font-size": 13, "font-weight": 700, fill: focus });       // right of the limit
  el("line", { x1: L.limit, x2: L.limit, y1: L.BY - 22, y2: L.BY + L.BH + 8, stroke: focus, "stroke-width": 2, "stroke-dasharray": "5 4" }, svg);
  text(svg, L.limit - 6, L.BY - 12, `giới hạn ${fmt(cap)}`, { "text-anchor": "end", "font-size": 12.5, "font-weight": 600, fill: focus });  // left of it
  const call = el("g", {}, svg);
  el("line", { x1: 0, x2: 0, y1: L.BY + L.BH + 2, y2: L.BY + L.BH + 28, stroke: focus, "stroke-width": 1.5 }, call);
  const callT = text(call, 0, L.BY + L.BH + 42, "", { "text-anchor": "middle", "font-size": 12.5, "font-weight": 700 });
  const rows = d.parts.map((p, i) => {
    const y = L.RY + i * L.rowH;
    el("rect", { x: L.X0, y: y - 11, width: 12, height: 12, rx: 3, fill: tone(i) }, svg);
    return {
      name: text(svg, L.X0 + 20, y, p.label, { "font-size": 14, fill: pal.ink }),
      value: text(svg, L.X0 + 300, y, "", { "text-anchor": "end", "font-size": 14, "font-weight": 600, fill: pal.ink }),
      note: text(svg, L.X0 + 312, y, "", { "font-size": 12.5, fill: good }),
    };
  });
  const PX = 470, PY = L.RY - 22;
  el("rect", { x: PX, y: PY, width: W - 24 - PX, height: 128, rx: 12, fill: mix(pal.muted, pal.bg, 0.92), stroke: pal.axis }, svg);
  text(svg, PX + 16, PY + 24, "Tổng đưa vào model", { "font-size": 13, fill: pal.muted });
  const big = text(svg, PX + 16, PY + 72, "", { "font-size": 38, "font-weight": 700 });
  text(svg, PX + 136, PY + 72, `/ ${fmt(cap)}`, { "font-size": 16, fill: pal.muted });
  const stat = text(svg, PX + 16, PY + 104, "", { "font-size": 14, "font-weight": 600 });

  function set(k, t = null) {
    const S = budgetState(d, k), P = budgetState(d, k - 1), still = t != null, at = tween(t);
    const anim = (e, x, sx, op) => {
      e.style.transition = still ? "none" : "transform .8s cubic-bezier(.2,.7,.2,1), opacity .4s";
      e.style.transformOrigin = "0px 0px";
      e.style.transform = sx == null ? `translate(${x}px, 0px)` : `translate(${x}px, 0px) scale(${Math.max(sx, 0.001)}, 1)`;
      e.style.opacity = op;
    };
    let x = L.X0, keyX = L.X0;
    segs.forEach((g, i) => {
      const w = at(P.filled ? P.sizes[i] : 0, S.filled ? S.sizes[i] : 0) * L.px, shown = Math.max(w, S.filled && S.sizes[i] > 0 ? 3 : 0);
      anim(g.rect, x, shown, 1);
      anim(g.label, x + shown / 2, null, shown > 56 ? 1 : 0);
      if (i === ki) keyX = x + shown / 2;
      x += shown;
    });
    const ow = Math.max(0, x - L.limit);
    anim(over, L.limit, ow, ow > 0 ? 1 : 0);
    anim(overT, 0, null, S.over ? 1 : 0);
    overT.textContent = S.over ? `tràn ${fmt(S.over)}, phần này bị cắt` : "";
    const fits = S.filled && S.total <= cap, rw = Math.max(0, L.limit - x - 8);
    anim(room, x + 4, fits ? rw : 0, fits ? 1 : 0);
    anim(roomT, x + 4 + rw / 2, null, fits && rw > 110 ? 1 : 0);
    roomT.textContent = `còn ${fmt(cap - S.total)}`;
    anim(call, keyX, null, S.filled && ki >= 0 ? 1 : 0);
    callT.setAttribute("text-anchor", keyX > W - 100 ? "end" : keyX < 100 ? "start" : "middle");   // keep it inside the edges
    callT.textContent = S.keyCut ? `${keyName} ✕ bị cắt` : `${keyName} ✓`;
    callT.setAttribute("fill", S.keyCut ? focus : good);
    rows.forEach((r, i) => {
      const v = S.sizes[i], v0 = d.parts[i].size;
      r.value.textContent = fmt(v);
      r.note.textContent = v < v0 ? `↓ từ ${fmt(v0)}` : v > v0 ? `↑ từ ${fmt(v0)}` : "";
      r.name.setAttribute("font-weight", S.focus === d.parts[i].id ? 700 : 400);
      r.name.setAttribute("fill", S.focus === d.parts[i].id ? focus : pal.ink);
    });
    big.textContent = S.filled ? fmt(S.total) : fmt(cap);
    big.setAttribute("fill", !S.filled ? pal.ink : S.over ? focus : good);
    stat.textContent = !S.filled ? "chỗ cho mỗi lần gọi" : S.over ? `tràn ${fmt(S.over)}${S.keyCut ? `, ${keyName.toLowerCase()} bị cắt` : ""}` : `vừa, còn ${fmt(cap - S.total)} trống`;
    stat.setAttribute("fill", !S.filled ? pal.muted : S.over ? focus : good);
  }
  return { svg, w: W, h: L.H, set };
}
