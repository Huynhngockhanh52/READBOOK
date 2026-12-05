// "tokens" (tokenization): one to three sample texts; a step shows the raw text, cuts it into tokens (one colour per
// token, a leading space shown as ␣), then the id of each token in the vocabulary, then the token count per text (so
// two languages or two tokenizers can be compared). Pure part tested; colours in attributes for the GIF.
import { mix } from "../draw.js";
import { el, motion, shownAt, text } from "./svg.js";

export const W = 720;
const CH = 8.4, PADX = 14, GAP = 6, CHIP_H = 30, LINE_H = 58;

export const tokensIds = (d) => [...d.rows.map((r) => r.id), "split", "ids", "count"];
const shown = (t) => String(t).replace(/^ /, "␣");

/** Where each row's text and token chips go (chips wrap to the next line inside the width). */
export function tokensLayout(d) {
  let y = 24;
  const rows = d.rows.map((r) => {
    const top = y, chips = [];
    let x = 24, line = 0;
    r.tokens.forEach((tk, i) => {
      const w = Math.max(26, shown(tk.t).length * CH + PADX);
      if (x + w > W - 24 && x > 24) { x = 24; line += 1; }
      chips.push({ ...tk, i, x, y: top + 44 + line * LINE_H, w });
      x += w + GAP;
    });
    y = top + 44 + (line + 1) * LINE_H + 10;
    return { ...r, top, chips, chars: String(r.text).length };
  });
  return { W, H: y + 4, rows };
}

/** What step k shows: which rows, and whether the cut, the ids and the counts are up. */
export function tokensState(d, k) {
  const { vis, focus } = shownAt(d, k, tokensIds(d));
  return { rows: d.rows.map((r) => vis.has(r.id)), split: vis.has("split"), ids: vis.has("ids"), count: vis.has("count"), focus };
}

/** The SVG of a tokens diagram and set(k, t), as predictScene. */
export function tokensScene(d, pal, extraH = 0) {
  const L = tokensLayout(d), H = L.H + extraH;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "dg-svg", role: "img" });
  el("rect", { x: 0, y: 0, width: W, height: H, fill: pal.bg }, svg);
  const parts = L.rows.map((r) => {
    const g = el("g", {}, svg);
    text(g, 24, r.top + 4, r.label || "", { "font-size": 12.5, "font-weight": 700, fill: pal.muted });
    const raw = text(g, 24, r.top + 30, r.text, { "font-size": 17, fill: pal.ink, "font-family": "Consolas, monospace" });
    const chips = el("g", {}, g), ids = el("g", {}, g);
    r.chips.forEach((c) => {
      const tone = pal.tones[c.i % pal.tones.length];
      el("rect", { x: c.x, y: c.y - CHIP_H + 8, width: c.w, height: CHIP_H, rx: 6, fill: mix(tone, pal.bg, 0.78), stroke: tone, "stroke-width": 1.4 }, chips);
      text(chips, c.x + c.w / 2, c.y + 4, shown(c.t), { "text-anchor": "middle", "font-size": 14.5, fill: pal.ink, "font-family": "Consolas, monospace" });
      if (c.id != null) text(ids, c.x + c.w / 2, c.y + 26, String(c.id), { "text-anchor": "middle", "font-size": 11.5, "font-weight": 600, fill: tone, "font-family": "Consolas, monospace" });
    });
    const n = r.tokens.length, per = (r.chars / n).toFixed(1).replace(".", ",");
    const count = text(g, W - 24, r.top + 4, `${n} token · ${r.chars} ký tự · ${per} ký tự/token`, { "text-anchor": "end", "font-size": 12.5, "font-weight": 700, fill: pal.focus });
    return { g, raw, chips, ids, count };
  });

  function set(k, t = null) {
    const S = tokensState(d, k), P = tokensState(d, k - 1), m = motion(t != null);
    const at = (a, b) => (t == null ? (b ? 1 : 0) : (a ? 1 : 0) + ((b ? 1 : 0) - (a ? 1 : 0)) * t);
    parts.forEach((p, i) => {
      m.fade(p.g, at(P.rows[i], S.rows[i]));
      m.fade(p.raw, 1 - at(P.split, S.split));                         // the raw text gives way to its tokens
      m.fade(p.chips, at(P.split, S.split));
      m.fade(p.ids, at(P.ids, S.ids));
      m.fade(p.count, at(P.count, S.count));
    });
  }
  return { svg, w: W, h: L.H, set };
}
