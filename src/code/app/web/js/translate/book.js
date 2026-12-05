// One book of Translate: header, then the tabs "Đọc" (reader) and "Xử lý" (queue + run form + chapters).
// With {refresh: true} (the person came back to the window, pressed "Tải lại", or a run ended) the book is read again
// from its folder and only what changed is drawn again, in place: picks, unsaved chapter edits and the reading place
// stay. A refresh never opens a page the person has left. A class account (Account) only has "Đọc": no tabs.
import { isClass } from "../store.js";
import { bookHero } from "../parts/bookHero.js";
import { statChip } from "../shell/hero.js";
import { ico } from "../shell/icons.js";
import { ICONS, h, icon, mount, toast } from "../utils.js";
import { tapi } from "./api.js";
import { reloadTranslate } from "./index.js";
import { renderProcess } from "./process.js";
import { watchQueue } from "../queue.js";
import { lastChapter, renderReader } from "./reader.js";

function header(detail, view, go) {
  const n = detail.chapters.length, has = (k) => detail.chapters.filter((c) => c.steps?.[k]).length;
  const pdf = detail.kind === "pdf";
  const openSrc = !isClass() && detail.source_ok                  // the book file itself, in a new tab (left of the counts)
    ? h("a", { class: "ph-chip link tr-open-src", href: tapi.sourceUrl(detail.year, detail.title), target: "_blank", rel: "noopener",
      title: pdf ? "Mở file PDF gốc ở tab mới" : "Tải file EPUB gốc" }, h("span", { class: "ph-chip-ic" }, ico("book", 16)), h("b", {}, pdf ? "Mở PDF" : "Tải EPUB"))
    : null;
  const stats = isClass() ? [statChip(n, "chương được xem", "list"), statChip(detail.chapters.filter((c) => c.reader).length, "chương có bản đọc", "read")]
    : [openSrc, statChip(n, "chương", "list"), statChip(has("md"), "đã dịch", "lang"), statChip(has("done"), "đã duyệt", "check")].filter(Boolean);
  const lead = isClass() ? `${detail.year}` : `${detail.year}, ${detail.kind.toUpperCase()}, file ${detail.source}`;
  return h("div", { class: "tr-book-head" },
    bookHero({ stem: detail.stem, title: detail.title, lead, stats,
      back: [isClass() ? "Danh sách sách" : "Sách đang dịch", () => go(null)],
      tabs: isClass() ? null : [["read", "Đọc"], ["process", "Xử lý"]], tab: view.tab === "process" ? "process" : "read",
      onTab: (t) => go({ ...view, tab: t }),
      extra: [h("button", { type: "button", class: "btn ghost small tr-reload", title: isClass() ? "Tải lại chương" : "Đọc lại thư mục sách (file bạn thêm hay sửa bằng tay)",
        onClick: () => reloadTranslate(true) }, icon(ICONS.refresh, 14), "Tải lại")] }),
    isClass() || detail.source_ok ? null : h("p", { class: "tr-warn" }, "Không thấy file sách gốc. Bước 2–4 vẫn chạy được; bước 1 cần sửa source trong book.toml."));
}

/** `view` = {year, title, tab: "read" | "process", key}; `go(view)` changes the view (null = back to the list). */
export async function renderBook(el, view, go, { refresh = false } = {}) {
  // each navigation takes a new token; a refresh keeps the current one. A response for an older navigation that comes
  // back after a newer one was asked for is dropped (otherwise a slow reply would draw an old chapter over the new)
  const token = refresh ? el.bookToken : (el.bookToken = (el.bookToken || 0) + 1);
  let detail;
  try {
    detail = await tapi.book(view.year, view.title);
  } catch (err) {
    if (refresh || el.bookToken !== token) return;   // a refresh fails quietly; an old navigation says nothing
    toast(err.message, { error: true });
    go(null);
    return;
  }
  if (el.bookToken !== token) return;               // another chapter / tab was asked for meanwhile: that one wins
  const pick = view.key && detail.chapters.some((c) => c.key === view.key && c.reader) ? view.key : lastChapter(detail);
  const onKey = (key) => go({ ...view, key });
  const id = `${view.year}/${view.title}`;
  const tabName = view.tab === "process" && !isClass() ? "process" : "read";
  const shown = el.querySelector(":scope > .tr-body");
  const same = shown && el.dataset.book === id && el.dataset.tab === tabName;
  if (refresh && !same) return;                       // the person moved to another book or tab meanwhile
  // Same book and tab: "Đọc" swaps the chapter in place (no flash, no jump); a refresh redraws what changed.
  if (same && (refresh || tabName === "read")) {
    const json = JSON.stringify(detail);
    const changed = json !== el.detailJson;
    el.detailJson = json;
    if (changed) el.querySelector(":scope > .tr-book-head")?.replaceWith(header(detail, view, go));
    if (tabName === "read") renderReader(shown, detail, pick, onKey, { refresh });
    else if (changed) renderProcess(shown.querySelector(":scope > .tr-proc"), detail, () => renderBook(el, view, go, { refresh: true }));
    return;
  }
  el.dataset.book = id;
  el.dataset.tab = tabName;
  el.detailJson = JSON.stringify(detail);
  const body = h("div", { class: "tr-body enter" });
  mount(el, header(detail, view, go), body);
  if (tabName === "process") {
    const queue = h("section", { class: "tr-queue", "aria-label": "Hàng đợi" });
    const proc = h("div", { class: "tr-proc" });
    mount(body, queue, proc);
    const reload = () => renderBook(el, view, go, { refresh: true });
    watchQueue(queue, reload);
    renderProcess(proc, detail, reload);
  } else {
    renderReader(body, detail, pick, onKey);
  }
}
