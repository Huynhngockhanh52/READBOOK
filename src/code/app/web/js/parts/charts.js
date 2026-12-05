// Small charts of the new pages (one hue for magnitude, fixed colours for named parts): segmented bar + legend,
// ranked horizontal bars, year columns. Values show in a tooltip on hover; bars grow once when drawn.
import { h } from "../utils.js";

let tip = null;
function tipOn(el, html) {
  el.addEventListener("mousemove", (e) => {
    if (!tip) { tip = h("div", { class: "pt-tip" }); document.body.append(tip); }
    tip.innerHTML = html;
    tip.classList.add("show");
    tip.style.left = `${Math.min(innerWidth - tip.offsetWidth - 8, e.clientX + 14)}px`;
    tip.style.top = `${e.clientY + 16}px`;
  });
  el.addEventListener("mouseleave", () => tip?.classList.remove("show"));
}
const grow = (fn) => requestAnimationFrame(() => requestAnimationFrame(fn));
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

/** parts: [{label, n, color, dark (dark text)}]; thin: a slim bar without numbers. */
export function segbar(parts, { thin = false } = {}) {
  const sum = parts.reduce((a, p) => a + p.n, 0) || 1;
  const segs = parts.map((p) => {
    const s = h("span", { class: `pt-seg${p.dark ? " dark" : ""}`, style: `background:${p.color}` }, !thin && p.n / sum > 0.09 ? String(p.n) : "");
    tipOn(s, `<b>${esc(p.label)}</b><br>${p.n} cuốn · ${Math.round((p.n / sum) * 100)}%`);
    return s;
  });
  grow(() => segs.forEach((s, i) => { s.style.flex = `${parts[i].n} 1 0`; }));
  return h("div", { class: `pt-segbar${thin ? " thin" : ""}` }, segs);
}

export const legend = (parts) => h("ul", { class: "pt-legend" }, parts.map((p) => h("li", {}, h("span", { class: "pt-sw", style: `background:${p.color}` }), h("span", {}, p.label), h("b", {}, String(p.n)))));

/** rows: [{label, n, color (a dot), onClick}] already ranked; max: the longest bar's value. */
export function hbars(rows, max) {
  return rows.map((r) => {
    const fill = h("i");
    const el = h("button", { type: "button", class: "pt-hb", style: `--fc:${r.color}`, onClick: r.onClick }, h("span", { class: "pt-hb-dot" }), h("span", { class: "pt-hb-nm" }, r.label), h("span", { class: "pt-hb-tr" }, fill), h("span", { class: "pt-hb-n" }, String(r.n)));
    tipOn(el, `<b>${esc(r.label)}</b><br>${r.n} cuốn${r.onClick ? "<br><span style='opacity:.7'>Bấm để xem danh sách</span>" : ""}`);
    grow(() => { fill.style.width = `${max ? (r.n / max) * 100 : 0}%`; });
    return el;
  });
}

/** buckets: [[label, n]]; the highest and the last two are labelled with their value. */
export function columns(buckets, { height = 190 } = {}) {
  const NS = "http://www.w3.org/2000/svg", W = 520, padL = 30, padB = 24, top = 18;
  const max = Math.max(10, ...buckets.map(([, n]) => n)), step = Math.ceil(max / 2 / 10) * 10;
  const y = (v) => top + (height - top - padB) * (1 - v / (step * 2)), bw = (W - padL) / buckets.length;
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${height}`); svg.setAttribute("class", "pt-cols"); svg.setAttribute("role", "img");
  const mk = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (text != null) e.textContent = text; return e; };
  for (const g of [0, step, step * 2]) { svg.append(mk("line", { class: "grid", x1: padL, x2: W, y1: y(g), y2: y(g) }), mk("text", { x: padL - 6, y: y(g) + 4, "text-anchor": "end" }, g)); }
  const peak = Math.max(...buckets.map(([, n]) => n));
  buckets.forEach(([label, n], i) => {
    const x = padL + i * bw + bw * 0.18, w = bw * 0.64, yy = y(n), g = mk("g", {});
    g.append(mk("rect", { class: "hit", x: padL + i * bw, y: top, width: bw, height: height - top - padB }),
      mk("path", { class: `col${i === 0 ? " dim" : ""}`, d: `M${x},${y(0)} V${yy + 3} Q${x},${yy} ${x + 3},${yy} H${x + w - 3} Q${x + w},${yy} ${x + w},${yy + 3} V${y(0)} Z` }),
      mk("text", { x: x + w / 2, y: height - 6, "text-anchor": "middle" }, label.replace(/^20/, "’")));
    if (n && (n === peak || i >= buckets.length - 2)) g.append(mk("text", { class: "v", x: x + w / 2, y: yy - 6, "text-anchor": "middle" }, n));
    tipOn(g, `<b>${label.startsWith("≤") ? `Năm ${label.slice(1)} trở về trước` : `Năm ${label}`}</b><br>${n} cuốn`);
    svg.append(g);
  });
  return svg;
}
