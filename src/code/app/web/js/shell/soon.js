// Placeholder pages of the big functions that are not built yet.
import { h, mount } from "../utils.js";

const SOON = {
};

export function renderSoon(el, area) {
  const [name, sub, text] = SOON[area] || [area, "", ""];
  mount(el, h("div", { class: "soon" },
    h("p", { class: "eyebrow" }, sub),
    h("h1", {}, name),
    h("p", { class: "muted" }, text),
    h("p", { class: "muted" }, "Sắp có.")));
}
