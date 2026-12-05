// The title card at the top of every page: icon (or a book cover), "Module › Group", title, one line, a row of stat
// chips and actions on the right. When a new area is shown, a light runs once around its border.
import { h } from "../utils.js";
import { currentNav } from "./app.js";
import { ico } from "./icons.js";
import { groupOfArea, moduleOf } from "./router.js";

const NS = "http://www.w3.org/2000/svg";
let lastKey = "";

/** opts: {icon | cover (Element), title, lead, stats: [statChip…], actions: [Element…], crumb?: string} */
export function hero({ icon = "info", cover = null, title, lead = "", stats = [], actions = [], crumb = null }) {
  const nav = currentNav(), key = `${nav.mod}/${nav.area}`, play = key !== lastKey;
  lastKey = key;
  const mod = moduleOf(nav.mod), group = groupOfArea(nav.mod, nav.area);
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "ph-trace"); svg.setAttribute("aria-hidden", "true");
  const rects = [0, 1].map((i) => { const r = document.createElementNS(NS, "rect"); r.setAttribute("pathLength", "100"); if (i) r.setAttribute("class", "glow"); svg.append(r); return r; });
  const el = h("section", { class: `ph${play ? " play" : ""}` }, svg,
    cover ? h("span", { class: "ph-cover" }, cover) : h("span", { class: "ph-ic" }, ico(icon, 30)),
    h("div", { class: "ph-txt" },
      h("div", { class: "ph-crumb" }, h("b", {}, mod?.label || ""), ` › ${crumb || group?.name || ""}`),
      h("h1", {}, title),
      lead ? h("p", { class: "ph-lead" }, lead) : null,
      stats.length ? h("div", { class: "ph-stats" }, stats) : null),
    actions.length ? h("div", { class: "ph-act" }, actions) : null);
  new ResizeObserver(() => {                 // the rectangle follows the card's size (rounded like the card)
    const w = el.offsetWidth, hh = el.offsetHeight;
    svg.setAttribute("viewBox", `0 0 ${w} ${hh}`);
    for (const r of rects) { r.setAttribute("x", 1); r.setAttribute("y", 1); r.setAttribute("width", Math.max(0, w - 2)); r.setAttribute("height", Math.max(0, hh - 2)); r.setAttribute("rx", 15); }
  }).observe(el);
  return el;
}

/** A chip of the stat row: icon, number, label; with onClick it filters / navigates. */
export function statChip(n, label, icon = "info", onClick = null) {
  return h(onClick ? "button" : "span", { class: `ph-chip${onClick ? " link" : ""}`, type: onClick ? "button" : null, onClick },
    h("span", { class: "ph-chip-ic" }, ico(icon, 16)), h("b", {}, String(n)), h("span", {}, label));
}
