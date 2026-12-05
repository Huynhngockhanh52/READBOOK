// A panel sliding in from the right: a list of books (from a chart bar), each opening the book window.
import { fieldStyle } from "../fieldStyle.js";
import { setState, topOf } from "../store.js";
import { h, mount } from "../utils.js";

let el = null, scrim = null;

export function closeDrawer() { el?.classList.remove("open"); scrim?.classList.remove("open"); }

/** title, sub, books (store books), footer: [Element…] */
export function openDrawer({ title, sub = "", color = "var(--accent)", books, footer = [] }) {
  if (!el) {
    scrim = h("div", { class: "pt-scrim", onClick: closeDrawer });
    el = h("aside", { class: "pt-drawer", role: "dialog", "aria-modal": "true" });
    document.body.append(scrim, el);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });
  }
  el.style.setProperty("--fc", color);
  mount(el,
    h("header", { class: "pt-dr-h" }, h("h3", {}, title), sub ? h("p", { class: "muted" }, sub) : null),
    h("div", { class: "pt-dr-list" }, books.map((b) => h("button", { type: "button", class: "pt-bl", onClick: () => setState({ openBookId: b.id }) },
      b.cover ? h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy" }) : h("span", { class: "pt-bl-ph" }),
      h("span", {}, h("b", {}, b.title), h("small", {}, [b.year, b.field_ids[0] ? fieldStyle(topOf(b.field_ids[0])).code : null].filter(Boolean).join(" · ")))))),
    h("footer", { class: "pt-dr-f" }, h("button", { type: "button", class: "btn", onClick: closeDrawer }, "Đóng"), footer));
  requestAnimationFrame(() => { el.classList.add("open"); scrim.classList.add("open"); });
}
