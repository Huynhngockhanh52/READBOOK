// Translate, list page: the run queue on top, then one card per book being translated with its 5 progress bars.
// refreshList() reads data/ again (a book folder made by hand appears) and redraws the cards only when they changed.
// A class account (Account) sees only the books granted to it: no queue, no new book, no progress bars.
import { hero } from "../shell/hero.js";
import { inField, inStage, listTree, stageSelect } from "../parts/listTree.js";
import { isClass, state } from "../store.js";
import { ICONS, fold, h, icon, mount, toast } from "../utils.js";
import { STEP_NAMES, tapi } from "./api.js";
import { reloadTranslate } from "./index.js";
import { openNewBook } from "./newBook.js";
import { watchQueue } from "../queue.js";

let filter = "";
const tst = { field: null, open: new Set(), stage: "" };
let stageBox = null;
let shown = null;              // {el, reload} of the list on the page

/** Read the list again if `el` shows it; quiet on errors (the cards stay as they were). */
export async function refreshList(el) {
  if (shown?.el === el && el.isConnected) await shown.reload(true);
}

const libraryBook = (stem) => state.books.find((b) => b.stem === stem);

function bar(name, n, total) {
  const pct = total ? Math.round((100 * n) / total) : 0;
  return h("div", { class: "tr-bar", title: `${STEP_NAMES[name]}: ${n}/${total} chương` },
    h("span", { class: "tr-bar-name" }, STEP_NAMES[name]),
    h("span", { class: "tr-bar-track" }, h("span", { class: `tr-bar-fill ${name}`, style: `width:${pct}%` })),
    h("span", { class: "tr-bar-n" }, `${n}/${total}`));
}

function card(b, open) {
  if (b.error) {
    return h("div", { class: "tr-card broken" }, h("strong", {}, `${b.year}/${b.title}`), h("p", { class: "tr-warn" }, b.error));
  }
  const lib = libraryBook(b.stem);
  const cover = lib?.cover ? h("img", { class: "tr-cover", src: `/covers/${lib.cover}`, alt: "", loading: "lazy" }) : h("span", { class: "tr-cover none" });
  if (isClass()) {
    return h("button", { type: "button", class: "tr-card", onClick: () => open(b.year, b.title) }, cover,
      h("div", { class: "tr-card-body" },
        h("div", { class: "tr-card-title" }, b.title),
        h("div", { class: "tr-card-meta" }, `${b.year} · ${b.chapters} chương được xem · ${b.ready} chương đã có bản đọc`)));
  }
  return h("button", { type: "button", class: "tr-card", onClick: () => open(b.year, b.title) }, cover,
    h("div", { class: "tr-card-body" },
      h("div", { class: "tr-card-title" }, b.title),
      h("div", { class: "tr-card-meta" }, `${b.year} · ${b.kind.toUpperCase()} · ${b.chapters} chương`,
        b.source_ok ? null : h("span", { class: "tr-warn" }, " · Không thấy file sách")),
      h("div", { class: "tr-bars" }, Object.keys(STEP_NAMES).map((s) => bar(s, b.counts[s], b.chapters)))));
}

/** The list page in `el`; `open(year, title)` opens one book. */
export async function renderList(el, open) {
  let books = [];
  const grid = h("div", { class: "tr-grid" });
  const paintGrid = () => {
    const q = fold(filter.trim());
    const shown = books.filter((b) => (!q || fold(`${b.title} ${b.stem || ""}`).includes(q)) && inField(b, tst.field) && inStage("translate", b, tst.stage));
    if (stageBox) mount(stageBox, stageSelect("translate", tst, books, paintGrid));
    mount(side, listTree(books, tst, paintGrid));
    mount(grid, shown.length ? shown.map((b) => card(b, open)) :
      h("p", { class: "muted" }, books.length ? "Không có cuốn nào khớp." :
        isClass() ? "Tài khoản này chưa được cấp chương nào để đọc." : "Chưa có cuốn nào. Bấm + Dịch sách mới để bắt đầu."));
  };
  let json = null;
  const reload = async (quiet = false) => {
    try {
      books = await tapi.books();
    } catch (err) {
      if (!quiet) toast(err.message, { error: true });
      if (quiet) return;
    }
    const now = JSON.stringify(books);
    if (quiet && now === json) return;                // nothing new
    json = now;
    paintGrid();
  };
  shown = { el, reload };
  const search = h("input", { type: "search", class: "tr-filter", placeholder: "Lọc theo tên…", value: filter, "aria-label": "Lọc cuốn dịch" });
  stageBox = isClass() ? null : h("span", { class: "tr-stage-box" });
  search.addEventListener("input", () => { filter = search.value; paintGrid(); });
  const reader = isClass();
  const queue = reader ? null : h("section", { class: "tr-queue", "aria-label": "Hàng đợi" });
  const side = h("aside", { class: "pt-card ml-tree" });
  mount(el,
    hero({ icon: "lang", title: reader ? "Bản dịch để đọc" : "Bản dịch", lead: reader ? "Các cuốn được giao để đọc. Bấm một cuốn để đọc tiếng Việt hoặc song ngữ."
      : "Các cuốn đang dịch. Chọn chuyên đề ở cột trái hoặc tìm theo tên; bấm một cuốn để đọc hoặc chạy tiếp." }),
    h("div", { class: "pt-card lib-bar" }, search, stageBox,
        h("button", { type: "button", class: "btn ghost tr-reload", title: reader ? "Đọc lại danh sách" : "Đọc lại thư mục data/ (sách, file bạn thêm hay sửa bằng tay)",
          onClick: () => reloadTranslate(true) }, icon(ICONS.refresh, 15), "Tải lại"),
        reader ? null : h("button", { type: "button", class: "btn primary", id: "tl-add", onClick: () =>
          openNewBook((d) => open(d.year, d.title, "process"), new Set(books.map((b) => b.stem))) }, "+ Dịch sách mới")),
    h("div", { class: "ml" }, side, grid), queue);
  if (queue) watchQueue(queue, reload);
  await reload();
}
