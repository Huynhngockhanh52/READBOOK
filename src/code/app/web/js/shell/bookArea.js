// A module whose page is "the list of books, or one book with tabs" (Translate, Slide). Keeps the shown book in
// storage and in step with the ribbon: the list is area "list", each tab of a book is an area (Translate: read / proc,
// Slide: view / proc). Pressing a ribbon group opens the last book on that tab; opening a book from the list or
// switching its tab moves the ribbon to the matching group.
import { storage, toast } from "../utils.js";
import { currentNav, showArea } from "./app.js";

/** opts: {mod, store (storage key), tabs: {area: tab}, draw(root, view, go)}. → {render(el, area), go(view), preset(view), view(), root()} */
export function bookArea({ mod, store, tabs, draw }) {
  let view = storage.get(store, null);
  let last = storage.get(`${store}Last`, null) || view;           // the last book opened (what a ribbon group reopens)
  let root = null;
  const areaOf = (v) => (v ? Object.keys(tabs).find((a) => tabs[a] === v.tab) || Object.keys(tabs)[0] : "list");
  const keep = () => { storage.set(store, view); if (view) { last = view; storage.set(`${store}Last`, view); } };

  function go(next) {
    const sameTab = view && next && view.year === next.year && view.title === next.title && view.tab === next.tab;
    view = next;
    keep();
    const area = areaOf(view), nav = currentNav();
    if (nav.mod === mod && nav.area !== area) { showArea(mod, area); return; }   // the shell draws (render below)
    if (root) draw(root, view, go);
    if (!sameTab) window.scrollTo({ top: 0 });
  }

  function render(el, area) {
    root = el;
    if (area === "list") view = null;
    else if (tabs[area]) {
      const base = view || last;
      if (!base) { toast("Chọn một cuốn trong danh sách trước."); setTimeout(() => showArea(mod, "list")); }
      else view = { ...base, tab: tabs[area] };
    }
    keep();
    draw(root, view, go);
  }

  /** Choose the book to show next without drawing (the caller then shows the area, e.g. showArea(mod, "proc")). */
  function preset(next) { view = next; keep(); }

  return { render, go, preset, view: () => view, root: () => root };
}
