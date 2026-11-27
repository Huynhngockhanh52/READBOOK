// "Chia chương": the chapter table of book.toml, editable, with a "Xem sách" pane beside it to build the table by
// hand when the book has no usable table of contents:
//   PDF  - the book itself (the browser's PDF viewer), jump to a page, "a new chapter starts on this page",
//          and "Chia đều" (one chapter every N pages);
//   EPUB - the spine (documents in reading order) with their titles and first words, "a chapter starts here".
// Saving a changed range of a chapter already split warns that step 1 must run again with "Làm lại".
import { h, mount, storage, toast } from "../utils.js";
import { tapi } from "./api.js";

const toRange = (ch, kind) => {
  const r = kind === "pdf" ? ch.pages : ch.spine;
  if (r == null) return ["", ""];
  return Array.isArray(r) ? [String(r[0]), String(r[1])] : [String(r), String(r)];
};

const rowsFrom = (chapters, kind) => chapters.map((c) => ({ key: c.key, title: c.title || "", range: toRange(c, kind) }));

function toChapter(row, kind) {
  const [a, b] = row.range.map((v) => String(v).trim());
  const out = { key: row.key.trim(), title: row.title.trim() };
  if (a || b) {
    const start = Number(a || b), end = Number(b || a);
    out[kind === "pdf" ? "pages" : "spine"] = kind === "epub" && start === end ? start : [start, end];
  }
  return out;
}

/** Next free numeric key: "01", "02", ... */
function nextKey(rows) {
  const used = new Set(rows.map((r) => r.key));
  for (let i = 1; ; i++) {
    const k = String(i).padStart(2, "0");
    if (!used.has(k)) return k;
  }
}

