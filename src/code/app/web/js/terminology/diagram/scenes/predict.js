// "predict" (as the LLM mock-up): an LLM writing token by token. The context tokens flow into the model; each round
// shows the probability of every candidate for the next token as bars, the pick is added to the end of the text, then
// the next round replaces the bars. The pure part (where things go, what a step shows) is tested; the drawing puts
// colours in attributes so the GIF (gif.js) looks like the page.
import { mix } from "../draw.js";
import { el, text, tween } from "./svg.js";

export const W = 720;

/** Parts a step can show: the context, the model, and per round its bars (dist<i>) and its pick (pick<i>). */
export function predictIds(d) {
  return ["context", "model", ...d.rounds.flatMap((_, r) => [`dist${r + 1}`, `pick${r + 1}`])];
}

/** Where the tokens (context, then the picked ones), the model box and the bars go. */
export function predictLayout(d) {
  const gap = 8, words = [...d.context, ...d.rounds.map((r) => r.pick)];
  let ws = words.map((t) => Math.max(46, String(t).length * 8.6 + 26));
  const fit = Math.min(1, (W - 48 - gap * (words.length - 1)) / ws.reduce((a, b) => a + b, 0));
  ws = ws.map((w) => w * fit);
  let x = 24;
  const toks = words.map((t, i) => {
    const o = { t: String(t), x, w: ws[i], cx: x + ws[i] / 2, made: i >= d.context.length ? i - d.context.length : -1 };
    x += ws[i] + gap;
    return o;
  });
  const n = Math.max(...d.rounds.map((r) => r.options.length));
  const M = { x: 24, y: 112, w: 210, h: 66 }, B = { x: 392, w: 220, y: 140, h: 24, s: 32 };
  const maxP = Math.max(...d.rounds.flatMap((r) => r.options.map((o) => o.p))) || 1;
  return { W, H: Math.max(B.y + n * B.s + 6, M.y + M.h + 28), toks, font: fit < 0.85 ? 13 : 15, ty: 20, th: 38, M, B, n, scale: B.w / maxP };
}

/** What step k shows (k = -1: before the first step): visible parts, the round whose bars are up, which picks are made. */
export function predictState(d, k) {
  const named = (s) => [...(s.show || []), ...(s.focus ? [s.focus] : [])];
  const ever = new Set((d.steps || []).flatMap(named));
  const vis = new Set(predictIds(d).filter((x) => !ever.has(x)));
  (d.steps || []).slice(0, Math.max(0, k + 1)).forEach((s) => named(s).forEach((x) => vis.add(x)));
  let round = -1;
  d.rounds.forEach((_, r) => { if (vis.has(`dist${r + 1}`)) round = r; });
  return { vis, round, picked: d.rounds.map((_, r) => vis.has(`pick${r + 1}`)), focus: (k >= 0 && d.steps?.[k]?.focus) || null };
}

/** The SVG of a predict diagram and set(k, t): show step k; t (0..1) draws the way into it for a GIF frame, null
 * lets the page animate it. `extraH` empty px under the drawing (the GIF puts its caption there). */
