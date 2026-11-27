// The books: horizontal cards with a one-line summary (list view) or a wall of covers (grid view).
import { fieldStyle } from "../fieldStyle.js";
import { LEVEL_LABELS, setState, state, STATUS_LABELS, visibleBooks } from "../store.js";
import { markBadges } from "../marks.js";
import { h, icon, ICONS, keepFocus, mount, placeholderColour } from "../utils.js";

export function initResults(root) {
  root.addEventListener("click", (e) => {
    const link = e.target.closest("[data-book]");
    // plain click opens the panel; ctrl/middle click keeps the browser's "open in new tab"
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return;
    e.preventDefault();
    setState({ openBookId: Number(link.dataset.book) });
  });
}

export function renderResults(root) {
  const books = visibleBooks();
  keepFocus(root, () => {
    if (!books.length) {
      mount(root, h("div", { class: "no-results" },
        h("p", {}, "Không có cuốn nào khớp với bộ lọc này."),
        h("button", { class: "btn", onClick: resetFilters }, "Bỏ hết bộ lọc")));
      return;
    }
    mount(root, state.view === "grid"
      ? h("div", { class: "shelf" }, books.map(shelfItem))
      : h("div", { class: "list" }, books.map(card)));
  });
}

function resetFilters() {
  setState({ query: "", format: "all", status: "all", quick: null, tag: null, level: "all" });
  document.getElementById("search").value = "";
}

function accentOf(book) { return fieldStyle(book.top).color; }
function formatsOf(book) { return [...book.formats].sort().reverse(); }   // PDF before EPUB

/** Cover image, or a lettered placeholder in the field colour. Used by the cards and the detail panel. */
export function coverEl(book, cls = "cover") {
  return h("div", { class: cls },
    book.cover
      ? h("img", { src: `/covers/${book.cover}`, alt: "", loading: "lazy", decoding: "async" })
      : h("div", { class: "placeholder", style: `background:${placeholderColour(book.top?.name ?? book.title)}` },
          h("span", {}, book.title), h("small", {}, book.year || "")),
    book.status === "dang_doc" ? h("span", { class: "ribbon", title: "Đang đọc" }) : null,
    book.status === "da_doc" ? h("span", { class: "read-mark", title: "Đã đọc" }, icon(ICONS.check, 13)) : null,
  );
}

function badges(book) {
  return [
    h("span", { class: "code" }, fieldStyle(book.top).code),
    formatsOf(book).map((f) => h("span", { class: `badge ${f}` }, f.toUpperCase())),
    book.marker ? h("span", { class: "badge mark" }, book.marker) : null,
    book.level ? h("span", { class: `lvl ${book.level}` }, LEVEL_LABELS[book.level]) : null,
  ];
}

function card(book) {
  const path = book.trail.slice(1).map((f) => f.name).join(" › ");
  return h("a", {
    class: "card", href: `#sach-${book.id}`, "data-book": book.id, "data-key": `book-${book.id}`,
    style: `--accent:${accentOf(book)}`,
  },
    coverEl(book, "thumb"),
    h("div", { class: "card-body" },
      h("div", { class: "card-meta" }, badges(book), book.year ? h("span", { class: "yr-inline" }, book.year) : null,
        path ? h("span", { class: "path" }, path) : null,
        book.fields_auto ? h("span", { class: "auto" }, "chưa duyệt") : null),
      h("h3", { class: "card-title" }, book.title),
      book.summary
        ? h("p", { class: "excerpt" }, book.summary)
        : h("p", { class: "excerpt none" }, "Chưa có tóm tắt."),
      book.tags.length ? h("div", { class: "card-tags" }, book.tags.slice(0, 5).map((t) => h("span", {}, t))) : null),
    h("div", { class: "card-side" },
      h("span", { class: "year" }, book.year || "—"),
      book.status && book.status !== "chua_doc" ? h("span", { class: `status ${book.status}` }, STATUS_LABELS[book.status]) : null,
      markBadges(book)),
  );
}

function shelfItem(book) {
  return h("a", {
    class: "shelf-item", href: `#sach-${book.id}`, "data-book": book.id, "data-key": `book-${book.id}`,
    style: `--accent:${accentOf(book)}`, "aria-label": `${book.title}${book.year ? `, ${book.year}` : ""}`,
  },
    coverEl(book),
    h("span", { class: "shelf-title" }, book.title),
    h("span", { class: "shelf-meta" }, h("span", { class: "code" }, fieldStyle(book.top).code),
      book.year ? h("span", { class: "yr" }, book.year) : null,
      formatsOf(book).map((f) => h("span", { class: `badge ${f}` }, f.toUpperCase())), markBadges(book)),
  );
}
