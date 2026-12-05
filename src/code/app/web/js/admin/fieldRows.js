// The tree of Cây lĩnh vực: one row per field (grip, twisty, code chip or dot, name, counts, actions), "[Group]"
// headers between top fields, double-click to rename, drag and drop (top / bottom of a row = before / after it,
// middle = into it; refused when the tree would pass 3 levels).
import { fieldStyle } from "../fieldStyle.js";
import { ico } from "../shell/icons.js";
import { fold, h } from "../utils.js";
import { canMove, depthOf, pathOf } from "./fieldOps.js";

/** fe: the page state ({tree, sel, open, q, view}); on: {select, toggle, edit, add, remove, count, road, isNew, oldName}. */
export function treeRows(fe, on) {
  const t = fe.tree, want = fold(fe.q.trim());
  const keep = (k) => (!want || fold(t.nodes[k].name).includes(want) || t.nodes[k].kids.some(keep))
    && (fe.view === "all" || (fe.view === "has" ? on.count(k) > 0 || on.isNew(k) : on.count(k) === 0));
  const rootOf = (k) => { let r = k; while (t.nodes[r].parent != null) r = t.nodes[r].parent; return t.nodes[r]; };
  let drag = null;

  const row = (k) => {
    if (!keep(k)) return null;
    const n = t.nodes[k], d = depthOf(t, k), open = fe.open.has(String(k)) || (want && n.kids.some(keep));
    const style = n.color ? { color: n.color, code: n.code } : fieldStyle(rootOf(k));
    const code = n.code || style.code;
    const name = h("span", { class: "fe-tx", spellcheck: "false", onDblclick: () => rename(name, k) }, n.name);
    const el = h("div", { class: `fe-r d${d}${String(fe.sel) === String(k) ? " on" : ""}${on.isNew(k) ? " new" : ""}`, draggable: "true",
      style: `--fc:${n.color || style.color}`, "data-k": String(k), onClick: (e) => { if (!e.target.closest("button, [contenteditable=true]")) on.select(k); } },
      h("span", { class: "fe-grip", title: "Kéo để đổi chỗ" }, "⋮⋮"),
      h("button", { type: "button", class: `fe-tw${open ? " op" : ""}`, onClick: () => on.toggle(k) }, n.kids.length ? ico("chev", 14) : null),
      h("span", { class: "fe-nm" }, h("span", { class: "fe-ind" }, Array.from({ length: d - 1 }, () => h("i"))),
        d === 1 ? h("span", { class: "fe-code" }, code) : h("span", { class: "fe-dot" }), name),
      h("span", { class: "fe-meta" }, on.isNew(k) ? h("span", { class: "fe-new" }, "MỚI") : null,
        on.oldName(k) ? h("span", { class: "fe-old", title: "Tên cũ" }, `← ${on.oldName(k)}`) : null,
        on.road(k) ? h("span", { class: "fe-road", title: "Có lộ trình học" }, ico("road", 14)) : null,
        h("b", { title: "Số cuốn (cả nhánh con)" }, String(on.count(k)))),
      h("span", { class: "fe-acts" },
        h("button", { type: "button", title: "Đổi tên (bấm đúp vào tên)", onClick: () => rename(name, k) }, ico("pen", 15)),
        d < 3 ? h("button", { type: "button", title: "Thêm nhánh con", onClick: () => on.add(k) }, ico("plus", 15)) : null,
        h("button", { type: "button", title: "Lên", onClick: () => step(k, -1) }, ico("up", 15)),
        h("button", { type: "button", title: "Xuống", onClick: () => step(k, 1) }, ico("dn", 15)),
        h("button", { type: "button", class: "danger", title: "Xoá", onClick: () => on.remove(k) }, ico("trash", 15))));
    dnd(el, k);
    const kids = n.kids.map(row).filter(Boolean);
    return [el, kids.length ? h("div", { class: `fe-kids${open ? " op" : ""}` }, h("div", {}, kids)) : null];
  };

  function rename(el, k) {
    el.contentEditable = "true"; el.focus(); getSelection().selectAllChildren(el);
    el.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); el.blur(); } if (e.key === "Escape") { el.textContent = t.nodes[k].name; el.blur(); } };
    el.onblur = () => { el.contentEditable = "false"; const v = el.textContent.trim();
      if (v !== t.nodes[k].name && !on.edit({ op: "rename", id: k, name: v })) el.textContent = t.nodes[k].name; };
  }
  function step(k, dir) {
    const p = t.nodes[k].parent, s = p == null ? t.roots : t.nodes[p].kids, i = s.findIndex((x) => String(x) === String(k));
    if (i + dir < 0 || i + dir >= s.length) return;
    on.edit({ op: "move", id: k, parent: p, index: i + dir });
  }
  function dnd(el, k) {
    const clear = () => el.classList.remove("drop-before", "drop-after", "drop-into", "drop-no");
    const zoneOf = (e) => { const r = el.getBoundingClientRect(), y = (e.clientY - r.top) / r.height; return y < 0.3 ? "before" : y > 0.7 ? "after" : "into"; };
    const plan = (zone) => {          // → {parent, index} or null when refused
      if (drag == null || String(drag) === String(k)) return null;
      const parent = zone === "into" ? k : t.nodes[k].parent;
      if (canMove(t, drag, parent)) return null;
      const s = (parent == null ? t.roots : t.nodes[parent].kids).filter((x) => String(x) !== String(drag));
      return { parent, index: zone === "into" ? s.length : s.findIndex((x) => String(x) === String(k)) + (zone === "after" ? 1 : 0) };
    };
    el.addEventListener("dragstart", (e) => { drag = k; el.classList.add("dragging"); e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", String(k)); e.stopPropagation(); });
    el.addEventListener("dragend", () => { drag = null; el.classList.remove("dragging"); el.closest(".fe-body")?.querySelectorAll(".fe-r").forEach((r) => r.classList.remove("drop-before", "drop-after", "drop-into", "drop-no")); });
    el.addEventListener("dragover", (e) => { if (drag == null) return; e.preventDefault(); clear(); const z = zoneOf(e); el.classList.add(plan(z) ? `drop-${z}` : "drop-no"); });
    el.addEventListener("dragleave", clear);
    el.addEventListener("drop", (e) => {
      e.preventDefault(); clear();
      const z = zoneOf(e), p = plan(z), moving = drag;
      if (!p) { if (moving != null && String(moving) !== String(k)) on.edit({ op: "move", id: moving, parent: z === "into" ? k : t.nodes[k].parent }); return; }   // shows why
      const group = p.parent == null ? t.nodes[k].group ?? rootOf(k).group : null;
      if (on.edit({ op: "move", id: moving, parent: p.parent, index: p.index }) && p.parent == null && group && group !== t.nodes[moving]?.group)
        on.edit({ op: "style", id: moving, group });
    });
  }

  const out = [];
  let group;
  for (const k of t.roots) {
    const r = row(k);
    if (!r) continue;
    if (t.nodes[k].group && t.nodes[k].group !== group) {
      group = t.nodes[k].group;
      out.push(h("div", { class: "fe-grp" }, h("b", {}, group), h("span", {}, `${t.roots.filter((x) => t.nodes[x].group === group).length} lĩnh vực`), h("i")));
    }
    out.push(r);
  }
  return out.length ? out : [h("p", { class: "muted fe-empty" }, "Không có lĩnh vực nào khớp.")];
}

export const pathText = (t, k) => pathOf(t, k).join(" › ");
