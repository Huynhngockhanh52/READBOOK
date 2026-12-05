// The Slide area: the list of books (with slide progress), or one book (tabs Xem / Xử lý), kept in step with the
// ribbon by shell/bookArea.js.
import { bookArea } from "../shell/bookArea.js";
import { renderBook } from "./book.js";
import { renderList } from "./list.js";

const area = bookArea({
  mod: "slide", store: "slideView", tabs: { view: "view", proc: "process" },
  draw: (root, view, go) => (view ? renderBook(root, view, go)
    : renderList(root, (year, title, tab = "view") => go({ year, title, tab, key: null }))),
});

export const renderSlide = (el, where = "list") => area.render(el, where);
