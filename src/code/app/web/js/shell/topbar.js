// The top bar: brand, one tab per module (coloured dot, sliding underline), the search box slot, theme, user, fold.
import { h, mount } from "../utils.js";
import { ico } from "./icons.js";
import { peek, toggleFold } from "./ribbon.js";

let tabsEl, inkEl;

/** `mods` = the user's modules; onOpen(modKey) when a tab is pressed. Double-click a tab folds the ribbon. */
export function paintTabs(el, mods, current, onOpen) {
  tabsEl = el;
  inkEl = h("span", { class: "rb-ink", "aria-hidden": "true" });
  mount(el, inkEl, mods.map((m) => h("button", { type: "button", class: "rb-tab", role: "tab", "data-mod": m.key, style: `--c:var(${m.color})`,
    "aria-selected": String(m.key === current), onClick: () => { peek(); onOpen(m.key); }, onDblclick: () => toggleFold() },
    h("span", { class: "rb-dot" }), m.label)));
  el.hidden = mods.length < 2;
  requestAnimationFrame(() => moveInk());
  window.addEventListener("resize", () => moveInk());
}

export function selectTab(modKey, color) {
  tabsEl?.querySelectorAll(".rb-tab").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.mod === modKey)));
  if (inkEl && color) inkEl.style.background = `var(${color})`;
  moveInk();
}

function moveInk() {
  const on = tabsEl?.querySelector('.rb-tab[aria-selected="true"]');
  if (!on || !inkEl) return;
  inkEl.style.left = `${on.offsetLeft + 10}px`;
  inkEl.style.width = `${on.offsetWidth - 20}px`;
}

export function foldButton(el) {
  mount(el, ico("chev", 18, 2.2));
  el.addEventListener("click", () => toggleFold());
}
