// One book of Slide: header, then the tabs "Xem" (PDF of a chapter + its slide list) and "Xử lý" (queue, run form,
// chapters × steps). A class account (Account) only has "Xem": no tabs, no queue.
import { isClass } from "../store.js";
import { bookHero } from "../parts/bookHero.js";
import { statChip } from "../shell/hero.js";
import { watchQueue } from "../queue.js";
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
  const n = detail.chapters.length, count = (k) => detail.chapters.filter((c) => c.steps[k]).length;
  const body = h("div", { class: "sl-body tr-body enter" });
  mount(el, h("div", { class: "tr-book-head" }, bookHero({ stem: detail.stem, title: detail.title,
    lead: isClass() ? `${detail.year}` : `${detail.year}, template ${detail.template}`,
    stats: isClass() ? [statChip(n, "chương được xem", "list"), statChip(count("pdf"), "chương có slide", "slide")]
      : [statChip(n, "chương", "list"), statChip(count("done"), "đã duyệt", "check"), statChip(count("pptx"), "có PPTX", "slide"), statChip(count("pdf"), "xem được", "page")],
    back: ["Slide bài giảng", () => go(null)],
    tabs: isClass() ? null : [["view", "Xem"], ["process", "Xử lý"]], tab: tabName, onTab: (t) => go({ ...view, tab: t }) })), body);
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
    watchQueue(queue, reload);
    renderProcess(proc, detail, reload, onKey);
  } else {
    renderViewer(body, detail, pick, onKey, toProcess);
  }
}
