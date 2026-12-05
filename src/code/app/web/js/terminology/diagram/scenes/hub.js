// "hub" (as the MCP mock-up): apps on the left, tools on the right. Without a shared protocol every app needs its own
// integration with every tool (L × R lines); a hub in the middle cuts that to L + R; then one call goes app → hub →
// tool and the result comes back. The counts come from the lists. Pure part tested.
import { mix } from "../draw.js";
import { drawPath, el, lines, motion, shownAt, text, wrap } from "./svg.js";

export const W = 720;
const IDS = ["direct", "hub", "links", "request", "response"];

/** Where the boxes go, the two counts, and the route of the call (two curves and a straight piece through the hub). */
export function hubLayout(d) {
  const bw = 140, bh = 40, L = d.left.length, R = d.right.length, top = 56;
  const span = Math.max(L, R) * 62 + 10, H = top + span + 74;
  const rowY = (n, i) => top + (span - n * 62 + 22) / 2 + i * 62;
  const left = d.left.map((t, i) => ({ t, x: 16, y: rowY(L, i) })), right = d.right.map((t, i) => ({ t, x: W - 16 - bw, y: rowY(R, i) }));
  const hub = { x: W / 2 - 58, y: top + span / 2 - 30, w: 116, h: 60 }, hc = top + span / 2;
  const from = left[Math.max(0, d.left.indexOf(d.call?.from))], to = right[Math.max(0, d.right.indexOf(d.call?.to))];
  const seg = (x1, y1, x2, y2) => [[x1, y1], [x1 + 80, y1], [x2 - 80, y2], [x2, y2]];
  const route = [seg(from.x + bw, from.y + bh / 2, hub.x, hc), [[hub.x, hc], [hub.x, hc], [hub.x + hub.w, hc], [hub.x + hub.w, hc]], seg(hub.x + hub.w, hc, to.x, to.y + bh / 2)];
  return { W, H, bw, bh, left, right, hub, hc, from, to, route, many: L * R, few: L + R };
}

/** The point at f (0..1) along the route (equal share per piece), for the packet in a GIF frame. */
export function along(route, f) {
  const n = route.length, i = Math.min(n - 1, Math.floor(f * n)), u = f * n - i, [p0, p1, p2, p3] = route[i], v = 1 - u;
  return [0, 1].map((c) => v * v * v * p0[c] + 3 * v * v * u * p1[c] + 3 * v * u * u * p2[c] + u * u * u * p3[c]);
}

const pathOf = (route) => route.map(([a, b, c, e], i) => `${i ? "" : `M ${a[0]} ${a[1]} `}C ${b[0]} ${b[1]}, ${c[0]} ${c[1]}, ${e[0]} ${e[1]}`).join(" ");

export const hubState = (d, k) => shownAt(d, k, IDS);

