// Roadmap page: the whole library as a diagram (field tree → covers) and as a learning path: every branch is a
// graph with one lane per level (from the LLM summary step) and running arrows "read A before B" (services/paths.py).
import { fieldStyle } from "../fieldStyle.js";
import { bookById, branchArranged, branchBooks, branchLinks, isAdmin, LEVEL_LABELS, setState, shownChildren, shownRoots, state, topOf,
  tree } from "../store.js";
import { h, icon, ICONS, keepFocus, mount, placeholderColour } from "../utils.js";
import { pathGraph } from "./pathGraph.js";
import { go } from "../shell/app.js";

/** Cards to light up / dim from the library filter: the chosen mark, or "only marked books". */
const markOf = (b) => b.marks || [];
const lit = () => (state.mark !== "all" || state.onlyMarked ? (b) => (state.mark === "none" ? !markOf(b).length : state.mark !== "all" ? markOf(b).includes(state.mark) : markOf(b).length > 0) : null);

const LEAF_COVERS = 7;
const PATH_COLUMNS = [...Object.keys(LEVEL_LABELS), "none"];

export function initRoadmap(root) {
  root.addEventListener("click", (e) => {
    const book = e.target.closest("[data-book]");
    if (book) { e.preventDefault(); setState({ openBookId: Number(book.dataset.book) }); return; }
    const field = e.target.closest("[data-goto]");
    if (field) { setState({ selectedField: Number(field.dataset.goto), group: null }); go("lview"); }
    const mode = e.target.closest("[data-mode]");
    if (mode) setState({ roadmapMode: mode.dataset.mode });
  });
}

export function renderRoadmap(root) {
  const top = state.selectedField == null ? null : topOf(state.selectedField);
  const roots = shownRoots().filter((r) => state.group == null || r.grp === state.group);
  const pathTop = top || roots[0] || shownRoots()[0] || tree.roots[0];
  keepFocus(root, () => mount(root,
    h("header", { class: "rm-head", style: top ? `--accent:${fieldStyle(top).color}` : null },
      h("p", { class: "eyebrow" }, h("span", { class: "dot", "aria-hidden": "true" }), "Roadmap"),
      h("h1", { id: "rm-title" }, { map: top ? `Sơ đồ: ${top.name}` : state.group ? `Sơ đồ: ${state.group}` : "Sơ đồ toàn bộ thư viện",
        path: `Lộ trình học: ${pathTop?.name ?? ""}`, custom: "Lộ trình riêng" }[state.roadmapMode] ?? ""),
      h("p", { class: "lead" }, {
        map: "Mỗi nhánh là một lĩnh vực, con số là số cuốn. Bấm vào tên nhánh để xem danh sách, bấm vào bìa để xem chi tiết sách.",
        path: "Mỗi nhánh một sơ đồ: cột là cấp độ, mũi tên chạy từ cuốn nên đọc trước sang cuốn đọc sau. Rê chuột lên một cuốn để thấy cả lộ trình đi qua nó.",
        custom: "Những lộ trình admin tự dựng, lấy sách từ nhiều lĩnh vực. Cột là cấp độ, mũi tên chạy từ cuốn nên đọc trước sang cuốn đọc sau.",
      }[state.roadmapMode] ?? ""),
      h("div", { class: "seg rm-modes", role: "group", "aria-label": "Kiểu xem roadmap" },
        modeBtn("map", "Sơ đồ"), modeBtn("path", "Lộ trình theo nhánh"), modeBtn("custom", `Lộ trình riêng (${state.customPaths.length})`))),
    state.roadmapMode === "map" ? mapView(top ? [top] : roots)
      : state.roadmapMode === "custom" ? customView() : pathView(pathTop),
  ));
}

function modeBtn(mode, label) {
  return h("button", { "data-mode": mode, "data-key": `mode-${mode}`, "aria-pressed": String(state.roadmapMode === mode) }, label);
}

function booksIn(fieldId) {
  return state.books.filter((b) => b.fieldSet.has(fieldId));
}

function thumb(book, cls = "rm-thumb", link = true) {
  const props = { class: cls, title: `${book.title}${book.year ? ` (${book.year})` : ""}` };
  return h(link ? "a" : "span", link ? { ...props, href: `#sach-${book.id}`, "data-book": book.id } : props,
    book.cover ? h("img", { src: `/covers/${book.cover}`, alt: book.title, loading: "lazy" })
      : h("span", { class: "rm-ph", style: `background:${placeholderColour(book.title)}` }, book.title.slice(0, 18)),
    isAdmin() && book.status === "da_doc" ? h("span", { class: "rm-done", title: "Đã đọc" }, icon(ICONS.check, 10)) : null,
    isAdmin() && book.status === "dang_doc" ? h("span", { class: "rm-reading", title: "Đang đọc" }) : null);
}

// ---------- diagram ----------

function mapView(roots) {
  return h("div", { class: "rm-map" }, h("ul", { class: "rm-tree" }, roots.map((r) => mapNode(r, fieldStyle(r).color))));
}

