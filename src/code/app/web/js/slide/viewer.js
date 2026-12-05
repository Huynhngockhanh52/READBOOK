// Thẻ "Xem": chapter list on the left (can be hidden, like the reader of Translate), the chapter's PDF in the middle
// (the browser's PDF viewer), its slides on the right — number, title, speaker notes, read from the PPTX itself so they
// always match the PDF. Clicking a slide moves the PDF to that page. Downloads: PPTX (to present with PowerPoint), PDF.
// A chapter with a PPTX but no PDF (or an older PDF) offers "Xuất PDF", which queues step 5 and reloads when done.
// A class account (Account) gets the same page without "Xuất PDF" or the template, and "Tải PPTX" only when allowed.
import { addRun, qapi } from "../queue.js";
import { isClass, state } from "../store.js";
import { tocEntry } from "../translate/toc.js";
import { h, icon, mount, storage, toast } from "../utils.js";
import { sapi } from "./api.js";
import { failReason, runOutcome, when } from "./status.js";

const SIDEBAR = ["M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z", "M9 4v16"];
const topGap = () => (document.querySelector(".topbar")?.getBoundingClientRect().bottom ?? 70) + 16;
let tocHidden = storage.get("slideToc", "shown") === "hidden";

const viewable = (detail) => detail.chapters.filter((c) => c.steps.pptx);

export function lastChapter(detail) {
  const ok = viewable(detail);
  const saved = storage.get(`slide:${detail.year}/${detail.title}`, null);
  return (ok.find((c) => c.key === saved) || ok.find((c) => c.steps.pdf) || ok[0])?.key ?? null;
}

