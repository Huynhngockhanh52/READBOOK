// "+ Dịch sách mới": pick a book of the library (search without accents), PDF or EPUB, then create its translate
// folder with the chapters suggested from the table of contents. Opening a book that already has one just opens it.
import { state } from "../store.js";
import { fold, h, mount, toast } from "../utils.js";
import { tapi } from "./api.js";

const MAX = 40;

export function openNewBook(onCreated, existing = new Set()) {
  const dlg = h("dialog", { class: "tr-new", "aria-labelledby": "tr-new-title" });
  const list = h("div", { class: "tr-new-list" });
  const input = h("input", { type: "search", placeholder: "Tìm tên sách…", autocomplete: "off", "aria-label": "Tìm sách" });
  let busy = false;

  async function create(book, format) {
    if (busy) return;
    busy = true;
    try {
      const detail = await tapi.create(book.stem, format);
      dlg.close();
      onCreated(detail);
    } catch (err) {
      toast(err.message, { error: true });
    } finally {
      busy = false;
    }
  }

  function paint() {
    const q = fold(input.value.trim());
    const books = state.books.filter((b) => !q || fold(`${b.title} ${b.stem}`).includes(q)).slice(0, MAX);
    mount(list, books.length ? books.map((b) => h("div", { class: "tr-new-row" },
      b.cover ? h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy" }) : h("span", { class: "tr-new-nocover" }),
      h("div", { class: "tr-new-name" }, h("strong", {}, b.title), h("span", { class: "muted" }, b.year || "không rõ năm"),
        existing.has(b.stem) ? h("span", { class: "tr-tag" }, "đã có bản dịch") : null),
      h("div", { class: "tr-new-fmt" }, ["pdf", "epub"].filter((f) => b.formats.has(f)).map((f) =>
        h("button", { type: "button", class: "btn small", onClick: () => create(b, f) },
          existing.has(b.stem) ? `Mở (${f.toUpperCase()})` : `Dịch ${f.toUpperCase()}`))))) :
      h("p", { class: "muted" }, "Không có cuốn nào khớp."));
  }

  input.addEventListener("input", paint);
  mount(dlg,
    h("div", { class: "tr-new-head" },
      h("h2", { id: "tr-new-title" }, "Dịch sách mới"),
      h("button", { type: "button", class: "btn ghost small", onClick: () => dlg.close() }, "Đóng")),
    h("p", { class: "muted" }, "Chọn một cuốn trong thư viện. Bảng chương được gợi ý từ mục lục; xem lại ở thẻ Xử lý trước khi chạy. EPUB thường cho text sạch hơn PDF."),
    input, list);
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  paint();
  dlg.showModal();
  input.focus();
}