function mapNode(field, color) {
  const books = booksIn(field.id);
  const kids = shownChildren(field.id);
  const done = isAdmin() ? books.filter((b) => b.status === "da_doc").length : 0;
  const node = h("button", { class: `rm-node d${field.depth}${books.length ? "" : " zero"}`, "data-goto": field.id, style: `--accent:${color}` },
    field.depth === 1 ? h("span", { class: "code" }, fieldStyle(field).code) : null,
    h("span", { class: "rm-name" }, field.name),
    h("span", { class: "rm-n" }, done ? `${done}/${books.length}` : books.length));
  const leafBooks = kids.length ? [] : books;
  return h("li", {},
    node,
    kids.length ? h("ul", {}, kids.map((k) => mapNode(k, color))) : null,
    leafBooks.length ? h("div", { class: "rm-covers" },
      leafBooks.slice(0, LEAF_COVERS).map((b) => thumb(b)),
      leafBooks.length > LEAF_COVERS ? h("button", { class: "rm-more", "data-goto": field.id }, `+${leafBooks.length - LEAF_COVERS}`) : null) : null);
}

// ---------- learning path ----------

/** Branches of a top field in tree order, the top field itself last (books filed directly under it). */
export function branchesOf(top) {
  return [...(tree.children.get(top.id) || []), top]
    .map((f) => ({ field: f, name: f.id === top.id ? `${top.name} (chung)` : f.name, books: branchBooks(f.id) }))
    .filter((b) => b.books.length);
}

function pathView(top) {
  if (!top) return h("p", { class: "hint" }, "Chưa có lĩnh vực nào.");
  const branches = branchesOf(top);
  const all = branches.flatMap((b) => b.books);
  return h("div", { class: "rm-path", style: `--accent:${fieldStyle(top).color}` },
    h("div", { class: "rm-legend" }, PATH_COLUMNS.map((lvl) => h("span", { class: `lvl ${lvl}` },
      `${lvl === "none" ? "Chưa phân cấp" : LEVEL_LABELS[lvl]}: ${all.filter((b) => (b.level || "none") === lvl).length}`))),
    branches.length ? h("div", { class: "rm-paths" }, branches.map((b) => branchPanel(b))) : h("p", { class: "hint" }, "Nhánh này chưa có sách."));
}

function customView() {
  if (!state.customPaths.length) {
    return h("p", { class: "hint" }, isAdmin() ? "Chưa có lộ trình riêng. Vào trang Quản trị, phần “Không gian lộ trình”, đặt tên rồi bấm Tạo."
      : "Chưa có lộ trình riêng nào.");
  }
  return h("div", { class: "rm-paths", style: "--accent: var(--brand)" }, state.customPaths.map((p) => {
    const books = p.books.map(bookById).filter(Boolean);
    const leveled = books.filter((b) => b.level);
    const unleveled = books.filter((b) => !b.level);
    return h("section", { class: "pg-panel", "aria-label": `Lộ trình ${p.title}` },
      h("header", { class: "pg-head" }, h("h3", {}, p.title), h("span", { class: "rm-n" }, books.length),
        p.links.length ? h("span", { class: "pg-by ban" }, `${p.links.length} mũi tên`) : null),
      p.note ? h("p", { class: "pg-empty" }, p.note) : null,
      leveled.length ? pathGraph(leveled, p.links, { steps: p.steps, label: `Lộ trình ${p.title}`, lit: lit(), onNode: (id) => setState({ openBookId: id }) })
        : h("p", { class: "pg-empty" }, "Lộ trình này chưa có cuốn nào có cấp độ."),
      unleveled.length ? h("details", { class: "pg-unlevel", open: !leveled.length },
        h("summary", {}, `Chưa phân cấp: ${unleveled.length} cuốn`),
        h("div", { class: "pg-chips" }, unleveled.map((b) => h("a", { href: `#sach-${b.id}`, "data-book": b.id }, b.title)))) : null);
  }));
}

function branchPanel({ field, name, books }) {
  const leveled = books.filter((b) => b.level);
  const unleveled = books.filter((b) => !b.level);
  const links = branchLinks(field.id);
  const arranged = branchArranged(field.id);
  const by = state.branchBy[field.id];
  return h("section", { class: "pg-panel", "aria-label": `Lộ trình ${name}` },
    h("header", { class: "pg-head" },
      h("h3", {}, name), h("span", { class: "rm-n" }, books.length),
      links.length ? h("span", { class: `pg-by${by === "ban" ? " ban" : ""}` }, by === "ban" ? "đã chỉnh tay" : "LLM đề xuất") : null,
      h("button", { class: "btn ghost small pg-goto", "data-goto": field.id }, "Xem danh sách")),
    leveled.length ? pathGraph(arranged.books.filter((b) => b.level), links,
      { steps: arranged.steps, label: `Lộ trình học ${name}`, lit: lit(), onNode: (id) => setState({ openBookId: id }) }) : null,
    leveled.length && !links.length ? h("p", { class: "pg-empty" },
      leveled.length < 2 ? "Cần ít nhất 2 cuốn có cấp độ để nối lộ trình."
        : by ? "Các cuốn trong nhánh này đọc độc lập, không cần cuốn nào trước."
        : isAdmin() ? "Chưa có mũi tên. Vào trang Quản trị, chạy “Tạo lộ trình học”." : "Chưa có mũi tên lộ trình cho nhánh này.") : null,
    unleveled.length ? h("details", { class: "pg-unlevel", open: !leveled.length },
      h("summary", {}, `Chưa phân cấp: ${unleveled.length} cuốn chưa có tóm tắt nên chưa vào lộ trình`),
      h("div", { class: "pg-chips" }, unleveled.map((b) => h("a", { href: `#sach-${b.id}`, "data-book": b.id }, b.title)))) : null);
}