/** Editor for `detail` (GET /api/translate/books/{year}/{title}); `onSaved(detail)` after a save. */
export function renderChapterEditor(el, detail, onSaved) {
  const kind = detail.kind;
  const unit = kind === "pdf" ? "trang" : "spine";
  let rows = rowsFrom(detail.chapters, kind);
  let viewing = !detail.chapters.length || storage.get("trViewer", true);
  let outline = null;            // {kind, pages} | {kind, spine: [...]}
  let page = 1;
  const viewer = h("aside", { class: "tr-viewer", "aria-label": "Xem sách" });
  const total = () => (outline ? (kind === "pdf" ? outline.pages : outline.spine.length) : null);

  /** A chapter starts at `n` (page or spine): split the row that holds n, or add a row. */
  function startAt(n) {
    n = Number(n);
    if (!n) return;
    const holder = rows.findIndex((r) => {
      const a = Number(r.range[0]), b = Number(r.range[1] || r.range[0]);
      return a && a <= n && (!b || n <= b);
    });
    if (holder >= 0 && Number(rows[holder].range[0]) === n) { toast(`Đã có chương bắt đầu ở ${unit} ${n}.`); return; }
    if (holder >= 0) {
      const end = rows[holder].range[1];
      rows[holder].range[1] = String(n - 1);
      rows.splice(holder + 1, 0, { key: nextKey(rows), title: "", range: [String(n), end || String(total() || n)] });
    } else {
      const after = rows.filter((r) => Number(r.range[0]) && Number(r.range[0]) < n).length;
      const next = rows.slice(after).find((r) => Number(r.range[0]));
      rows.splice(after, 0, { key: nextKey(rows), title: "", range: [String(n), String(next ? Number(next.range[0]) - 1 : total() || n)] });
    }
    paint();
  }

  function splitEvenly(from, to, size) {
    from = Number(from); to = Number(to); size = Number(size);
    if (!(from >= 1 && to >= from && size >= 1)) { toast("Nhập trang đầu, trang cuối và số trang mỗi chương.", { error: true }); return; }
    if (rows.length && !confirm(`Thay bảng hiện tại bằng các chương ${size} trang từ trang ${from} đến ${to}?`)) return;
    rows = [];
    for (let a = from, i = 1; a <= to; a += size, i++) {
      rows.push({ key: String(i).padStart(2, "0"), title: `Phần ${i}`, range: [String(a), String(Math.min(to, a + size - 1))] });
    }
    paint();
  }

  // ---------- the book pane ----------
  function pdfPane() {
    const pages = outline.pages;
    const pageInput = h("input", { type: "number", min: 1, max: pages, value: page, "aria-label": "Trang đang xem" });
    const go = (n) => { page = Math.min(pages, Math.max(1, Number(n) || 1)); paintViewer(); };
    pageInput.addEventListener("change", () => go(pageInput.value));
    const from = h("input", { type: "number", min: 1, max: pages, value: 1, "aria-label": "Chia đều từ trang" });
    const to = h("input", { type: "number", min: 1, max: pages, value: pages, "aria-label": "Chia đều đến trang" });
    const size = h("input", { type: "number", min: 1, value: 25, "aria-label": "Số trang mỗi chương" });
    return [
      h("div", { class: "tr-view-bar" },
        h("button", { type: "button", class: "btn small", onClick: () => go(page - 1), "aria-label": "Trang trước" }, "‹"),
        h("label", { class: "tr-opt" }, "Trang", pageInput, h("span", { class: "muted" }, `/ ${pages}`)),
        h("button", { type: "button", class: "btn small", onClick: () => go(page + 1), "aria-label": "Trang sau" }, "›"),
        h("button", { type: "button", class: "btn small primary", onClick: () => startAt(page) }, "Chương mới bắt đầu ở trang này")),
      // the PDF viewer of the browser; #page= jumps to the page (counted from 1, like the chapter ranges)
      h("iframe", { class: "tr-pdf", title: "Sách gốc", src: `${tapi.sourceUrl(detail.year, detail.title)}#page=${page}&view=FitH` }),
      h("details", { class: "tr-more" }, h("summary", {}, "Chia đều (sách không có mục lục)"),
        h("div", { class: "tr-run-row" },
          h("label", { class: "tr-opt" }, "Từ trang", from), h("label", { class: "tr-opt" }, "đến", to),
          h("label", { class: "tr-opt" }, "mỗi chương", size, "trang"),
          h("button", { type: "button", class: "btn small", onClick: () => splitEvenly(from.value, to.value, size.value) }, "Tạo bảng"))),
    ];
  }

  function epubPane() {
    const starts = new Set(rows.map((r) => Number(r.range[0])).filter(Boolean));
    return [
      h("p", { class: "muted tr-view-note" }, "Spine là các tài liệu của EPUB theo thứ tự đọc. Bấm “Bắt đầu chương” ở mục mở đầu mỗi chương; các mục sau nó (tới chương kế) thuộc chương đó."),
      h("div", { class: "tr-spine" }, outline.spine.map((s) => h("div", { class: `tr-spine-row${starts.has(s.index) ? " start" : ""}` },
        h("span", { class: "tr-spine-n" }, s.index),
        h("div", { class: "tr-spine-text" },
          h("strong", {}, s.title || s.href.split("/").pop()),
          h("span", { class: "muted" }, ` ${s.words} chữ`),
          s.snippet ? h("div", { class: "tr-spine-snip" }, s.snippet) : null),
        starts.has(s.index) ? h("span", { class: "tr-tag" }, "đầu chương") :
          h("button", { type: "button", class: "btn ghost small", onClick: () => startAt(s.index) }, "Bắt đầu chương")))),
    ];
  }

  async function paintViewer() {
    if (!viewing) return;
    if (!detail.source_ok) { mount(viewer, h("p", { class: "tr-warn" }, "Không thấy file sách gốc nên không xem được.")); return; }
    if (!outline) {
      mount(viewer, h("p", { class: "muted" }, "Đang mở sách…"));
      try { outline = await tapi.outline(detail.year, detail.title); } catch (err) { mount(viewer, h("p", { class: "tr-warn" }, err.message)); return; }
    }
    mount(viewer, kind === "pdf" ? pdfPane() : epubPane());
  }

  // ---------- the table ----------
  const field = (row, name, i, label) => {
    const value = name === "from" ? row.range[0] : name === "to" ? row.range[1] : row[name];
    const input = h("input", { value, "aria-label": label, inputmode: name === "from" || name === "to" ? "numeric" : null,
      class: `tr-ed-${name}` });
    input.addEventListener("input", () => {
      if (name === "from") row.range[0] = input.value;
      else if (name === "to") row.range[1] = input.value;
      else row[name] = input.value;
    });
    return h("td", {}, input);
  };

  function paint() {
    mount(el,
      h("div", { class: "tr-ed-head" },
        h("strong", {}, "Chia chương"),
        h("span", { class: "muted" }, `${rows.length} chương, ${kind === "pdf" ? "khoảng trang tính từ 1 theo trình đọc PDF" : "vị trí spine trong EPUB"}`),
        h("button", { type: "button", class: "btn ghost small", "aria-pressed": String(viewing),
          onClick: () => { viewing = !viewing; storage.set("trViewer", viewing); paint(); } }, viewing ? "Ẩn sách" : "Xem sách")),
      h("div", { class: `tr-ed-wrap${viewing ? " viewing" : ""}` },
        h("div", { class: "tr-ed-left" },
          rows.length ? h("table", { class: "tr-ed" },
            h("thead", {}, h("tr", {}, h("th", {}, "Khoá"), h("th", {}, "Tên chương"), h("th", {}, `Từ ${unit}`), h("th", {}, `Đến ${unit}`), h("th", {}))),
            h("tbody", {}, rows.map((row, i) => h("tr", {},
              field(row, "key", i, `Khoá chương ${i + 1}`), field(row, "title", i, `Tên chương ${i + 1}`),
              field(row, "from", i, `Từ ${unit}, chương ${i + 1}`), field(row, "to", i, `Đến ${unit}, chương ${i + 1}`),
              h("td", { class: "tr-ed-act" },
                kind === "pdf" && viewing && Number(row.range[0]) ? h("button", { type: "button", class: "btn ghost small", title: "Xem trang đầu chương",
                  onClick: () => { page = Number(row.range[0]); paintViewer(); } }, "Xem") : null,
                h("button", { type: "button", class: "btn ghost small", title: "Lên", disabled: i === 0,
                  onClick: () => { [rows[i - 1], rows[i]] = [rows[i], rows[i - 1]]; paint(); } }, "↑"),
                h("button", { type: "button", class: "btn ghost small", title: "Xoá chương này khỏi bảng (file đã có vẫn giữ)",
                  onClick: () => { rows.splice(i, 1); paint(); } }, "Xoá")))))) :
            h("p", { class: "tr-ed-empty" }, viewing
              ? (kind === "pdf" ? "Chưa có chương nào. Lật sách bên phải tới trang mở đầu mỗi chương rồi bấm “Chương mới bắt đầu ở trang này”, hoặc dùng “Chia đều”."
                : "Chưa có chương nào. Bấm “Bắt đầu chương” ở các mục spine bên phải.")
              : "Chưa có chương nào. Bấm “Xem sách” để mở sách và tạo bảng chương."),
          h("div", { class: "tr-ed-foot" },
            h("button", { type: "button", class: "btn small", onClick: () => { rows.push({ key: nextKey(rows), title: "", range: ["", ""] }); paint(); } }, "Thêm chương"),
            h("button", { type: "button", class: "btn small", onClick: suggest }, "Gợi ý lại từ mục lục"),
            h("button", { type: "button", class: "btn small primary", onClick: save }, "Lưu"))),
        viewing ? viewer : null));
    paintViewer();
  }

  async function suggest() {
    try {
      const chapters = await tapi.suggest(detail.year, detail.title);
      if (!chapters.length) { toast("Sách không có mục lục để gợi ý. Hãy tự tạo bảng chương bằng khung Xem sách.", { error: true }); return; }
      if (rows.length && !confirm(`Thay bảng hiện tại bằng ${chapters.length} chương gợi ý? (Chưa lưu cho tới khi bấm Lưu.)`)) return;
      rows = rowsFrom(chapters, kind);
      paint();
    } catch (err) {
      toast(err.message, { error: true });
    }
  }

  async function save() {
    try {
      const res = await tapi.saveChapters(detail.year, detail.title, rows.map((r) => toChapter(r, kind)));
      if (res.warnings.length) {
        toast(`Đã lưu. Chương ${res.warnings.join(", ")} đã tách theo khoảng cũ: chạy lại bước 1 với "Làm lại chương đã xong".`, { error: true });
      } else {
        toast("Đã lưu bảng chương.");
      }
      onSaved(res.detail);
    } catch (err) {
      toast(err.message, { error: true });
    }
  }

  paint();
}
