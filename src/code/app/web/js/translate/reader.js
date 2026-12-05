// Thẻ "Đọc": chapter list on the left (can be hidden), the chapter as a book page in the middle (from done/, else
// docx/, else the raw translation). Two modes: "Tiếng Việt" (the translation alone) and "Song ngữ" (the English
// original beside it, cut into rows that start at paired headings — see bilingual.js).
// Changing chapter keeps the old page (dimmed) until the new one has loaded, then swaps it in; changing mode re-lays
// the chapter already loaded. Remembers the mode, the chapter list shown/hidden, and the last chapter of each book.
import { isClass } from "../store.js";
import { repaint } from "../shell/app.js";
import { h, icon, mount, storage, toast } from "../utils.js";
import { READER_LABELS, tapi } from "./api.js";
import { pairSections } from "./bilingual.js";
import { blocks } from "./markdown.js";
import { tocEntry } from "./toc.js";

const MODES = [["vi", "Tiếng Việt"], ["bi", "Song ngữ"]];
const SIDEBAR = ["M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z", "M9 4v16"];
/** Height of the sticky top bar (taller on phones, where the areas get their own row) plus breathing room. */
const topGap = () => (document.querySelector(".topbar")?.getBoundingClientRect().bottom ?? 70) + 16;
let mode = storage.get("readerMode", "vi") === "bi" ? "bi" : "vi";
let size = Number(storage.get("readerSize", 17)) || 17;          // reading text size (A− / A+), 14–24 px
const SIZES = [14, 24];

/** The reading mode ("vi" | "bi"), also pressed from the ribbon (Translate › Đọc › Tiếng Việt / Song ngữ). */
export const readerMode = () => mode;
export function setReaderMode(v) { mode = v === "bi" ? "bi" : "vi"; storage.set("readerMode", mode); }
let tocHidden = storage.get("readerToc", "shown") === "hidden";

export function lastChapter(detail) {
  const readable = detail.chapters.filter((c) => c.reader);
  const saved = storage.get(`reader:${detail.year}/${detail.title}`, null);
  return (readable.find((c) => c.key === saved) || readable[0])?.key ?? null;
}

/** An element whose content is HTML blocks from markdown.js (safe: blocks() escapes every character of the source). */
function htmlBox(tag, props, html) {
  const el = h(tag, props);
  el.innerHTML = html.join("\n");
  return el;
}

function bilingual(vi, en) {
  const rows = pairSections(vi, en).map((pair) => {
    const row = h("div", { class: "tr-bi-row" });
    const more = pair.en.length ? h("button", { type: "button", class: "btn ghost small tr-bi-more", "aria-expanded": "false",
      onClick: () => {
        const open = row.classList.toggle("open");
        more.setAttribute("aria-expanded", String(open));
        more.textContent = open ? "Ẩn English" : "English";
      } }, "English") : null;
    mount(row, htmlBox("div", { class: "tr-page tr-bi-vi", lang: "vi" }, pair.vi), more,
      htmlBox("div", { class: "tr-page tr-bi-en", lang: "en" }, pair.en));
    return row;
  });
  return h("article", { class: "tr-bi" },
    h("div", { class: "tr-bi-head", "aria-hidden": "true" }, h("span", {}, "Tiếng Việt"), h("span", {}, "English")),
    rows);
}

/** Lay out a loaded chapter in the current mode. */
function showChapter(body, ch, detail) {
  const opts = { image: (src) => (src.startsWith("img/") ? tapi.imageUrl(detail.year, detail.title, src.slice(4)) : null) };
  const vi = blocks(ch.md, opts);
  if (mode === "bi" && ch.original) mount(body, bilingual(vi, blocks(ch.original, opts)));
  else mount(body, mode === "bi" ? h("p", { class: "tr-warn" }, "Chưa có bản gốc (bước 2).") : null,
    htmlBox("article", { class: "tr-page" }, vi));
}

/** Keep the current chapter visible in the (scrolling) chapter list without moving the window. */
function revealActive(nav, scrollTop) {
  if (scrollTop != null) nav.scrollTop = scrollTop;
  const item = nav.querySelector(".tr-toc-item.on");
  if (!item) return;
  if (item.offsetTop < nav.scrollTop) nav.scrollTop = item.offsetTop - 8;
  else if (item.offsetTop + item.offsetHeight > nav.scrollTop + nav.clientHeight) {
    nav.scrollTop = item.offsetTop + item.offsetHeight - nav.clientHeight + 8;
  }
}

/** Show chapter `key`. With {refresh: true} (the folder was read again) the chapter is fetched again quietly and drawn
 * again only when something changed, at the same reading place. */
