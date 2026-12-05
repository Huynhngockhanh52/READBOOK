// "Phát hành" of a book (migrate_011): Đã xuất bản / Bản nháp / Bài báo, and for a draft its source, how far it goes,
// the date of the copy and a note. Used by the book window (admin) and the pill of the book table.
import { h } from "../utils.js";
import { pubGuess } from "../admin/stats.js";

export const PUB_LABELS = { pub: "Đã xuất bản", draft: "Bản nháp", paper: "Bài báo" };
const SOURCES = ["MEAP (Manning)", "Early Release (O'Reilly)", "Early Access (Packt)", "Leanpub", "Khác"];

export const pubPill = (b) => { const p = pubGuess(b); return h("span", { class: `pub-pill ${p}` }, PUB_LABELS[p]); };

/** save(changes, message) stores {pub, pub_info} through PATCH /api/books/{id}. */
export function pubBlock(book, save) {
  const pub = pubGuess(book), info = book.pub_info || {};
  const field = (key, label, input) => h("label", { class: "pub-row" }, h("span", {}, label), input);
  const keep = (key) => (e) => save({ pub_info: { ...info, [key]: e.target.value } }, "Đã lưu chi tiết phát hành");
  return h("div", { class: "pub-block" },
    h("div", { class: "seg pub-seg", role: "group", "aria-label": "Phát hành" }, Object.entries(PUB_LABELS).map(([k, l]) =>
      h("button", { type: "button", "data-pub": k, "aria-pressed": String(pub === k), onClick: () => save({ pub: k }, `Phát hành: ${l}`) }, l))),
    !book.pub ? h("p", { class: "hint pub-guess" }, "Đang gợi ý từ tên file; bấm để xác nhận.") : null,
    pub === "draft" ? [
      field("source", "Nguồn", h("select", { onChange: keep("source") }, h("option", { value: "" }, "Chọn…"), SOURCES.map((s) => h("option", { value: s, selected: info.source === s }, s)))),
      field("upto", "Đã có tới", h("input", { type: "text", value: info.upto || "", placeholder: "ví dụ: chương 7", onChange: keep("upto") })),
      field("date", "Bản tải ngày", h("input", { type: "date", value: info.date || "", onChange: keep("date") })),
      field("note", "Ghi chú", h("input", { type: "text", value: info.note || "", placeholder: "ví dụ: chờ bản có chương 8", onChange: keep("note") })),
    ] : null);
}
