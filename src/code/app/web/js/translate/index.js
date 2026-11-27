// The Translate area: the list of books being translated, or one book. Remembers where you were.
// Follows the folder data/: files added or edited by hand show up when the person comes back to the browser window
// (focus / tab shown again) or presses "Tải lại"; only what changed is drawn again.
import { isClass } from "../store.js";
import { storage, toast } from "../utils.js";
import { renderBook } from "./book.js";
import { refreshList, renderList } from "./list.js";

let view = storage.get("translateView", null);     // null = list; {year, title, tab, key} = one book
let root = null;
let refreshing = null;

function go(next) {
  // Another chapter of the same book and tab: the reader swaps the page in place and scrolls itself, after loading.
  const sameTab = view && next && view.year === next.year && view.title === next.title && view.tab === next.tab;
  view = next;
  storage.set("translateView", view);
  paint();
  if (!sameTab) window.scrollTo({ top: 0 });
}

function paint() {
  if (!root) return;
  if (view) renderBook(root, view, go);
  else renderList(root, (year, title, tab = "read") => go({ year, title, tab, key: null }));
}

export function renderTranslate(el) {
  root = el;
  paint();
}

/** Read the shown page again from data/ (`manual`: the "Tải lại" button, which says so when done). */
export function reloadTranslate(manual = false) {
  if (!root || root.closest("[hidden]")) return Promise.resolve();       // Translate is not on screen
  refreshing ??= (view ? renderBook(root, view, go, { refresh: true }) : refreshList(root))
    .catch(() => {})
    .finally(() => { refreshing = null; });
  return manual ? refreshing.then(() => toast(isClass() ? "Đã tải lại." : "Đã đọc lại thư mục sách.")) : refreshing;
}

window.addEventListener("focus", () => reloadTranslate());
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") reloadTranslate(); });

/** Open one book (from the Management book dialog, or after creating it). */
export function openTranslateBook(year, title, tab = "read") {
  view = { year, title, tab, key: null };
  storage.set("translateView", view);
}
