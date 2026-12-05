// Drawing a diagram layout as SVG, and painting one step on it (what is shown, what is in focus, what just came in).
// Look of the mock-up: one colour per part (tone), tinted boxes with a coloured border, coloured curved arrows that
// draw themselves in, labels with a halo, the part in focus ringed and glowing. Colours are attributes, not CSS, so
// the GIF (gif.js) looks the same as the page.
const NS = "http://www.w3.org/2000/svg";
const TONES = ["#2f7fa3", "#8e6bbf", "#3f9a73", "#c0832e", "#5b72c4", "#c05621", "#b0577a"];
const TONES_DARK = ["#6cbad6", "#b79af0", "#6fd0a0", "#f0b45a", "#93a6ee", "#f08a5d", "#e48ab0"];
const LIGHT = { bg: "#ffffff", ink: "#1b2430", muted: "#5b6878", axis: "#c2ccd8", focus: "#e0592a", tones: TONES };
const DARK = { bg: "#161b22", ink: "#e6edf5", muted: "#9aa8ba", axis: "#3a4758", focus: "#ff8a5c", tones: TONES_DARK };

export const paletteFor = (dark) => (dark ? DARK : LIGHT);

export function mix(hex, bg, k) {                            // hex blended k toward bg (0 = hex, 1 = bg)
  const p = (h, i) => parseInt(h.slice(1 + 2 * i, 3 + 2 * i), 16);
  return `rgb(${[0, 1, 2].map((i) => Math.round(p(hex, i) * (1 - k) + p(bg, i) * k)).join(",")})`;
}

function el(tag, attrs) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) e.setAttribute(k, v);
  return e;
}

/** An <svg> of the layout {w, h, shapes} (+ `extraH` empty px under it, used by the GIF for its caption). */
export function drawSvg(L, pal, extraH = 0) {
  const H = L.h + extraH;
  const svg = el("svg", { viewBox: `0 0 ${L.w} ${H}`, width: L.w, height: H, class: "dg-svg", role: "img" });
  svg.append(el("rect", { x: 0, y: 0, width: L.w, height: H, fill: pal.bg }));
  const defs = el("defs", {});
  pal.tones.concat([pal.axis, pal.focus]).forEach((c, i) => {
    const m = el("marker", { id: `dg-a${i}`, viewBox: "0 0 10 10", refX: 8.5, refY: 5, markerWidth: 6.5, markerHeight: 6.5, orient: "auto-start-reverse" });
    m.append(el("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: c }));
    defs.append(m);
  });
  const glow = el("filter", { id: "dg-glow", x: "-20%", y: "-30%", width: "140%", height: "160%" });
  glow.append(el("feDropShadow", { dx: 0, dy: 0, stdDeviation: 5, "flood-color": pal.focus, "flood-opacity": 0.45 }));
  defs.append(glow);
  svg.append(defs);
  for (const s of L.shapes) {
    let e;
    if (s.type === "rect") e = el("rect", { x: s.x, y: s.y, width: s.w, height: s.h, rx: s.rx || 0 });
    else if (s.type === "path") e = el("path", { d: s.d, fill: "none", pathLength: 100, "stroke-linecap": "round" });
    else {
      e = el("text", { x: s.x, y: s.y, "text-anchor": s.anchor || "start", "font-size": s.size || 15,
        "font-family": "Segoe UI, system-ui, sans-serif", "paint-order": "stroke", "stroke-linejoin": "round" });
      e.textContent = s.text;
    }
    e.dataset.cls = s.cls || "";
    if (s.ref) e.dataset.ref = s.ref;
    colour(e, s, pal, false);
    svg.append(e);
  }
  return svg;
}

function colour(e, s, pal, focus) {
  const cls = s.cls || "", tone = pal.tones[(s.tone ?? 0) % pal.tones.length];
  if (s.type === "rect") {
    const solid = /\b(bar|dot|pill|seg|chip)\b/.test(cls), pick = /\bpick\b/.test(cls);
    e.setAttribute("fill", pick ? "none" : solid ? tone : mix(tone, pal.bg, focus ? 0.76 : 0.88));
    if (s.opacity != null) e.setAttribute("fill-opacity", s.opacity);
    e.setAttribute("stroke", focus ? pal.focus : solid ? "none" : tone);
    e.setAttribute("stroke-width", focus ? 3 : pick ? 2.5 : 1.6);
    e.setAttribute("filter", focus ? "url(#dg-glow)" : "");
  } else if (s.type === "path") {
    const axis = cls === "axis", c = focus ? pal.focus : axis ? pal.axis : tone;
    const i = focus ? pal.tones.length + 1 : axis ? pal.tones.length : (s.tone ?? 0) % pal.tones.length;
    e.setAttribute("stroke", c);
    e.setAttribute("stroke-width", s.width ? s.width + (focus ? 1 : 0) : axis ? 2 : focus ? 3.4 : 2.6);
    if (s.opacity != null) e.setAttribute("stroke-opacity", s.opacity);
    if (s.arrow) e.setAttribute("marker-end", `url(#dg-a${i})`);
  } else {
    const label = /\blabel\b/.test(cls), strong = /when|head|pill-label|edge-label|value/.test(cls);
    e.setAttribute("fill", /pill-label|inbar|chip-label/.test(cls) ? "#fff" : /edge-label|when|value/.test(cls) ? tone : /note/.test(cls) ? pal.muted : /head/.test(cls) ? tone : pal.ink);
    e.setAttribute("font-weight", strong || label || /inbar|chip-label/.test(cls) ? 600 : 400);
    e.setAttribute("stroke", /edge-label|when|head|value/.test(cls) ? pal.bg : "none");
    e.setAttribute("stroke-width", /edge-label|when|head|value/.test(cls) ? 4 : 0);
  }
}

/** Show the ids in `visible`, hide the rest, ring `focus`. Ids in `fresh` (just shown) are drawn at `k` (0..1) of
 * their entrance — a partial frame for the GIF; on the page (k = null) they get the CSS entrance instead. */
export function paintStep(svg, L, visible, focus, pal, { fresh = new Set(), k = null } = {}) {
  [...svg.children].filter((e) => e.dataset?.cls !== undefined).forEach((e, i) => {
    const s = L.shapes[i], ref = s.ref, on = !ref || visible.has(ref), isNew = !!ref && fresh.has(ref);
    colour(e, s, pal, !!ref && ref === focus);
    e.classList.remove("dg-in");
    if (!on) { e.style.opacity = "0"; return; }
    const head = e.getAttribute("marker-end");
    if (k == null) {
      e.style.opacity = "1";
      e.style.strokeDasharray = e.style.strokeDashoffset = "";
      if (isNew) {
        void e.getBBox?.();
        e.classList.add("dg-in");
        if (head) { e.removeAttribute("marker-end"); setTimeout(() => e.setAttribute("marker-end", head), 850); }   // the head once the line is drawn
      }
      return;
    }
    const t = isNew ? k : 1;
    if (s.type === "path") {
      e.style.strokeDasharray = "100"; e.style.strokeDashoffset = String(100 * (1 - t)); e.style.opacity = "1";
      if (head && t < 1) e.removeAttribute("marker-end");
    } else e.style.opacity = String(t);
  });
}
