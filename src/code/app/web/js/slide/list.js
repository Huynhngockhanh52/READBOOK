// Slide, list page: the shared run queue on top, then one card per book with 3 progress bars — chapters approved
// (the input of the slides), chapters with a PowerPoint, chapters with a PDF to view on the web.
// A class account (Account) sees only the books granted to it, without queue or bars.
import { hero } from "../shell/hero.js";
import { inField, inStage, listTree, stageSelect } from "../parts/listTree.js";
import { isClass, state } from "../store.js";
import { watchQueue } from "../queue.js";
import { fold, h, mount, toast } from "../utils.js";
import { sapi } from "./api.js";

const BARS = [["done", "Duyệt"], ["pptx", "PPTX"], ["pdf", "PDF"]];
let filter = "";
const sst = { field: null, open: new Set(), stage: "" };
let stageBox = null;

function bar(name, label, n, total) {
  const pct = total ? Math.round((100 * n) / total) : 0;
  return h("div", { class: "tr-bar", title: `${label}: ${n}/${total} chương` },
    h("span", { class: "tr-bar-name" }, label),
    h("span", { class: "tr-bar-track" }, h("span", { class: `tr-bar-fill sl-bar-${name}`, style: `width:${pct}%` })),
    h("span", { class: "tr-bar-n" }, `${n}/${total}`));
}

function card(b, open) {
  if (b.error) {
    return h("div", { class: "tr-card broken" }, h("strong", {}, `${b.year}/${b.title}`), h("p", { class: "tr-warn" }, b.error));
  }
  const lib = state.books.find((x) => x.stem === b.stem);
  if (isClass()) {
    return h("button", { type: "button", class: "tr-card", onClick: () => open(b.year, b.title, "view") },
      lib?.cover ? h("img", { class: "tr-cover", src: `/covers/${lib.cover}`, alt: "", loading: "lazy" }) : h("span", { class: "tr-cover none" }),
      h("div", { class: "tr-card-body" },
        h("div", { class: "tr-card-title" }, b.title),
        h("div", { class: "tr-card-meta" }, `${b.year} · ${b.chapters} chương được xem`,
          h("span", { class: "sl-ready" }, ` · ${b.ready} chương có slide`))));
  }
  const ready = b.counts.pdf;
  return h("button", { type: "button", class: "tr-card", onClick: () => open(b.year, b.title, ready ? "view" : "process") },
    lib?.cover ? h("img", { class: "tr-cover", src: `/covers/${lib.cover}`, alt: "", loading: "lazy" }) : h("span", { class: "tr-cover none" }),
    h("div", { class: "tr-card-body" },
      h("div", { class: "tr-card-title" }, b.title),
      h("div", { class: "tr-card-meta" }, `${b.year} · ${b.chapters} chương`,
        ready ? h("span", { class: "sl-ready" }, ` · ${ready} chương xem được`) : null),
      h("div", { class: "tr-bars" }, BARS.map(([s, label]) => bar(s, label, b.counts[s], b.chapters)))));
}

/** The list page in `el`; `open(year, title, tab)` opens one book. */
export async function renderList(el, open) {
  let books = [];
  const grid = h("div", { class: "tr-grid" });
  const paintGrid = () => {
    const q = fold(filter.trim());
    const shown = books.filter((b) => (!q || fold(`${b.title} ${b.stem || ""}`).includes(q)) && inField(b, sst.field) && inStage("slide", b, sst.stage));
    if (stageBox) mount(stageBox, stageSelect("slide", sst, books, paintGrid));
    mount(side, listTree(books, sst, paintGrid));
    mount(grid, shown.length ? shown.map((b) => card(b, open)) :
      h("p", { class: "muted" }, books.length ? "Không có cuốn nào khớp." :
        isClass() ? "Tài khoản này chưa được cấp chương nào để xem slide." : "Chưa có cuốn nào. Thêm sách và dịch ở trang Translate trước."));
  };
  const reload = async () => {
    try { books = await sapi.books(); } catch (err) { toast(err.message, { error: true }); }
    paintGrid();
  };
  const search = h("input", { type: "search", class: "tr-filter", placeholder: "Lọc theo tên…", value: filter, "aria-label": "Lọc sách" });
  stageBox = isClass() ? null : h("span", { class: "tr-stage-box" });
  search.addEventListener("input", () => { filter = search.value; paintGrid(); });
  const queue = isClass() ? null : h("section", { class: "tr-queue", "aria-label": "Hàng đợi" });
  const lead = isClass() ? "Slide bài giảng của các chương được giao. Bấm một cuốn để xem slide và lời giảng."
    : "Slide được tạo từ các chương đã duyệt ở Translate. Xem PDF ở đây, tải PPTX về để trình chiếu.";
  const side = h("aside", { class: "pt-card ml-tree" });
  mount(el,
    hero({ icon: "slide", title: "Slide bài giảng", lead: `${lead} Chọn chuyên đề ở cột trái hoặc tìm theo tên.` }),
    h("div", { class: "pt-card lib-bar" }, search, stageBox),
    h("div", { class: "ml" }, side, grid), queue);
  if (queue) watchQueue(queue, reload);
  await reload();
}
