// The Translate area: the list of books being translated, or one book (tabs Đọc / Xử lý), kept in step with the
// ribbon by shell/bookArea.js. Follows the folder data/: files added or edited by hand show up when the person comes
// back to the browser window (focus / tab shown again) or presses "Tải lại"; only what changed is drawn again.
import { isClass } from "../store.js";
import { bookArea } from "../shell/bookArea.js";
import { toast } from "../utils.js";
import { renderBook } from "./book.js";
import { refreshList, renderList } from "./list.js";

const area = bookArea({
  mod: "translate", store: "translateView", tabs: { read: "read", proc: "process" },
  draw: (root, view, go) => (view ? renderBook(root, view, go)
    : renderList(root, (year, title, tab = "read") => go({ year, title, tab, key: null }))),
});
let refreshing = null;

export const renderTranslate = (el, where = "list") => area.render(el, where);

/** Read the shown page again from data/ (`manual`: the "Tải lại" button, which says so when done). */
export function reloadTranslate(manual = false) {
  const root = area.root(), view = area.view();
  if (!root || root.closest("[hidden]")) return Promise.resolve();       // Translate is not on screen
  refreshing ??= (view ? renderBook(root, view, area.go, { refresh: true }) : refreshList(root))
    .catch(() => {})
    .finally(() => { refreshing = null; });
  return manual ? refreshing.then(() => toast(isClass() ? "Đã tải lại." : "Đã đọc lại thư mục sách.")) : refreshing;
}

window.addEventListener("focus", () => reloadTranslate());
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") reloadTranslate(); });

/** Open one book (from the Management book dialog, Pipeline, Slide, or after creating it); the caller shows the area. */
export function openTranslateBook(year, title, tab = "read") { area.preset({ year, title, tab, key: null }); }
