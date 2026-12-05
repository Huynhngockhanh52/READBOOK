// Small helpers shared by the scenes (predict.js, budget.js, …): SVG elements with attributes, text in the diagram
// font, and the in-between value of a step for a GIF frame.
export const NS = "http://www.w3.org/2000/svg", FONT = "Segoe UI, system-ui, sans-serif";

export function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) e.setAttribute(k, v);
  if (parent) parent.append(e);
  return e;
}

export function text(parent, x, y, s, attrs = {}) {
  const t = el("text", { x, y, "font-family": FONT, "font-size": 15, ...attrs }, parent);
  t.textContent = s;
  return t;
}

/** at(a, b): the value going from a (previous step) to b (this step) at t (0..1, a GIF frame); b when t is null. */
export const tween = (t) => (a, b) => (t == null ? b : a + (b - a) * t);

/** Parts shown at step k (k = -1: before the first step): those named by steps 0..k plus those no step names (`vis`),
 * those named by step k itself (`now`), and its focus. */
export function shownAt(d, k, ids) {
  const named = (s) => [...(s.show || []), ...(s.focus ? [s.focus] : [])];
  const ever = new Set((d.steps || []).flatMap(named));
  const vis = new Set(ids.filter((x) => !ever.has(x)));
  (d.steps || []).slice(0, Math.max(0, k + 1)).forEach((s) => named(s).forEach((x) => vis.add(x)));
  const step = k >= 0 ? d.steps?.[k] : null;
  return { vis, now: new Set(step ? named(step) : []), focus: step?.focus || null };
}

/** Lines of at most n characters (words kept whole). */
export function wrap(s, n) {
  const out = [];
  let line = "";
  for (const w of String(s).split(/\s+/)) {
    if (line && (line + " " + w).length > n) { out.push(line); line = w; } else line = line ? `${line} ${w}` : w;
  }
  if (line) out.push(line);
  return out.length ? out : [""];
}

/** Text lines as tspans of a <text> (x, line height dy). */
export function lines(t, ls, x, dy) {
  t.textContent = "";
  ls.forEach((l, i) => { const s = el("tspan", { x, dy: i ? dy : 0 }, t); s.textContent = l; });
}

/** Setters that animate on the page (CSS transitions) and jump in a GIF frame (still = true). */
export function motion(still) {
  const tr = (e, css) => (e.style.transition = still ? "none" : css);
  return {
    fade(e, v) { tr(e, "opacity .5s"); e.style.opacity = v; e.setAttribute("opacity", v); },
    draw(p, v) { tr(p, "stroke-dashoffset .9s ease"); p.style.strokeDashoffset = v; p.setAttribute("stroke-dashoffset", v); },
    move(e, tf) { tr(e, "transform .9s cubic-bezier(.2,.7,.2,1), fill .6s"); e.style.transform = tf; },
  };
}

/** A path that draws itself in (pathLength 100, dash offset 100 → 0). */
export function drawPath(parent, d, stroke, width, extra = {}) {
  return el("path", { d, fill: "none", stroke, "stroke-width": width, "stroke-linecap": "round", pathLength: 100, "stroke-dasharray": 100, "stroke-dashoffset": 100, ...extra }, parent);
}