/** The SVG of a hub diagram and set(k, t), as predictScene. */
export function hubScene(d, pal, extraH = 0) {
  const L = hubLayout(d), H = L.H + extraH, { bw, bh, hub, hc } = L, appC = pal.tones[1], toolC = pal.tones[2], go = pal.focus, back = pal.tones[2];
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "dg-svg", role: "img" });
  el("rect", { x: 0, y: 0, width: W, height: H, fill: pal.bg }, svg);
  text(svg, 16, 22, d.left_title || "Ứng dụng AI", { "font-size": 13, fill: pal.muted });
  text(svg, W - 16, 22, d.right_title || "Công cụ, dữ liệu", { "text-anchor": "end", "font-size": 13, fill: pal.muted });
  const direct = el("g", {}, svg), directPaths = [];
  L.left.forEach((a) => L.right.forEach((b) => directPaths.push(drawPath(direct, `M ${a.x + bw} ${a.y + bh / 2} L ${b.x} ${b.y + bh / 2}`, pal.muted, 1.4))));
  const links = el("g", {}, svg), linkPaths = [];
  L.left.forEach((a) => {
    linkPaths.push(drawPath(links, `M ${a.x + bw} ${a.y + bh / 2} C ${a.x + bw + 80} ${a.y + bh / 2}, ${hub.x - 80} ${hc}, ${hub.x} ${hc}`, appC, 2.6));
    text(links, a.x + bw + 6, a.y + bh / 2 - 7, d.left_tag || "MCP client", { "font-size": 11, "font-weight": 600, fill: appC });
  });
  L.right.forEach((b) => {
    linkPaths.push(drawPath(links, `M ${hub.x + hub.w} ${hc} C ${hub.x + hub.w + 80} ${hc}, ${b.x - 80} ${b.y + bh / 2}, ${b.x} ${b.y + bh / 2}`, toolC, 2.6));
    text(links, b.x - 6, b.y + bh / 2 - 7, d.right_tag || "MCP server", { "text-anchor": "end", "font-size": 11, "font-weight": 600, fill: toolC });
  });
  const reqG = el("g", {}, svg), resG = el("g", {}, svg);
  const back3 = [...L.route].reverse().map(([a, b, c, e]) => [e, c, b, a]);
  const reqPath = drawPath(reqG, pathOf(L.route), go, 4), resPath = drawPath(resG, pathOf(back3), back, 4);
  const reqDot = el("circle", { r: 7, fill: go }, reqG), resDot = el("circle", { r: 7, fill: back }, resG);
  if (d.call?.result) text(resG, L.to.x + bw / 2, L.to.y + bh + 16, d.call.result, { "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: back });
  L.left.forEach((a) => {
    el("rect", { x: a.x, y: a.y, width: bw, height: bh, rx: 10, fill: mix(appC, pal.bg, 0.88), stroke: appC, "stroke-width": 1.6 }, svg);
    text(svg, a.x + bw / 2, a.y + 26, a.t, { "text-anchor": "middle", "font-size": 14, "font-weight": 600, fill: pal.ink });
  });
  L.right.forEach((b) => {
    el("rect", { x: b.x, y: b.y, width: bw, height: bh, rx: 10, fill: mix(toolC, pal.bg, 0.88), stroke: toolC, "stroke-width": 1.6 }, svg);
    text(svg, b.x + bw / 2, b.y + 26, b.t, { "text-anchor": "middle", "font-size": 14, "font-weight": 600, fill: pal.ink });
  });
  const hubG = el("g", {}, svg);
  el("rect", { x: hub.x, y: hub.y, width: hub.w, height: hub.h, rx: 14, fill: pal.tones[0] }, hubG);
  text(hubG, W / 2, hc + 1, d.hub || "MCP", { "text-anchor": "middle", "font-size": 20, "font-weight": 700, fill: "#fff" });
  text(hubG, W / 2, hc + 19, d.hub_note || "JSON-RPC", { "text-anchor": "middle", "font-size": 11.5, fill: "#fff", "fill-opacity": 0.85 });
  const badge = (msg, c) => {
    const g = el("g", {}, svg);
    el("rect", { x: W / 2 - 120, y: 8, width: 240, height: 28, rx: 14, fill: mix(c, pal.bg, 0.86), stroke: c }, g);
    text(g, W / 2, 27, msg, { "text-anchor": "middle", "font-size": 13.5, "font-weight": 700, fill: c });
    return g;
  };
  const b1 = badge(`${d.left.length} × ${d.right.length} = ${L.many} tích hợp riêng`, go), b2 = badge(`${d.left.length} + ${d.right.length} = ${L.few} kết nối`, back);
  const bubble = (head, body, c) => {
    const g = el("g", {}, svg), y = L.H - 56;
    el("rect", { x: W / 2 - 230, y, width: 460, height: 48, rx: 10, fill: pal.bg, stroke: c, "stroke-width": 1.6 }, g);
    text(g, W / 2 - 216, y + 19, head, { "font-size": 12.5, "font-weight": 700, fill: c, "font-family": "Consolas, monospace" });
    const tb = text(g, W / 2 - 216, y + 38, "", { "font-size": 12, fill: pal.ink, "font-family": "Consolas, monospace" });
    lines(tb, [wrap(body, 62)[0]], W / 2 - 216, 16);
    return g;
  };
  const reqB = bubble(`→ ${d.call?.method || "tools/call"}`, d.call?.request || "", go), resB = bubble("← result", d.call?.response || "", back);
  let started = { req: false, res: false };

  function set(k, t = null) {
    const S = hubState(d, k), P = hubState(d, k - 1), still = t != null, m = motion(still);
    const v = (id) => (t == null ? (S.vis.has(id) ? 1 : 0) : (P.vis.has(id) ? 1 : 0) + ((S.vis.has(id) ? 1 : 0) - (P.vis.has(id) ? 1 : 0)) * t);
    const only = (id, nextId) => v(id) * (1 - v(nextId));                  // the request is gone once the answer comes
    directPaths.forEach((p) => m.draw(p, 100 - 100 * v("direct")));
    m.fade(direct, S.vis.has("hub") ? 0.13 : 1);
    m.fade(hubG, v("hub")); m.fade(b1, v("direct") * (1 - v("links"))); m.fade(b2, v("links"));
    linkPaths.forEach((p) => m.draw(p, 100 - 100 * v("links"))); m.fade(links, v("links"));
    m.fade(reqG, only("request", "response")); m.draw(reqPath, 100 - 100 * v("request")); m.fade(reqB, only("request", "response"));
    m.fade(resG, v("response")); m.draw(resPath, 100 - 100 * v("response")); m.fade(resB, v("response"));
    const place = (dot, route, f) => { const [x, y] = along(route, f); dot.setAttribute("cx", x); dot.setAttribute("cy", y); };
    if (still) { place(reqDot, L.route, v("request")); place(resDot, back3, v("response")); return; }
    for (const [key, dot, route, on] of [["req", reqDot, L.route, S.now.has("request")], ["res", resDot, back3, S.now.has("response")]]) {
      if (on && !started[key]) {                                           // the packet runs along its route once
        const t0 = performance.now();
        const run = (now) => { const f = Math.min(1, (now - t0) / 1600); place(dot, route, f); if (f < 1) requestAnimationFrame(run); };
        requestAnimationFrame(run);
      } else if (!on) place(dot, route, 1);
      started[key] = on;
    }
  }
  return { svg, w: W, h: L.H, set };
}
