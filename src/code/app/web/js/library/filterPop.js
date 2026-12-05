// The one filter of the library (Xem and Lộ trình đọc): the field tree, marks, level, reading status, format.
import { MARK_KEYS, MARKS, markIcon } from "../marks.js";
import { isAdmin, LEVEL_LABELS, setState, state, STATUS_LABELS, tree, visibleBooks } from "../store.js";
import { fieldTree } from "../parts/fieldTree.js";
import { popover } from "../parts/popover.js";
import { go } from "../shell/app.js";
import { ico } from "../shell/icons.js";
import { h, mount } from "../utils.js";

const open = new Set();
let query = "";

export function openFilter(anchor) {
  return popover(anchor, (card, api) => {
    const chips = (label, key, options) => [h("h4", {}, label), h("div", { class: "pt-chips" }, options.map(([v, text, extra]) =>
      h("button", { type: "button", class: `chip${state[key] === v ? " on" : ""}`, onClick: () => { setState({ [key]: state[key] === v ? "all" : v }); api.update(); } }, extra, text)))];
    const search = h("input", { type: "search", class: "pt-in", placeholder: "Tìm lĩnh vực…", value: query, onInput: (e) => { query = e.target.value; api.update(); requestAnimationFrame(() => card.querySelector(".pt-in")?.focus()); } });
    mount(card,
      h("div", { class: "pt-pop-cols" },
        h("div", { class: "pt-pop-tree" }, search, fieldTree({ counts: tree.total, open, query, selected: state.selectedField, title: null,
          onPick: (id) => { if (id !== undefined) setState({ selectedField: id, group: null }); api.update(); } })),
        h("div", { class: "pt-pop-side" },
          isAdmin() ? chips("Đánh dấu", "mark", [...MARK_KEYS.map((k) => [k, MARKS[k].label, markIcon(k, 14)]), ["none", "Chưa đánh dấu"]]) : null,
          chips("Cấp độ", "level", [...Object.entries(LEVEL_LABELS), ["none", "Chưa phân cấp"]]),
          isAdmin() ? chips("Trạng thái đọc", "status", Object.entries(STATUS_LABELS)) : null,
          chips("Định dạng", "format", [["pdf", "PDF"], ["epub", "EPUB"], ["both", "Có cả hai"]]),
          h("p", { class: "pt-note" }, "Một bộ lọc dùng chung cho Xem sách và Lộ trình đọc: chọn một nhánh và “Yêu thích” thì lộ trình đọc làm nổi những cuốn bạn thích trong nhánh đó."))),
      h("div", { class: "pt-pop-foot" },
        h("button", { type: "button", class: "btn ghost small", onClick: () => { setState({ selectedField: null, group: null, mark: "all", level: "all", status: "all", format: "all", quick: null, tag: null, query: "" }); api.update(); } }, "Xoá lọc"),
        h("span", { class: "rb-grow" }),
        h("button", { type: "button", class: "btn small", onClick: () => { api.close(); go("lroad"); } }, ico("road", 15), " Xem thành lộ trình đọc"),
        h("button", { type: "button", class: "btn small primary", onClick: () => { api.close(); go("lview"); } }, `Xem ${visibleBooks().length} cuốn`)));
  }, { cls: "lib-pop" });
}
