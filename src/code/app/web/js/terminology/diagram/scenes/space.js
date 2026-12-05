// "space" (as the RAG mock-up): chunks as points in an embedding space, one sector per topic; the question lands as ★
// and the k nearest points (by their similarity score) are copied into the prompt, then the answer cites them.
// Points are placed from the scores: the closer the meaning, the closer to ★. Pure part tested.
import { mix } from "../draw.js";
import { drawPath, el, lines, motion, shownAt, text, wrap } from "./svg.js";

export const W = 720;
const IDS = ["points", "query", "nearest", "prompt", "answer"];

/** Every chunk with its place: distance from ★ grows as its score falls, each group in its own sector. */
export function spaceLayout(d) {
  const F = { x: 16, y: 30, w: 404, h: 336 }, S = [F.x + F.w / 2, F.y + F.h / 2], G = d.groups.length;
  const items = [];
  d.groups.forEach((g, gi) => {
    const mid = -150 + gi * (360 / G), span = Math.min((360 / G) * 0.92, 120);      // a wide fan: labels stay apart
    g.items.forEach((it, ii) => {
      const a = (mid + (g.items.length > 1 ? (ii / (g.items.length - 1) - 0.5) * span : 0)) * Math.PI / 180;
      const r = 30 + 130 * Math.pow(1 - Math.max(0, Math.min(1, it.score)), 0.8);
      items.push({ ...it, group: gi, r, x: S[0] + r * Math.cos(a), y: S[1] + r * Math.sin(a) });
    });
  });
  const near = [...items].sort((a, b) => b.score - a.score), k = Math.min(d.top || 2, items.length);
  const radius = k < near.length ? (near[k - 1].r + near[k].r) / 2 : near[k - 1].r + 14;
  const groupAt = d.groups.map((_, gi) => { const a = (-150 + gi * (360 / G)) * Math.PI / 180; return [S[0] + 158 * Math.cos(a), S[1] + 158 * Math.sin(a)]; });
  return { W, F, S, items, near: near.slice(0, k), next: near[k] || null, radius, groupAt };
}

/** What step k shows (the parts of IDS). */
export const spaceState = (d, k) => shownAt(d, k, IDS);

