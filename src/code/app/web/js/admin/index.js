// Management (admin). One area at a time under its title card:
//   over   Thống kê › Tổng quan (overview.js)
//   books  Sách: the tool cards (rescan, new books, summaries), their log, Quản lý sách (books.js)
//   fields Phân loại › Cây lĩnh vực (fields.js)          toc  Nội dung › Mục lục (toc.js)
//   paths  Lộ trình: Tạo lộ trình học (tool), Không gian lộ trình (workspace.js, unchanged), its custom paths
import { renderToc } from "./toc.js";
import { storage } from "../utils.js";
import { h, keepFocus, mount } from "../utils.js";
import { registerPage } from "../shell/app.js";
import { hero, statChip } from "../shell/hero.js";
import { renderBooks, repaintBooks } from "./books.js";
import { renderFields } from "./fields.js";
import { consoleBody, llmRow, refresh, scrollLog, toolCards } from "./jobs.js";
import { renderOverview } from "./overview.js";
import { ctx, ui } from "./shared.js";
import { paintWorkspace, workspace } from "./workspace.js";

export function initAdmin(el, { onLibraryChanged }) {
  ctx.root = el;
  ctx.reload = onLibraryChanged;
  ctx.repaint = () => draw(ui.area);
}

function toolsBlock(which) {
  return [h("div", { class: "adm-tools-row" }, llmRow()),
    h("div", { class: `adm-tools adm-tools-${which.length}`, id: "adm-tools", "data-which": which.join(",") }, toolCards(which)),
    h("section", { class: "adm-console", id: "adm-console", "aria-live": "polite" }, consoleBody())];
}

function draw(area) {
  const el = ctx.root;
  if (!el) return;
  const c = ui.overview?.counts;
  if (area === "over") { renderOverview(el); return; }
  if (area === "fields") { renderFields(el); return; }
  if (area === "toc") { renderToc(el); return; }
  if (area === "paths") {
    keepFocus(el, () => mount(el,
      hero({ icon: "road", title: "Lộ trình học", lead: "Tạo lộ trình cho từng nhánh bằng AI, sửa bằng kéo thả trong Không gian lộ trình, hoặc tự dựng lộ trình riêng. Lộ trình bạn đã sửa không bị ghi đè.",
        stats: ui.overview ? [statChip((ui.overview.branches || []).filter((b) => b.links).length, "nhánh có lộ trình", "road"), statChip((ui.overview.branches || []).filter((b) => b.by === "ban").length, "nhánh bạn đã sửa", "pen")] : [] }),
      h("div", { class: "pt-stack" },
        h("section", { class: "pt-card adm-block" }, h("div", { class: "pt-card-h" }, h("b", {}, "Tạo lộ trình học"), h("span", { class: "muted" }, "AI nối các cuốn đã có cấp độ trong từng nhánh")), h("div", { class: "adm-pad" }, toolsBlock(["path"]))),
        h("section", { class: "pt-card adm-block", id: "r-ws" }, h("div", { class: "pt-card-h" }, h("b", {}, "Không gian lộ trình"), h("span", { class: "muted" }, "Kéo thả sách giữa các cột, tạo cột, nối mũi tên; lộ trình riêng ở cột trái")),
          h("div", { class: "adm-pad", id: "adm-ws" }, workspace())))));
    scrollLog();
    return;
  }
  keepFocus(el, () => mount(el,
    hero({ icon: "book", title: "Quản lý sách", lead: "Chạy công cụ cho thư viện, rồi lọc theo chuyên đề, tag, đánh dấu và sửa ngay trên dòng. Bấm tên sách để mở cửa sổ chi tiết.",
      stats: c ? [statChip(c.books, "cuốn", "book"), statChip(c.summarized, "có tóm tắt", "sum"), statChip(c.edited, "bạn đã sửa tay", "pen"), statChip(ui.overview.adds.length, "file chờ trong BOOKS\\adds", "inbox")] : [] }),
    h("section", { class: "pt-card adm-block" }, h("div", { class: "pt-card-h" }, h("b", {}, "Công cụ"), h("span", { class: "muted" }, "Chạy trên máy chủ, mỗi lúc một việc; nhật ký ngay bên dưới")), h("div", { class: "adm-pad" }, toolsBlock(["scan", "ingest", "sum"]))),
    h("div", { id: "adm-books" })));
  renderBooks(el.querySelector("#adm-books"));
  scrollLog();
}

export function renderAdmin(el, area = ui.area) {
  ctx.root = el;
  ui.area = area;
  storage.set("adminArea", area);
  if (!ui.overview && !ui.loading) refresh();
  draw(area);
}

/** The library changed (a level, a mark, an arrow, a path): redraw what depends on it, in place. */
export function adminOnState(area) {
  if (area === "books") repaintBooks(ctx.root?.querySelector("#adm-books"));
  else if (area === "paths") paintWorkspace();
  else if (area === "over") renderOverview(ctx.root);
}

export function registerAdmin() {
  registerPage("admin", {
    el: () => document.getElementById("admin-page"),
    render: (el, area) => renderAdmin(el, area),
    onState: (s, patch, area) => { if (!(Object.keys(patch).length === 1 && "openBookId" in patch)) adminOnState(area); },
  });
}
