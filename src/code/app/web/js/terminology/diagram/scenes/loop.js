// "loop" (as the harness-engineering mock-up): the model in the middle, the harness as a ring of stations around it
// (build context → call the model → read the tool call → check permission → run the tool …). A step lights the
// stations it names, the arrows between visited stations draw themselves, and a run log fills line by line. Pure part
// tested.
import { mix } from "../draw.js";
import { drawPath, el, lines, motion, shownAt, text, wrap } from "./svg.js";

export const W = 720;

export const loopIds = (d) => [...d.stations.map((s) => s.id), ...(d.log || []).map((l) => l.id), "center", "done"];

/** Station places on the ring (first at the top, clockwise) and the arc between each station and the next. */
export function loopLayout(d) {
  const C = [200, 200], R = 132, n = d.stations.length, pw = 116;          // the ring stays left of the log (x ≥ 398)
  const ang = d.stations.map((_, i) => -90 + (360 / n) * i), off = (a) => (Math.abs(Math.sin(a * Math.PI / 180)) > 0.9 ? 25 : 15);
  const pt = (a) => [C[0] + R * Math.cos(a * Math.PI / 180), C[1] + R * Math.sin(a * Math.PI / 180)];
  const stations = d.stations.map((s, i) => { const [x, y] = pt(ang[i]); return { ...s, x, y }; });
  const arcs = ang.map((a, i) => {
    const b = i === n - 1 ? ang[0] + 360 : ang[i + 1], [x1, y1] = pt(a + off(a)), [x2, y2] = pt(b - off(b));
    return `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${R} ${R} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`;
  });
  const log = (d.log || []).map((l) => ({ ...l, ls: wrap(l.text, 44).slice(0, 2) }));
  let y = 50;
  log.forEach((l) => { l.y = y; l.h = 14 + l.ls.length * 17; y += l.h + 8; });
  return { W, H: Math.max(C[1] + R + 52, y + 8), C, R, pw, stations, arcs, log };
}

/** What step k shows: lit stations (named now), visited ones, the arcs drawn, log lines, the loop closed or not. */
export function loopState(d, k) {
  const { vis, now, focus } = shownAt(d, k, loopIds(d)), ids = d.stations.map((s) => s.id);
  const seen = ids.map((id) => vis.has(id));
  const arcs = ids.map((_, i) => (i === ids.length - 1 ? vis.has("done") : seen[i] && seen[i + 1]));
  return { vis, now, focus, seen, arcs, done: vis.has("done") };
}

/** The SVG of a loop diagram and set(k, t), as predictScene. */
export function loopScene(d, pal, extraH = 0) {
  const L = loopLayout(d), H = L.H + extraH, { C, R, pw } = L, hot = pal.focus, model = pal.tones[1], brand = pal.tones[0];
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "dg-svg", role: "img" });
  el("rect", { x: 0, y: 0, width: W, height: H, fill: pal.bg }, svg);
  const defs = el("defs", {}, svg), mk = el("marker", { id: "dg-loop-ah", viewBox: "0 0 10 10", refX: 8, refY: 5, markerWidth: 5, markerHeight: 5, orient: "auto-start-reverse" }, defs);
  el("path", { d: "M0 0 L10 5 L0 10 z", fill: hot }, mk);
  text(svg, 16, H - extraH - 10, d.ring || "Harness", { "font-size": 13, "font-weight": 700, fill: brand });
  text(svg, 16 + (d.ring || "Harness").length * 8.4 + 8, H - extraH - 10, d.ring_note || "= vòng code bao quanh model", { "font-size": 12.5, fill: pal.muted });
  el("circle", { cx: C[0], cy: C[1], r: R, fill: "none", stroke: pal.axis, "stroke-width": 2, "stroke-dasharray": "3 6" }, svg);
  const arcs = L.arcs.map((p) => drawPath(svg, p, hot, 3.4, { "marker-end": "url(#dg-loop-ah)" }));
  const center = el("circle", { cx: C[0], cy: C[1], r: 56, fill: mix(model, pal.bg, 0.86), stroke: model, "stroke-width": 2 }, svg);
  text(svg, C[0], C[1] - 1, d.center || "Model", { "text-anchor": "middle", "font-size": 18, "font-weight": 700, fill: model });
  text(svg, C[0], C[1] + 18, d.center_note || "văn bản → văn bản", { "text-anchor": "middle", "font-size": 11, fill: pal.muted });
  const doneT = text(svg, C[0], C[1] + 82, d.done || "", { "text-anchor": "middle", "font-size": 12.5, "font-weight": 700, fill: hot });
  const st = L.stations.map((s) => {
    const r = el("rect", { x: (s.x - pw / 2).toFixed(1), y: (s.y - 16).toFixed(1), width: pw, height: 32, rx: 16, "stroke-width": 1.4 }, svg);
    text(svg, s.x.toFixed(1), (s.y + 5).toFixed(1), s.label, { "text-anchor": "middle", "font-size": 13, "font-weight": 600, fill: pal.ink });
    return r;
  });
  if (L.log.length) text(svg, 398, 36, d.log_title || "Nhật ký một lần chạy", { "font-size": 13, fill: pal.muted });
  const logs = L.log.map((l) => {
    const g = el("g", {}, svg), bg = el("rect", { x: 398, y: l.y, width: W - 16 - 398, height: l.h, rx: 8 }, g);
    const tx = text(g, 410, l.y + 18, "", { "font-size": 12, "font-family": "Consolas, monospace", fill: pal.ink });
    lines(tx, l.ls, 410, 17);
    return { g, bg, id: l.id };
  });

  function set(k, t = null) {
    const S = loopState(d, k), P = loopState(d, k - 1), m = motion(t != null);
    const at = (a, b) => (t == null ? b : a + (b - a) * t);
    arcs.forEach((p, i) => m.draw(p, at(P.arcs[i] ? 0 : 100, S.arcs[i] ? 0 : 100)));
    L.stations.forEach((s, i) => {
      const now = S.now.has(s.id), seen = S.seen[i];
      st[i].setAttribute("fill", now ? mix(hot, pal.bg, 0.86) : seen ? mix(brand, pal.bg, 0.86) : mix(pal.muted, pal.bg, 0.92));
      st[i].setAttribute("stroke", now ? hot : seen ? brand : pal.axis);
      st[i].setAttribute("stroke-width", now ? 2.4 : 1.4);
    });
    center.setAttribute("stroke", S.focus === "center" || S.now.has("center") ? hot : model);
    center.setAttribute("stroke-width", S.focus === "center" || S.now.has("center") ? 3.5 : 2);
    m.fade(doneT, at(P.done ? 1 : 0, S.done ? 1 : 0));
    logs.forEach((l) => {
      m.fade(l.g, at(P.vis.has(l.id) ? 1 : 0, S.vis.has(l.id) ? 1 : 0));
      l.bg.setAttribute("fill", S.now.has(l.id) ? mix(hot, pal.bg, 0.88) : mix(pal.muted, pal.bg, 0.92));
    });
  }
  return { svg, w: W, h: L.H, set };
}
