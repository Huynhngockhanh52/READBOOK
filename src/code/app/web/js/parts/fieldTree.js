// The "Chuyên đề" tree used by every list (library filter, Quản lý sách, Translate, Slide): groups → fields →
// branches with their book counts, open/close, the chosen one highlighted, a dot on branches that have a reading path.
import { fieldStyle } from "../fieldStyle.js";
import { state, topOf, tree } from "../store.js";
import { fold, h } from "../utils.js";

/**
 * opts: {counts: Map(fieldId → n) (fields without books are hidden), total, selected (id | null), open: Set(ids),
 *        onPick(id | null), roads: Set(fieldIds) (optional), query (filter by name), title}
 */
export function fieldTree({ counts, total, selected = null, open, onPick, roads = null, query = "", title = "Chuyên đề" }) {
  const want = fold(query.trim());
  const keep = (f) => (counts.get(f.id) || 0) > 0 && (!want || fold(f.name).includes(want) || (tree.children.get(f.id) || []).some(keep));
  const node = (f) => {
    if (!keep(f)) return null;
    const kids = (tree.children.get(f.id) || []).filter(keep), isOpen = open.has(f.id) || (want && kids.length);
    const color = fieldStyle(topOf(f.id)).color;
    return [h("button", { type: "button", class: `pt-fn d${f.depth}${selected === f.id ? " on" : ""}`, style: `--fc:${color}`, "data-field": f.id, onClick: () => onPick(f.id) },
      h("span", { class: `pt-tw${isOpen ? " op" : ""}`, onClick: (e) => { if (!kids.length) return; e.stopPropagation(); open.has(f.id) ? open.delete(f.id) : open.add(f.id); onPick(undefined); } }, kids.length ? "▶" : ""),
      h("span", { class: "pt-dt" }), h("span", { class: "pt-nm" }, f.name, roads?.has(f.id) ? h("i", { class: "pt-road", title: "Có lộ trình đọc" }) : null),
      h("span", { class: "pt-c" }, String(counts.get(f.id) || 0))),
    kids.length ? h("div", { class: `pt-kids${isOpen ? " op" : ""}` }, h("div", {}, kids.map(node))) : null];
  };
  let grp = null;
  const rows = [];
  for (const r of tree.roots) {
    const n = node(r);
    if (!n) continue;
    if (r.grp && r.grp !== grp) { grp = r.grp; rows.push(h("div", { class: "pt-fgrp" }, grp)); }
    rows.push(n);
  }
  return h("div", { class: "pt-tree" },
    title ? h("div", { class: "pt-tree-h" }, title) : null,
    h("button", { type: "button", class: `pt-fn d1 all${selected == null ? " on" : ""}`, onClick: () => onPick(null) }, h("span", { class: "pt-tw" }), h("span", { class: "pt-dt" }), h("span", { class: "pt-nm" }, "Tất cả"), h("span", { class: "pt-c" }, String(total ?? state.books.length))),
    rows.length ? rows : h("p", { class: "muted pt-none" }, "Không có lĩnh vực nào khớp."));
}
