// A small card under an anchor (filters, quick menus). Closes on Esc or a click outside; one open at a time.
import { h } from "../utils.js";

let current = null;

/** draw(card) fills the card (called again by update()); returns {el, close, update}. */
export function popover(anchor, draw, { width = 720, cls = "" } = {}) {
  current?.close();
  const el = h("div", { class: `pt-pop ${cls}`, role: "dialog" });
  const api = {
    el,
    update: () => draw(el, api),
    close: () => { el.remove(); document.removeEventListener("mousedown", outside, true); document.removeEventListener("keydown", esc); if (current === api) current = null; },
  };
  const outside = (e) => { if (!el.contains(e.target) && !anchor?.contains(e.target)) api.close(); };
  const esc = (e) => { if (e.key === "Escape") api.close(); };
  draw(el, api);
  document.body.append(el);
  el.style.width = `min(${width}px, 94vw)`;
  const r = anchor?.getBoundingClientRect() || { left: 20, bottom: 80 };
  el.style.left = `${Math.max(12, Math.min(innerWidth - el.offsetWidth - 12, r.left))}px`;
  el.style.top = `${Math.min(r.bottom + 8, innerHeight - 120)}px`;
  setTimeout(() => { document.addEventListener("mousedown", outside, true); document.addEventListener("keydown", esc); }, 0);
  current = api;
  return api;
}
