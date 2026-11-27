// One book of Slide: header, then the tabs "Xem" (PDF of a chapter + its slide list) and "Xử lý" (queue, run form,
// chapters × steps). A class account (Account) only has "Xem": no tabs, no queue.
import { isClass, state } from "../store.js";
import { renderQueue } from "../queue.js";
import { h, mount, toast } from "../utils.js";
import { sapi } from "./api.js";
import { renderProcess } from "./process.js";
import { lastChapter, renderViewer } from "./viewer.js";

/** `view` = {year, title, tab: "view" | "process", key}; `go(view)` changes the view (null = back to the list). */
export async function renderBook(el, view, go) {
  const token = (el.bookToken = (el.bookToken || 0) + 1);       // the newest navigation wins (see translate/book.js)
  let detail;
  try {
    detail = await sapi.book(view.year, view.title);
  } catch (err) {
    if (el.bookToken !== token) return;
    toast(err.message, { error: true });
    go(null);
    return;
  }
  if (el.bookToken !== token) return;
  const tabName = view.tab === "process" && !isClass() ? "process" : "view";
  const toProcess = isClass() ? null : () => go({ ...view, tab: "process" });
  const has = (key) => detail.chapters.some((c) => c.key === key && c.steps.pptx);
  const pick = view.key && has(view.key) ? view.key : lastChapter(detail);
  const onKey = (key) => go({ ...view, tab: "view", key });
  // Same book, still on "Xem": keep the header and let the viewer swap the chapter in place.
  const id = `${view.year}/${view.title}`;
  const shown = el.querySelector(":scope > .sl-body");
  if (tabName === "view" && shown && el.dataset.book === id && el.dataset.tab === "view") {
    renderViewer(shown, detail, pick, onKey, toProcess);
    return;
  }
  el.dataset.book = id;
  el.dataset.tab = tabName;
  const lib = state.books.find((b) => b.stem === detail.stem);
  const approved = detail.chapters.filter((c) => c.steps.done).length;
  const sub = isClass() ? `${detail.year}, ${detail.chapters.length} chương được xem`
    : `${detail.year}, ${detail.chapters.length} chương, ${approved} chương đã duyệt, template ${detail.template}`;
  const tab = (name, label) => h("button", { type: "button", class: "tr-tab", "aria-pressed": String(tabName === name),
    onClick: () => go({ ...view, tab: name }) }, label);
  const body = h("div", { class: "sl-body tr-body enter" });
  mount(el,
    h("button", { type: "button", class: "btn ghost small tr-back", onClick: () => go(null) }, "‹ Slide bài giảng"),
    h("header", { class: "tr-book-head" },
      lib?.cover ? h("img", { class: "tr-cover big", src: `/covers/${lib.cover}`, alt: "" }) : null,
      h("div", {},
        h("h1", {}, detail.title),
        h("p", { class: "muted" }, sub),
        isClass() ? null : h("div", { class: "tr-tabs", role: "group", "aria-label": "Chế độ" }, tab("view", "Xem"), tab("process", "Xử lý")))),
    body);
  if (tabName === "process") {
    const queue = h("section", { class: "tr-queue", "aria-label": "Hàng đợi" });
    const proc = h("div");
    mount(body, queue, proc);
    const reload = async () => {
      try {
        detail = await sapi.book(view.year, view.title);
        renderProcess(proc, detail, reload, onKey);
      } catch (err) {
        toast(err.message, { error: true });
      }
    };
    renderQueue(queue, reload);
    renderProcess(proc, detail, reload, onKey);
  } else {
    renderViewer(body, detail, pick, onKey, toProcess);
  }
}
