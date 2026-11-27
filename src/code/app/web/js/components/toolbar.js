// Filter bar above the results: format, reading status, quick filters, active tag, sort, list/grid view.
import { isAdmin, LEVEL_LABELS, setState, SOURCE_LABELS, sourceOf, state, visibleBooks } from "../store.js";
import { MARK_KEYS, MARKS } from "../marks.js";
import { h, icon, ICONS, mount } from "../utils.js";

const FORMATS = [["all", "Tất cả"], ["pdf", "PDF"], ["epub", "EPUB"], ["both", "Cả hai"]];
const QUICK = [["no_summary", "Chưa có tóm tắt"], ["auto_fields", "Lĩnh vực chưa duyệt"]];

export function initToolbar(root) {
  mount(root,
    h("span", { class: "result-count", id: "result-count", "aria-live": "polite" }),
    h("div", { class: "seg", role: "group", "aria-label": "Định dạng" },
      FORMATS.map(([value, label]) => h("button", { "data-format": value, onClick: () => setState({ format: value }) }, label))),
    h("label", { class: "select" },
      h("span", { class: "sr-only" }, "Cấp độ"),
      h("select", { id: "level-filter", onChange: (e) => setState({ level: e.target.value }) },
        h("option", { value: "all" }, "Mọi cấp độ"),
        Object.entries(LEVEL_LABELS).map(([v, label]) => h("option", { value: v }, label)),
        h("option", { value: "none" }, "Chưa phân cấp"))),
    h("label", { class: "select admin-only" },
      h("span", { class: "sr-only" }, "Trạng thái đọc"),
      h("select", { id: "status-filter", onChange: (e) => setState({ status: e.target.value }) },
        h("option", { value: "all" }, "Mọi trạng thái"),
        h("option", { value: "chua_doc" }, "Chưa đọc"),
        h("option", { value: "dang_doc" }, "Đang đọc"),
        h("option", { value: "da_doc" }, "Đã đọc"))),
    h("label", { class: "select admin-only" },
      h("span", { class: "sr-only" }, "Đánh dấu"),
      h("select", { id: "mark-filter", onChange: (e) => setState({ mark: e.target.value }) })),
    h("label", { class: "select admin-only" },
      h("span", { class: "sr-only" }, "Nguồn thông tin"),
      h("select", { id: "edited-filter", onChange: (e) => setState({ edited: e.target.value }) })),
    QUICK.map(([value, label]) => h("button", {
      class: "pill", "data-quick": value, onClick: () => setState({ quick: state.quick === value ? null : value }),
    }, label)),
    h("span", { id: "tag-filter" }),
    h("span", { class: "spacer" }),
    h("label", { class: "select" },
      h("span", { class: "sr-only" }, "Sắp xếp"),
      h("select", { id: "sort", onChange: (e) => setState({ sort: e.target.value }) },
        h("option", { value: "title" }, "Tên A–Z"),
        h("option", { value: "newest" }, "Năm mới nhất"),
        h("option", { value: "oldest" }, "Năm cũ nhất"),
        h("option", { value: "added" }, "Mới thêm vào"))),
    h("div", { class: "seg icons", role: "group", "aria-label": "Cách hiển thị" },
      h("button", { "data-view": "list", title: "Danh sách", "aria-label": "Danh sách", onClick: () => setState({ view: "list" }) }, icon(ICONS.list, 16)),
      h("button", { "data-view": "grid", title: "Lưới bìa", "aria-label": "Lưới bìa", onClick: () => setState({ view: "grid" }) }, icon(ICONS.grid, 16))),
  );
}

export function renderToolbar(root) {
  root.querySelector("#result-count").textContent = `${visibleBooks().length} cuốn`;
  root.querySelectorAll("[data-format]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.format === state.format)));
  root.querySelectorAll("[data-quick]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.quick === state.quick)));
  root.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === state.view)));
  root.querySelector("#status-filter").value = state.status;
  const count = (fn) => state.books.filter(fn).length;
  mount(root.querySelector("#mark-filter"),
    h("option", { value: "all" }, "Mọi đánh dấu"),
    MARK_KEYS.map((k) => h("option", { value: k }, `${MARKS[k].label} (${count((b) => (b.marks || []).includes(k))})`)),
    h("option", { value: "none" }, `Chưa đánh dấu (${count((b) => !(b.marks || []).length)})`));
  root.querySelector("#mark-filter").value = state.mark;
  mount(root.querySelector("#edited-filter"),
    h("option", { value: "all" }, "Mọi nguồn"),
    Object.entries(SOURCE_LABELS).map(([k, label]) => h("option", { value: k }, `${label} (${count((b) => sourceOf(b) === k)})`)));
  root.querySelector("#edited-filter").value = state.edited;
  root.querySelector("#level-filter").value = state.level;
  root.querySelector("#sort").value = state.sort;
  mount(root.querySelector("#tag-filter"), state.tag
    ? h("button", { class: "pill", "aria-pressed": "true", onClick: () => setState({ tag: null }), "aria-label": `Bỏ lọc tag ${state.tag}` },
        `#${state.tag}`, icon(ICONS.close, 12))
    : null);
}