export async function renderReader(el, detail, key, onKey, { refresh = false } = {}) {
  const readable = detail.chapters.filter((c) => c.reader);
  if (!key || !readable.length) {
    el.readerSig = null;
    mount(el, h("p", { class: "muted tr-empty" }, isClass() ? "Chưa có chương nào để đọc." :
      "Chưa có chương nào để đọc. Dịch (bước 3) hoặc tạo DOCX (bước 4) trước ở thẻ Xử lý."));
    return;
  }
  storage.set(`reader:${detail.year}/${detail.title}`, key);
  el.readerWant = key;                                // the chapter asked for last ("Sau" twice = two chapters)
  const token = (el.readerToken = (el.readerToken || 0) + 1);
  const old = el.querySelector(":scope > .tr-reader");
  if (!refresh && old) old.querySelector(".tr-read-body")?.classList.add("loading");
  else if (!old) mount(el, h("p", { class: "muted tr-empty" }, "Đang tải…"));
  let ch = null, error = null;
  try {
    ch = await tapi.chapter(detail.year, detail.title, key);
  } catch (err) {
    error = err;
  }
  if (el.readerToken !== token) return;              // another chapter was asked for meanwhile: that one wins
  const sig = JSON.stringify([key, mode, ch, error?.message, detail.chapters]);
  if (refresh && old && sig === el.readerSig) {       // nothing new: leave the page as it is, but not dimmed — this
    old.querySelector(".tr-read-body")?.classList.remove("loading");   // refresh may have taken over a chapter load
    return;
  }
  el.readerSig = sig;

  const at = readable.findIndex((c) => c.key === key);
  const nav = h("nav", { class: "tr-toc", id: "tr-toc", "aria-label": "Chương" }, detail.chapters.map((c) => {
    const { mark, title } = tocEntry(c);
    return h("button", { type: "button", class: `tr-toc-item${c.key === key ? " on" : ""}`, disabled: !c.reader,
      "aria-current": c.key === key ? "page" : null, title: c.reader ? c.title || c.key : "Chưa có bản dịch",
      onClick: () => c.key !== key && onKey(c.key) },
      h("span", { class: "tr-toc-key", "aria-hidden": "true" }, mark), h("span", { class: "tr-toc-title" }, title));
  }));
  const body = h("div", { class: "tr-read-body" });
  const root = h("div", { class: `tr-reader${mode === "bi" ? " bilingual" : ""}${tocHidden ? " toc-hidden" : ""}`, style: `--read-size:${size}px` });

  const tocLabel = () => (tocHidden ? "Hiện mục lục chương" : "Ẩn mục lục chương");
  const tocBtn = h("button", { type: "button", class: "btn ghost small tr-toc-btn", "aria-controls": "tr-toc",
    "aria-expanded": String(!tocHidden), "aria-label": tocLabel(), title: tocLabel() }, icon(SIDEBAR));
  tocBtn.addEventListener("click", () => {
    tocHidden = !tocHidden;
    storage.set("readerToc", tocHidden ? "hidden" : "shown");
    root.classList.toggle("toc-hidden", tocHidden);
    tocBtn.setAttribute("aria-expanded", String(!tocHidden));
    tocBtn.setAttribute("aria-label", tocLabel());
    tocBtn.title = tocLabel();
  });

  const modes = h("div", { class: "tr-mode", role: "group", "aria-label": "Chế độ đọc", dataset: { mode } },
    MODES.map(([val, label]) => h("button", { type: "button", dataset: { mode: val }, "aria-pressed": String(mode === val),
      onClick: () => {
        if (mode === val) return;
        setReaderMode(val);
        repaint();                                       // the ribbon's Tiếng Việt / Song ngữ follow
        modes.dataset.mode = mode;
        for (const b of modes.children) b.setAttribute("aria-pressed", String(b.dataset.mode === mode));
        root.classList.toggle("bilingual", mode === "bi");
        if (ch) showChapter(body, ch, detail);
      } }, label)));
  const pager = (dir) => {
    const next = readable[at + dir];
    return h("button", { type: "button", class: "btn small", disabled: !next, onClick: () => {
      const from = readable.findIndex((c) => c.key === el.readerWant);
      const to = readable[(from < 0 ? at : from) + dir];
      if (!to) return;
      el.readerWant = to.key;                           // a second click before this chapter shows goes one further
      onKey(to.key);
    } }, dir < 0 ? "‹ Trước" : "Sau ›");
  };
  const src = h("span", { class: `tr-src ${ch?.source || ""}` }, isClass() ? "" : READER_LABELS[ch?.source] || "");   // admin wording
  const zoom = (d) => h("button", { type: "button", class: "btn small tr-zoom", title: d < 0 ? "Chữ nhỏ hơn" : "Chữ to hơn", onClick: () => {
    size = Math.max(SIZES[0], Math.min(SIZES[1], size + d));
    storage.set("readerSize", size);
    root.style.setProperty("--read-size", `${size}px`);
  } }, d < 0 ? "A−" : "A+");
  mount(root, nav, h("div", { class: "tr-read-main" },
    h("div", { class: "tr-read-bar" }, tocBtn, src, modes, h("span", { class: "tr-zooms" }, zoom(-1), zoom(1)), pager(-1), pager(1)),
    body,
    h("div", { class: "tr-read-bar bottom" }, pager(-1), pager(1))));

  const tocTop = old?.querySelector(".tr-toc")?.scrollTop;
  if (error) {
    mount(body, h("p", { class: "tr-warn" }, error.message));
    toast(error.message, { error: true });
  } else {
    showChapter(body, ch, detail);
  }
  mount(el, root);
  revealActive(nav, tocTop);
  if (old && !refresh) {
    // Another chapter: start reading at its top — the text column, not the chapter list (which sits above the text
    // on narrow screens). Scroll when already past that point, or when it is out of sight further down.
    const main = root.querySelector(".tr-read-main").getBoundingClientRect().top;
    const top = main + window.scrollY - topGap();
    if (window.scrollY > top || main > window.innerHeight * 0.6) window.scrollTo({ top: Math.max(0, top) });
  }
}