/** Queue step 5 for one chapter, then call `done()` when that run has finished (polls the shared queue). */
async function exportPdf(detail, key, button, done) {
  button.disabled = true;
  button.textContent = "Đang xuất PDF…";
  try {
    const snap = await addRun({ kind: "slide", year: detail.year, title: detail.title, steps: "5", keys: [key],
      model: detail.model, options: {} });                      // step 5 exports the PPTX as it is: no template
    const id = snap.added;                                      // this run's id (another tab may queue at the same time)
    toast("Đã xếp lượt xuất PDF (làn nhanh). Trang tự cập nhật khi xong.");
    const started = Date.now();
    const poll = async () => {
      if (!button.isConnected || Date.now() - started > 15 * 60 * 1000) return;
      let rec = null;
      try { rec = runOutcome(await qapi.snapshot(), id); } catch { /* try again */ }   // null while queued or running again
      if (!rec) { setTimeout(poll, 2000); return; }
      if (rec.result !== "done") toast(`Xuất PDF không xong: ${failReason(rec.lines || [], key) || rec.result}`, { error: true });
      done();
    };
    setTimeout(poll, 2000);
  } catch (err) {
    toast(err.message, { error: true });
    button.disabled = false;
    button.textContent = "Xuất PDF";
  }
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

export async function renderViewer(el, detail, key, onKey, toProcess) {
  const chapters = viewable(detail);
  if (!key || !chapters.length) {
    mount(el, h("div", { class: "tr-empty sl-empty" },
      h("p", {}, "Chưa có chương nào có slide."),
      toProcess ? h("p", { class: "muted" }, "Tạo ở thẻ Xử lý: chọn các chương đã duyệt, chạy bước 1–5.") : null,
      toProcess ? h("button", { type: "button", class: "btn primary", onClick: toProcess }, "Sang thẻ Xử lý") : null));
    return;
  }
  storage.set(`slide:${detail.year}/${detail.title}`, key);
  el.slideWant = key;                                 // the chapter asked for last ("Sau" twice = two chapters)
  const token = (el.slideToken = (el.slideToken || 0) + 1);
  const old = el.querySelector(":scope > .sl-viewer");
  if (old) old.querySelector(".sl-main")?.classList.add("loading");
  else mount(el, h("p", { class: "muted tr-empty" }, "Đang tải…"));
  let deck = null, error = null;
  try {
    deck = await sapi.slides(detail.year, detail.title, key);
  } catch (err) {
    error = err;
  }
  if (el.slideToken !== token) return;                  // another chapter was asked for meanwhile: that one wins

  const ch = detail.chapters.find((c) => c.key === key);
  const at = chapters.findIndex((c) => c.key === key);
  const nav = h("nav", { class: "tr-toc sl-toc", id: "sv-toc", "aria-label": "Chương" }, detail.chapters.map((c) => {
    const { mark, title } = tocEntry(c);
    const note = !c.steps.pptx ? "Chưa có slide" : !c.steps.pdf ? "Có PPTX, chưa có PDF" : c.title || c.key;
    return h("button", { type: "button", class: `tr-toc-item${c.key === key ? " on" : ""}${c.steps.pptx && !c.steps.pdf ? " sl-nopdf" : ""}`,
      disabled: !c.steps.pptx, "aria-current": c.key === key ? "page" : null, title: note,
      onClick: () => c.key !== key && onKey(c.key) },
      h("span", { class: "tr-toc-key", "aria-hidden": "true" }, mark), h("span", { class: "tr-toc-title" }, title));
  }));
  const root = h("div", { class: `sl-viewer${tocHidden ? " toc-hidden" : ""}` });

  const tocLabel = () => (tocHidden ? "Hiện danh sách chương" : "Ẩn danh sách chương");
  const tocBtn = h("button", { type: "button", class: "btn ghost small tr-toc-btn", "aria-controls": "sv-toc",
    "aria-expanded": String(!tocHidden), "aria-label": tocLabel(), title: tocLabel() }, icon(SIDEBAR));
  tocBtn.addEventListener("click", () => {
    tocHidden = !tocHidden;
    storage.set("slideToc", tocHidden ? "hidden" : "shown");
    root.classList.toggle("toc-hidden", tocHidden);
    tocBtn.setAttribute("aria-expanded", String(!tocHidden));
    tocBtn.setAttribute("aria-label", tocLabel());
    tocBtn.title = tocLabel();
  });
  const pager = (dir) => {
    const next = chapters[at + dir];
    return h("button", { type: "button", class: "btn small", disabled: !next, title: next ? `Chương ${next.key}` : null,
      onClick: () => {
        const from = chapters.findIndex((c) => c.key === el.slideWant);
        const to = chapters[(from < 0 ? at : from) + dir];
        if (!to) return;
        el.slideWant = to.key;
        onKey(to.key);
      } }, dir < 0 ? "‹ Trước" : "Sau ›");
  };

  const hasPdf = ch.steps.pdf;
  const pdfUrl = sapi.pdfUrl(detail.year, detail.title, key);
  const pdfAt = (n) => `${pdfUrl}?v=${Math.round(ch.updated || 0)}#page=${n}&view=Fit`;     // whole slide in the frame
  const pdfFrame = (n) => h("iframe", { class: "sl-pdf", title: `PDF chương ${key}, slide ${n}`, src: pdfAt(n) });
  const frame = hasPdf ? h("div", { class: "sl-pdf-box" }, pdfFrame(1)) : null;
  const reloadChapter = () => onKey(key);
  const exportBtn = () => {
    const b = h("button", { type: "button", class: "btn primary small" }, "Xuất PDF");
    b.addEventListener("click", () => exportPdf(detail, key, b, reloadChapter));
    return b;
  };
  const reader = isClass();
  const meta = [reader ? null : deck?.template || ch.template || "template không rõ", `${deck?.count ?? ch.slides ?? 0} slide`,
    hasPdf ? `PDF ${when(ch.updated)}` : "chưa có PDF"].filter(Boolean).join(" · ");
  const canPptx = !reader || state.user?.pptx;
  const fileName = `${detail.title}_${key}`;
  const downloads = h("div", { class: "sl-files", id: "sv-files" },
    canPptx ? h("a", { class: "btn small primary", href: sapi.pptxUrl(detail.year, detail.title, key), download: `${fileName}.pptx`,
      title: "Tải file PowerPoint để trình chiếu" }, "Tải PPTX") : null,
    hasPdf ? h("a", { class: "btn small", href: pdfUrl, download: `${fileName}.pdf` }, "Tải PDF") : null,
    hasPdf ? h("a", { class: "btn small ghost", href: pdfUrl, target: "_blank", rel: "noopener" }, "Mở PDF tab mới") : null);

  let list = null;
  let pending = null;
  // n: the slide's number in the deck; page: its page in the PDF (PowerPoint leaves hidden slides out of the PDF)
  const select = (n, page = n) => {
    if (!frame) return;
    // The browser's PDF viewer ignores a new #page on a PDF already loaded: load a frame at that page over the old
    // one, then drop the old one (no blank flash). Only the last click counts.
    pending?.remove();
    const next = pdfFrame(page);
    next.classList.add("next");
    pending = next;
    const show = () => {
      if (pending !== next) return;
      let type = null;
      try { type = next.contentDocument?.contentType; } catch { /* the PDF viewer: fine */ }
      if (type === "application/json") {               // 401 / 403: logged out or locked meanwhile
        window.dispatchEvent(new CustomEvent("auth-required"));
        return;
      }
      for (const f of [...frame.children]) if (f !== next) f.remove();
      next.classList.remove("next");
      pending = null;
    };
    next.addEventListener("load", show);
    setTimeout(show, 3000);                         // in case the viewer never reports "load"
    frame.append(next);
    for (const b of list.querySelectorAll(".sl-slide")) {
      const on = Number(b.dataset.n) === n;
      b.classList.toggle("on", on);
      b.setAttribute("aria-current", on ? "true" : "false");
    }
  };
  if (deck) {
    list = h("ol", { class: "sl-slide-list" }, deck.slides.map((s) => h("li", {},
      h("button", { type: "button", class: `sl-slide${(s.page ?? s.n) === 1 && !s.hidden && frame ? " on" : ""}${s.hidden ? " hidden-slide" : ""}`,
        dataset: { n: String(s.n) }, disabled: !frame || s.hidden,
        title: s.hidden ? "Slide ẩn: không có trong PDF (vẫn có trong PPTX)" : frame ? `Tới slide ${s.n} trong PDF` : null,
        onClick: () => select(s.n, s.page ?? s.n) },
        h("span", { class: "sl-slide-n" }, s.n),
        h("span", { class: "sl-slide-text" },
          h("span", { class: "sl-slide-title" }, s.title || h("span", { class: "muted" }, "(không có tiêu đề)"),
            s.hidden ? h("span", { class: "tr-tag" }, "ẩn") : null),
          s.notes ? h("span", { class: "sl-slide-notes" }, s.notes) : null)))));
  }

  mount(root, nav,
    h("div", { class: "sl-main" },
      h("div", { class: "tr-read-bar sl-bar" }, tocBtn, pager(-1),
        h("span", { class: "sl-meta" }, h("strong", {}, ch.title || `Chương ${key}`), h("span", { class: "muted" }, meta)),
        downloads, pager(1)),
      ch.pdf_stale && !reader ? h("p", { class: "tr-warn sl-stale" }, "PDF cũ hơn file PPTX (PPTX đã dựng lại). ", exportBtn()) : null,
      frame || (reader ? h("div", { class: "sl-nopdf-box" }, h("p", {}, "Chương này chưa có PDF.")) : h("div", { class: "sl-nopdf-box" },
        h("p", {}, "Chương này có PowerPoint nhưng chưa có PDF để xem trên web."),
        h("p", { class: "muted" }, "Xuất PDF dùng PowerPoint trên máy chạy thư viện (đóng PowerPoint trước khi xuất)."),
        exportBtn()))),
    h("aside", { class: "sl-slides", "aria-label": "Slide trong chương" },
      h("div", { class: "sl-slides-head" }, h("strong", {}, "Slide trong chương"), deck ? h("span", { class: "muted" }, ` ${deck.count}`) : null),
      error ? h("p", { class: "tr-warn" }, error.message) : list));

  const tocTop = old?.querySelector(".sl-toc")?.scrollTop;
  mount(el, root);
  revealActive(nav, tocTop);
  if (old) {
    const main = root.querySelector(".sl-main").getBoundingClientRect().top;
    const top = main + window.scrollY - topGap();
    if (window.scrollY > top || main > window.innerHeight * 0.6) window.scrollTo({ top: Math.max(0, top) });
  }
  if (error) toast(error.message, { error: true });
}
