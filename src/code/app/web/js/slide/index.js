// The Slide area: the list of books (with slide progress), or one book. Remembers where you were.
import { storage } from "../utils.js";
import { renderBook } from "./book.js";
import { renderList } from "./list.js";

let view = storage.get("slideView", null);     // null = list; {year, title, tab: "view" | "process", key} = one book
let root = null;

function go(next) {
  // Another chapter of the same book on "Xem": the viewer swaps the chapter in place, without jumping to the top.
  const sameTab = view && next && view.year === next.year && view.title === next.title && view.tab === next.tab;
  view = next;
  storage.set("slideView", view);
  paint();
  if (!sameTab) window.scrollTo({ top: 0 });
}

function paint() {
  if (!root) return;
  if (view) renderBook(root, view, go);
  else renderList(root, (year, title, tab = "view") => go({ year, title, tab, key: null }));
}

export function renderSlide(el) {
  root = el;
  paint();
}
