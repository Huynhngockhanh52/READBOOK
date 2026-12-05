// "narrow" (as the prompt-engineering mock-up): a prompt built part by part (role, context, example, format…). A
// cloud of dots, each an answer the model could write, closes in on the target as parts are added; a sample answer
// beside it changes with each part. Pure part tested; colours in attributes so the GIF looks like the page.
import { mix } from "../draw.js";
import { el, lines, motion, shownAt, text, wrap } from "./svg.js";

export const W = 720;
const DOTS = 56, LAST = 0.14;                         // the cloud ends at 14 % of its first spread

/** Where the prompt blocks, the cloud and the answer card go; the dots' first places (seeded, the same each time). */
export function narrowLayout(d) {
  const blocks = [{ id: "task", label: d.task_label || "Nhiệm vụ", text: d.task }, ...d.parts.map((p) => ({ id: p.id, label: p.label, text: p.text }))];
  let y = 40;
  const at = blocks.map((b) => { const ls = wrap(b.text, 30).slice(0, 3), h = 24 + ls.length * 17; const o = { ...b, ls, y, h }; y += h + 8; return o; });
  const P = { x: 292, y: 40, w: 186, h: Math.max(230, y - 48) }, A = { x: 500, y: 40, w: 204, h: P.h };
  let seed = 7;
  const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  const dots = Array.from({ length: DOTS }, () => [P.x + 10 + rnd() * (P.w - 20), P.y + 10 + rnd() * (P.h - 20)]);
  return { W, H: P.y + P.h + 30, blocks: at, P, A, T: [P.x + P.w - 34, P.y + 42], dots };
}

/** What step k shows: how many parts are in the prompt, how far the cloud has closed in, the sample answer. */
export function narrowState(d, k) {
  const { vis, focus } = shownAt(d, k, d.parts.map((p) => p.id));
  let n = 0;
  d.parts.forEach((p, i) => { if (vis.has(p.id)) n = i + 1; });
  return { n, spread: 1 - (1 - LAST) * (n / d.parts.length), answer: n ? d.parts[n - 1].answer || d.answer : d.answer, focus };
}

/** The SVG of a narrow diagram and set(k, t), as predictScene. */
export function narrowScene(d, pal, extraH = 0) {
  const L = narrowLayout(d), H = L.H + extraH, { P, A, T } = L, target = pal.focus;
  const colour = (i) => (i ? pal.tones[[1, 2, 3, 6, 4][(i - 1) % 5]] : pal.tones[0]);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "dg-svg", role: "img" });
  el("rect", { x: 0, y: 0, width: W, height: H, fill: pal.bg }, svg);
  text(svg, 20, 26, "Prompt", { "font-size": 13, fill: pal.muted });
  text(svg, P.x, 26, "Không gian câu trả lời có thể", { "font-size": 13, fill: pal.muted });
  text(svg, A.x, 26, "Một câu trả lời mẫu", { "font-size": 13, fill: pal.muted });
  const blocks = L.blocks.map((b, i) => {
    const g = el("g", {}, svg), c = colour(i);
    el("rect", { x: 20, y: b.y, width: 252, height: b.h, rx: 9, fill: mix(c, pal.bg, 0.9), stroke: c, "stroke-width": 1.6 }, g);
    text(g, 32, b.y + 17, `${i ? "+ " : ""}${b.label}`, { "font-size": 12.5, "font-weight": 700, fill: c });
    b.ls.forEach((l, j) => text(g, 32, b.y + 35 + j * 17, l, { "font-size": 13.5, fill: pal.ink }));
    return g;
  });
  el("rect", { x: P.x, y: P.y, width: P.w, height: P.h, rx: 10, fill: mix(pal.muted, pal.bg, 0.93), stroke: pal.axis }, svg);
  const dots = L.dots.map(([x, y]) => el("circle", { cx: x.toFixed(1), cy: y.toFixed(1), r: 4, fill: colour(0), "fill-opacity": 0.8 }, svg));
  text(svg, T[0], T[1] + 9, "★", { "text-anchor": "middle", "font-size": 26, fill: target });
  text(svg, P.x + P.w - 8, T[1] - 16, wrap(d.target || "đúng ý", 24)[0], { "text-anchor": "end", "font-size": 12, "font-weight": 600, fill: target });
  text(svg, P.x + P.w / 2, P.y + P.h + 18, "mỗi chấm: một câu model có thể viết", { "text-anchor": "middle", "font-size": 11.5, fill: pal.muted });
  [[275, P.x - 4], [P.x + P.w + 3, A.x - 4]].forEach(([x1, x2]) => {
    el("path", { d: `M ${x1} ${P.y + P.h / 2} L ${x2 - 6} ${P.y + P.h / 2}`, stroke: pal.axis, "stroke-width": 2 }, svg);
    el("path", { d: `M ${x2 - 7} ${P.y + P.h / 2 - 5} L ${x2} ${P.y + P.h / 2} L ${x2 - 7} ${P.y + P.h / 2 + 5} z`, fill: pal.axis }, svg);
  });
  el("rect", { x: A.x, y: A.y, width: A.w, height: A.h, rx: 10, fill: pal.bg, stroke: pal.axis }, svg);
  const answer = text(svg, A.x + 14, A.y + 26, "", { "font-size": 13.5, fill: pal.ink });

  function set(k, t = null) {
    const S = narrowState(d, k), P0 = narrowState(d, k - 1), m = motion(t != null), at = (a, b) => (t == null ? b : a + (b - a) * t);
    blocks.forEach((g, i) => m.fade(g, at(i <= P0.n ? 1 : 0, i <= S.n ? 1 : 0)));
    const sp = at(P0.spread, S.spread), c = colour(S.n);
    dots.forEach((dot, i) => {
      const [ox, oy] = L.dots[i];
      m.move(dot, `translate(${((T[0] - ox) * (1 - sp)).toFixed(1)}px, ${((T[1] - oy) * (1 - sp)).toFixed(1)}px)`);
      dot.setAttribute("fill", c);
    });
    lines(answer, wrap(S.answer, 26).slice(0, 12), A.x + 14, 20);
    m.fade(answer, t == null ? 1 : Math.max(0.15, t));
  }
  return { svg, w: W, h: L.H, set };
}
