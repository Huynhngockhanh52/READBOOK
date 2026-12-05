// Library (everyone): Xem — the whole shelf, grid or list, one filter; Lộ trình đọc — the reading paths of the old
// Roadmap (map / by branch / custom), the filter's marks lighting up the matching books.
import { renderResults } from "../components/results.js";
import { renderRoadmap } from "../components/roadmap.js";
import { fieldTrail, isAdmin, setState, shownRoots, state, visibleBooks } from "../store.js";
import { go, registerPage } from "../shell/app.js";
import { hero, statChip } from "../shell/hero.js";
import { ico } from "../shell/icons.js";
import { h, mount } from "../utils.js";
import { activeFilters } from "./filters.js";
import { openFilter } from "./filterPop.js";

const $ = (id) => document.getElementById(id);
const fieldName = (id) => fieldTrail(id).map((f) => f.name).join(" › ");

function filterBar(area) {
  const chips = activeFilters(state, fieldName);
  const btn = h("button", { type: "button", class: "btn lib-filter-btn", id: "lib-filter", onClick: (e) => openFilter(e.currentTarget) },
    ico("filter", 16), " Lọc: lĩnh vực, đánh dấu", chips.length ? h("b", { class: "lib-badge" }, String(chips.length)) : null);
  const chipEls = chips.map((c) => h("span", { class: "lib-af" }, c.label, h("button", { type: "button", "aria-label": `Bỏ lọc ${c.label}`, onClick: () => setState(c.reset) }, "×")));
  if (area === "road") {
    return [btn, h("span", { class: "lib-chips" }, chipEls), h("span", { class: "rb-grow" }),
      isAdmin() ? h("label", { class: "lib-check" }, h("input", { type: "checkbox", checked: !!state.onlyMarked, onChange: (e) => setState({ onlyMarked: e.target.checked }) }), " Chỉ làm nổi sách đã đánh dấu") : null];
  }
  // typing only redraws the books and the count: the box itself stays, so focus and caret stay too
  const search = h("input", { type: "search", class: "lib-search", placeholder: "Tìm sách: tên, tag, tóm tắt (không cần dấu)…",
    value: state.query, "data-key": "lib-q", "aria-label": "Tìm sách",
    onInput: (e) => {
      state.query = e.target.value;
      renderResults($("results"));
      const n = $("lib-bar")?.querySelector(".lib-count");
      if (n) n.textContent = `${visibleBooks().length} cuốn`;
    } });
  return [btn, search, h("span", { class: "lib-chips" }, chipEls), h("span", { class: "rb-grow" }),
    h("span", { class: "muted lib-count" }, `${visibleBooks().length} cuốn`),
    h("select", { class: "lib-sort", "aria-label": "Sắp xếp", onChange: (e) => setState({ sort: e.target.value }) },
      [["title", "Tên A–Z"], ["newest", "Năm mới nhất"], ["oldest", "Năm cũ nhất"], ["added", "Mới thêm vào"]].map(([v, l]) => h("option", { value: v, selected: state.sort === v }, l))),
    h("div", { class: "lib-views", role: "group", "aria-label": "Cách hiển thị" },
      [["grid", "grid", "Lưới bìa"], ["list", "list", "Danh sách"]].map(([v, icon, l]) => h("button", { type: "button", "aria-pressed": String(state.view === v), onClick: () => setState({ view: v }) }, ico(icon, 16), l)))];
}

function libHead() {
  const marked = state.books.filter((b) => (b.marks || []).length).length;
  return hero({ icon: "book", title: "Thư viện", lead: "Toàn bộ sách của bạn. Đổi giữa lưới bìa và danh sách; lọc theo lĩnh vực và đánh dấu bằng một nút. Bấm một cuốn để mở cửa sổ chi tiết.",
    stats: [statChip(state.books.length, "cuốn", "book"), statChip(shownRoots().length, "lĩnh vực", "fields", (e) => openFilter(e?.currentTarget || $("lib-filter"))),
      isAdmin() ? statChip(marked, "đã đánh dấu", "tag") : null, statChip(Object.keys(state.branchBy).length, "nhánh có lộ trình đọc", "road", () => go("lroad"))].filter(Boolean) });
}

function roadHead() {
  const arrows = state.links.length, branches = Object.keys(state.branchBy).length;
  return hero({ icon: "road", title: "Lộ trình đọc", lead: "Mỗi nhánh là một lộ trình: các làn Cơ bản → Trung cấp → Chuyên sâu, mũi tên chạy “đọc cuốn này trước cuốn kia”. Rê chuột lên một cuốn để thấy cả chuỗi đi qua nó.",
    stats: [statChip(branches, "nhánh có lộ trình", "fields"), statChip(arrows, "mũi tên đọc trước", "road"), statChip(state.customPaths.length, "lộ trình riêng", "list", () => go("rcustom"))] });
}

function draw(area) {
  if (area === "road") {
    mount($("road-head"), roadHead());
    mount($("road-bar"), filterBar("road"));
    renderRoadmap($("roadmap-body"));
    return;
  }
  mount($("lib-head"), libHead());
  mount($("lib-bar"), filterBar("lib"));
  renderResults($("results"));
}

export function registerLibrary() {
  registerPage("library", {
    el: (area) => (area === "road" ? $("roadmap-page") : $("library-page")),
    render: (el, area) => draw(area),
    onState: (s, patch, area) => { if (!(Object.keys(patch).length === 1 && "openBookId" in patch)) draw(area); },
    refreshOnAction: false,
    actions: {
      view: (v) => setState({ view: v }),
      roadMode: (v) => setState({ roadmapMode: v }),
      toggle: (key) => setState({ [key]: !state[key] }),
      popOpen: (v, anchor) => openFilter(anchor || $("lib-filter")),
    },
    isOn: (c, area) => (c.act?.type === "view" && area === "lib" && state.view === c.act.value)
      || (c.act?.type === "roadMode" && area === "road" && state.roadmapMode === c.act.value)
      || (c.act?.type === "toggle" && !!state[c.act.value]),
  });
}
