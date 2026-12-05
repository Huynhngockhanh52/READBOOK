// Management › Sách › Quản lý sách: the "Chuyên đề" column (field tree with counts, reading-path dots, frequent tags)
// beside the book table of components/bookManager.js (quick edits on each row, the book window on the title).
import { bookFilter, renderBookManager, setBookFilter } from "../components/bookManager.js";
import { fieldTree } from "../parts/fieldTree.js";
import { fieldTrail, state, tree } from "../store.js";
import { h, mount } from "../utils.js";

const open = new Set();

export function renderBooks(box) {
  if (!box) return;
  mount(box, h("div", { class: "adm-bm" },
    h("aside", { class: "pt-card adm-tree", id: "adm-tree" }),
    h("section", { class: "pt-card adm-table" }, h("div", { class: "adm-active", id: "adm-active" }), h("div", { id: "adm-table" }))));
  paint(box);
}

/** Redraw in place (the library changed): the page keeps its scroll. */
export function repaintBooks(box) {
  if (!box?.querySelector("#adm-table")) { renderBooks(box); return; }
  const y = window.scrollY;
  paint(box);
  window.scrollTo({ top: y, behavior: "instant" });
}

function paint(box) {
  const f = bookFilter();
  const roads = new Set(Object.keys(state.branchBy).map(Number));
  const counts = new Map();
  for (const b of state.books) for (const t of b.tags) counts.set(t, (counts.get(t) || 0) + 1);
  const tags = [...counts].sort((a, b) => b[1] - a[1]).slice(0, 18);
  const pick = (patch) => { setBookFilter(patch); paint(box); };
  mount(box.querySelector("#adm-tree"),
    fieldTree({ counts: tree.total, total: state.books.length, selected: f.field, open, roads, onPick: (id) => (id === undefined ? paint(box) : pick({ field: id })) }),
    h("div", { class: "adm-tags" }, h("div", { class: "pt-tree-h" }, "Tag hay dùng"),
      h("div", { class: "pt-chips" }, tags.map(([t, n]) => h("button", { type: "button", class: `chip${f.tag === t ? " on" : ""}`, onClick: () => pick({ tag: f.tag === t ? null : t }) }, t, h("small", {}, ` ${n}`))))));
  const active = [
    f.field != null ? h("span", { class: "lib-af" }, fieldTrail(f.field).map((x) => x.name).join(" › "), h("button", { type: "button", onClick: () => pick({ field: null }) }, "×")) : null,
    f.tag ? h("span", { class: "lib-af" }, `#${f.tag}`, h("button", { type: "button", onClick: () => pick({ tag: null }) }, "×")) : null,
  ].filter(Boolean);
  mount(box.querySelector("#adm-active"), active.length ? [h("span", { class: "muted" }, "Đang lọc:"), active] : null);
  renderBookManager(box.querySelector("#adm-table"));
}