export function predictScene(d, pal, extraH = 0) {
  const L = predictLayout(d), { toks, ty, th, M, B } = L, H = L.H + extraH, mx = M.x + M.w / 2;
  const brand = pal.tones[0], model = pal.tones[1], focus = pal.focus;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "dg-svg", role: "img" });
  el("rect", { x: 0, y: 0, width: W, height: H, fill: pal.bg }, svg);
  const fades = [], draws = [];
  const group = (on) => { const g = el("g", {}, svg); fades.push([g, on]); return g; };
  const path = (g, dd, stroke, width, on, opacity = 1) => {
    const p = el("path", { d: dd, fill: "none", stroke, "stroke-width": width, "stroke-opacity": opacity, "stroke-linecap": "round", pathLength: 100, "stroke-dasharray": 100 }, g);
    draws.push([p, on]);
    return p;
  };
  const into = (o) => `M ${o.cx} ${ty + th} C ${o.cx} ${ty + th + 34}, ${mx} ${M.y - 38}, ${mx} ${M.y}`;
  const gIn = group((S) => S.vis.has("model"));
  toks.filter((o) => o.made < 0).forEach((o) => path(gIn, into(o), brand, 2, (S) => S.vis.has("model")));
  toks.filter((o) => o.made >= 0 && o.made < d.rounds.length - 1).forEach((o) => {        // a pick fed back for the next round
    const on = (S) => S.round > o.made;
    path(group(on), into(o), focus, 2.6, on);
  });
  for (const o of toks) {
    const made = o.made >= 0, g = group(made ? (S) => S.picked[o.made] : (S) => S.vis.has("context"));
    el("rect", { x: o.x, y: ty, width: o.w, height: th, rx: 8, fill: mix(made ? focus : pal.muted, pal.bg, made ? 0.85 : 0.9), stroke: made ? focus : pal.axis, "stroke-width": made ? 2 : 1.2 }, g);
    text(g, o.cx, ty + 25, o.t, { "text-anchor": "middle", "font-size": L.font, fill: pal.ink });
  }
  const gM = group((S) => S.vis.has("model"));
  const box = el("rect", { x: M.x, y: M.y, width: M.w, height: M.h, rx: 14, fill: mix(model, pal.bg, 0.86), stroke: model, "stroke-width": 2 }, gM);
  [0, 1, 2, 3].forEach((k) => el("rect", { x: M.x + 16, y: M.y + 15 + k * 10, width: 40, height: 5, rx: 2.5, fill: model, opacity: 0.3 + k * 0.17 }, gM));
  text(gM, mx + 20, M.y + 32, d.model || "LLM", { "text-anchor": "middle", "font-size": 19, "font-weight": 700, fill: model });
  text(gM, mx + 20, M.y + 51, d.model_note || "nhiều lớp Transformer", { "text-anchor": "middle", "font-size": 12, fill: pal.muted });
  const lw = Math.min(120, Math.max(...d.rounds.flatMap((r) => r.options.map((o) => String(o.label).length * 8.6))));
  const gD = group((S) => S.round >= 0);
  text(gD, B.x + B.w + 48, B.y - 14, "xác suất của token tiếp theo", { "text-anchor": "end", "font-size": 12.5, fill: pal.muted });
  const rows = Array.from({ length: L.n }, (_, i) => {
    const y = B.y + i * B.s;
    path(gD, `M ${M.x + M.w} ${M.y + M.h / 2} C ${M.x + M.w + 44} ${M.y + M.h / 2}, ${B.x - 70 - lw} ${y + B.h / 2}, ${B.x - 22 - lw} ${y + B.h / 2}`, model, 1.4, (S) => S.round >= 0, 0.45);
    return {
      label: text(gD, B.x - 12, y + 17, "", { "text-anchor": "end", "font-weight": 600, fill: pal.ink }),
      bar: el("rect", { x: B.x, y, width: B.w, height: B.h, rx: 4, fill: pal.tones[i % pal.tones.length] }, gD),
      pct: text(gD, B.x + 8, y + 17, "", { "font-size": 13, "font-weight": 600, fill: pal.ink, stroke: pal.bg, "stroke-width": 4, "paint-order": "stroke", "stroke-linejoin": "round" }),
    };
  });
  const ring = el("rect", { x: B.x - lw - 20, y: B.y - 4, width: B.w + lw + 72, height: B.h + 8, rx: 9, fill: "none", stroke: focus, "stroke-width": 2.4, opacity: 0 }, svg);
  d.rounds.forEach((r, ri) => {
    const o = toks.find((t) => t.made === ri), row = Math.max(0, r.options.findIndex((x) => x.label === r.pick)), y0 = B.y + row * B.s - 4;
    const on = (S) => S.round === ri && S.picked[ri];
    path(group(on), `M ${B.x + 26} ${y0} C ${B.x + 26} ${y0 - 46}, ${o.cx} ${ty + th + 40}, ${o.cx} ${ty + th + 2}`, focus, 3, on);
  });

  function set(k, t = null) {
    const S = predictState(d, k), P = predictState(d, k - 1), still = t != null, at = tween(t);
    const put = (e, css, prop, attr, v, unit = "") => { e.style.transition = still ? "none" : css; e.style[prop] = `${v}${unit}`; e.setAttribute(attr, v); };
    for (const [g, on] of fades) put(g, "opacity .5s", "opacity", "opacity", at(on(P) ? 1 : 0, on(S) ? 1 : 0));
    for (const [p, on] of draws) put(p, "stroke-dashoffset .9s ease", "strokeDashoffset", "stroke-dashoffset", at(on(P) ? 0 : 100, on(S) ? 0 : 100));
    const opts = (X) => (X.round >= 0 ? d.rounds[X.round].options : []), cur = opts(S), prev = opts(P);
    rows.forEach((r, i) => {
      const o = cur[i], w = o ? o.p * L.scale : 0, w0 = prev[i] ? prev[i].p * L.scale : 0;
      // the bar grows from its left end: a CSS scale (the page can animate it; the GIF image keeps the style too)
      r.bar.style.transition = still ? "none" : "transform .8s cubic-bezier(.2,.7,.2,1)";
      r.bar.style.transformOrigin = `${B.x}px 0px`;
      r.bar.style.transform = `scaleX(${at(w0, w) / B.w})`;
      r.label.textContent = o ? o.label : "";
      r.pct.textContent = o ? `${Math.round(o.p * 100)}%` : "";
      r.pct.setAttribute("x", B.x + w + 8);
    });
    const R = S.round >= 0 ? d.rounds[S.round] : null, row = R ? Math.max(0, R.options.findIndex((x) => x.label === R.pick)) : 0;
    const was = P.round === S.round && P.round >= 0 && P.picked[P.round];
    ring.setAttribute("y", B.y + row * B.s - 4);
    put(ring, "opacity .4s", "opacity", "opacity", at(was ? 1 : 0, R && S.picked[S.round] ? 1 : 0));
    box.setAttribute("stroke", S.focus === "model" ? focus : model);
  }
  return { svg, w: W, h: L.H, set };
}