/** The SVG of a space diagram and set(k, t), as predictScene. */
export function spaceScene(d, pal, extraH = 0) {
  const L = spaceLayout(d), { F, S } = L, ask = pal.focus, good = pal.tones[2], brand = pal.tones[0];
  const tone = (gi) => pal.tones[[0, 2, 3, 1, 4, 6][gi % 6]];
  const askLines = wrap(d.query, 32).slice(0, 2), askH = 18 + askLines.length * 18, promptY = 30 + askH + 12;
  const cards = L.near.map((it, i) => ({ it, ls: wrap(`[${i + 1}] ${it.text || it.label}`, 40).slice(0, 2) }));
  let cy = promptY + 26;
  cards.forEach((c) => { c.y = cy; c.h = 12 + c.ls.length * 18; cy += c.h + 6; });
  const qLines = wrap(`Câu hỏi: ${d.query}`, 42).slice(0, 2), promptEnd = cy + qLines.length * 18 + 10;
  const ansLines = wrap(d.answer || "", 42).slice(0, 5), ansY = promptEnd + 14, ansH = 18 + ansLines.length * 19;
  const H0 = Math.max(F.y + F.h + 8, ansY + ansH + 10), H = H0 + extraH;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "dg-svg", role: "img" });
  el("rect", { x: 0, y: 0, width: W, height: H, fill: pal.bg }, svg);
  el("rect", { x: F.x, y: F.y, width: F.w, height: F.h, rx: 12, fill: mix(pal.muted, pal.bg, 0.93), stroke: pal.axis }, svg);
  for (let x = F.x + 50; x < F.x + F.w; x += 50) el("line", { x1: x, x2: x, y1: F.y, y2: F.y + F.h, stroke: mix(pal.axis, pal.bg, 0.5) }, svg);
  for (let y = F.y + 50; y < F.y + F.h; y += 50) el("line", { x1: F.x, x2: F.x + F.w, y1: y, y2: y, stroke: mix(pal.axis, pal.bg, 0.5) }, svg);
  text(svg, F.x + F.w - 10, F.y + F.h - 10, "không gian embedding (chiếu xuống 2 chiều)", { "text-anchor": "end", "font-size": 11.5, fill: pal.muted });
  const near = el("g", {}, svg);
  el("circle", { cx: S[0], cy: S[1], r: L.radius, fill: brand, "fill-opacity": 0.07, stroke: brand, "stroke-width": 1.8, "stroke-dasharray": "5 4" }, near);
  const score = (it, attrs) => {                                   // the number beside its line, off the line itself
    const dx = it.x - S[0], dy = it.y - S[1], len = Math.hypot(dx, dy) || 1;
    text(near, S[0] + dx * 0.58 - (dy / len) * 10, S[1] + dy * 0.58 + (dx / len) * 10 + 4, String(it.score).replace(".", ","),
      { "text-anchor": "middle", "font-size": 12.5, stroke: pal.bg, "stroke-width": 4, "paint-order": "stroke", fill: brand, ...attrs });
  };
  L.near.forEach((it) => {
    el("line", { x1: S[0], y1: S[1], x2: it.x, y2: it.y, stroke: brand, "stroke-width": 2.4 }, near);
    score(it, { "font-weight": 700 });
  });
  if (L.next) {
    el("line", { x1: S[0], y1: S[1], x2: L.next.x, y2: L.next.y, stroke: brand, "stroke-width": 1.4, "stroke-dasharray": "3 4", "stroke-opacity": 0.6 }, near);
    score(L.next, { "fill-opacity": 0.7 });
  }
  const pointsG = el("g", {}, svg);
  d.groups.forEach((g, gi) => text(pointsG, L.groupAt[gi][0], L.groupAt[gi][1], g.name, { "text-anchor": "middle", "font-size": 12.5, "font-weight": 700, fill: tone(gi), "fill-opacity": 0.85 }));
  const pts = L.items.map((it) => {
    const g = el("g", {}, pointsG), right = it.x < S[0] - 20 || (it.x <= S[0] + 20 && it.x < F.x + F.w - 150);
    el("circle", { cx: it.x, cy: it.y, r: 6.5, fill: tone(it.group), stroke: pal.bg, "stroke-width": 2 }, g);
    text(g, right ? it.x - 10 : it.x + 10, it.y + 4.5, it.label, { "text-anchor": right ? "end" : "start", "font-size": 12.5, fill: pal.ink });
    return { it, g };
  });
  const askG = el("g", {}, svg);
  const askPath = drawPath(askG, `M 440 52 C 380 52, ${S[0] + 60} ${S[1] - 60}, ${S[0] + 8} ${S[1] - 12}`, ask, 1.8);
  text(askG, S[0], S[1] + 9, "★", { "text-anchor": "middle", "font-size": 26, fill: ask });
  el("rect", { x: 440, y: 30, width: 264, height: askH, rx: 12, fill: mix(ask, pal.bg, 0.88), stroke: ask, "stroke-width": 1.6 }, askG);
  const q = text(askG, 456, 52, "", { "font-size": 14, "font-weight": 600, fill: pal.ink });
  lines(q, askLines, 456, 18);
  const promptG = el("g", {}, svg), flows = [];
  el("rect", { x: 440, y: promptY, width: 264, height: promptEnd - promptY, rx: 12, fill: pal.bg, stroke: pal.axis }, promptG);
  text(promptG, 454, promptY + 18, d.prompt_label || "Prompt gửi LLM", { "font-size": 12, fill: pal.muted });
  cards.forEach((c, i) => {
    el("rect", { x: 452, y: c.y, width: 240, height: c.h, rx: 7, fill: tone(c.it.group), "fill-opacity": i ? 0.08 : 0.15, stroke: tone(c.it.group), "stroke-opacity": 0.7 }, promptG);
    const tx = text(promptG, 460, c.y + 17, "", { "font-size": 12.5, fill: pal.ink });
    lines(tx, c.ls, 460, 18);
    flows.push(drawPath(svg, `M ${c.it.x + 7} ${c.it.y} C ${c.it.x + 90} ${c.it.y}, 380 ${c.y + c.h / 2}, 452 ${c.y + c.h / 2}`, tone(c.it.group), i ? 2.6 : 3.6, { "stroke-opacity": 0.75 }));
  });
  const ql = text(promptG, 454, cy + 14, "", { "font-size": 12.5, "font-weight": 700, fill: ask });
  lines(ql, qLines, 454, 18);
  const ansG = el("g", {}, svg);
  el("rect", { x: 440, y: ansY, width: 264, height: ansH, rx: 12, fill: mix(good, pal.bg, 0.86), stroke: good, "stroke-width": 1.6 }, ansG);
  const at = text(ansG, 454, ansY + 22, "", { "font-size": 13.5, fill: pal.ink });
  lines(at, ansLines, 454, 19);

  function set(k, t = null) {
    const S1 = spaceState(d, k), S0 = spaceState(d, k - 1), m = motion(t != null);
    const v = (id) => (t == null ? (S1.vis.has(id) ? 1 : 0) : (S0.vis.has(id) ? 1 : 0) + ((S1.vis.has(id) ? 1 : 0) - (S0.vis.has(id) ? 1 : 0)) * t);
    m.fade(pointsG, v("points")); m.fade(askG, v("query")); m.fade(near, v("nearest")); m.fade(promptG, v("prompt")); m.fade(ansG, v("answer"));
    m.draw(askPath, 100 - 100 * v("query"));
    flows.forEach((f) => m.draw(f, 100 - 100 * v("prompt")));
    const top = new Set(L.near);
    pts.forEach(({ it, g }) => m.fade(g, S1.vis.has("nearest") && !top.has(it) ? 0.3 : 1));
  }
  return { svg, w: W, h: H0, set };
}
