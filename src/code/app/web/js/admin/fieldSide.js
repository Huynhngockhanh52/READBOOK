// The right column of Cây lĩnh vực: details of the chosen field (counts, level, group / code / colour of a top
// field, its branches, books), the pending changes (Hoàn tác / Bỏ hết / Áp dụng) and the delete dialog that asks
// where the books go.
import { fieldStyle } from "../fieldStyle.js";
import { ico } from "../shell/icons.js";
import { h } from "../utils.js";
import { describe, pathOf, subtree } from "./fieldOps.js";

const SWATCHES = ["#e5484d", "#f76b15", "#d6a01d", "#30a46c", "#12a594", "#0090ff", "#3e63dd", "#6e56cf", "#8e4ec6", "#d6409f", "#978365", "#5f7a8a"];
const LEVEL = ["Lĩnh vực", "Nhánh", "Nhánh con (cấp cuối)"];

/** Colour and code of the top field above `k` (a colour picked in this session wins). */
function topStyle(t, k) {
  let r = k;
  while (t.nodes[r].parent != null) r = t.nodes[r].parent;
  const n = t.nodes[r], s = fieldStyle(n);
  return { color: n.color || s.color, code: n.code || s.code };
}

/** on: {edit, select, count, road, books(k), openBooks(k)} */
export function detailPanel(fe, on) {
  const t = fe.tree, k = fe.sel, n = k != null ? t.nodes[k] : null;
  if (!n) return h("section", { class: "pt-card fe-card" }, h("p", { class: "muted" }, "Bấm một lĩnh vực để xem chi tiết."));
  const path = pathOf(t, k), d = path.length, root = d === 1;
  const style = topStyle(t, k);
  const groups = [...new Set(t.roots.map((r) => t.nodes[r].group).filter(Boolean))];
  const covers = on.books(k).filter((b) => b.cover).slice(0, 6);
  return h("section", { class: "pt-card fe-card fe-detail", style: `--fc:${style.color}` },
    h("div", { class: "fe-path" }, path.slice(0, -1).join(" › ") || "Lĩnh vực gốc"),
    h("h3", {}, n.name),
    h("div", { class: "fe-grid2" }, h("div", {}, h("b", {}, String(on.count(k))), h("span", {}, "cuốn (cả nhánh con)")),
      h("div", {}, h("b", {}, String(n.kids.length)), h("span", {}, "nhánh con trực tiếp"))),
    h("div", { class: "fe-line" }, h("span", {}, "Cấp"), h("b", {}, LEVEL[d - 1])),
    root ? [
      h("label", { class: "fe-line" }, h("span", {}, "Nhóm"), h("select", { onChange: (e) => {
        const g = e.target.value === "+" ? (prompt("Tên nhóm mới:") || "").trim() : e.target.value;
        if (g) on.edit({ op: "style", id: k, group: g }); else e.target.value = n.group || "";
      } }, groups.map((g) => h("option", { value: g, selected: g === n.group }, g)), h("option", { value: "+" }, "Nhóm mới…"))),
      h("label", { class: "fe-line" }, h("span", {}, "Mã"), h("input", { class: "fe-codein", value: style.code || "", maxlength: 8,
        onChange: (e) => on.edit({ op: "style", id: k, code: e.target.value.trim() }) })),
      h("div", { class: "fe-line" }, h("span", {}, "Màu"), h("div", { class: "fe-sw" }, SWATCHES.map((c) =>
        h("button", { type: "button", style: `--c:${c}`, class: c === style.color ? "on" : "", title: c, onClick: () => on.edit({ op: "style", id: k, color: c }) })))),
    ] : null,
    h("div", { class: "fe-line" }, h("span", {}, "Lộ trình"), on.road(k) ? h("b", { class: "ok" }, "Có lộ trình học") : h("span", { class: "muted" }, "Chưa có")),
    n.kids.length ? h("div", { class: "fe-kidl" }, n.kids.map((c) => h("button", { type: "button", onClick: () => on.select(c) },
      h("span", {}, t.nodes[c].name), h("b", {}, String(on.count(c)))))) : null,
    covers.length ? h("div", { class: "fe-covers" }, covers.map((b) => h("img", { src: `/covers/${b.cover}`, alt: "", title: b.title }))) : null,
    typeof k === "number" && on.count(k) ? h("button", { type: "button", class: "btn small", onClick: () => on.openBooks(k) }, ico("book", 15), ` Xem ${on.count(k)} cuốn`) : null);
}

/** on: {undo, reset, apply}; fe.busy while the server applies. */
export function pendingPanel(fe, on) {
  const K = { add: "+", ren: "✎", del: "×", mv: "↕", style: "◐" };
  return h("section", { class: "pt-card fe-card fe-pend", id: "fe-pend" },
    h("h3", {}, "Thay đổi chưa áp dụng", fe.ops.length ? h("span", { class: "fe-n" }, String(fe.ops.length)) : null),
    fe.ops.length ? h("div", { class: "fe-plist" }, fe.ops.map((op) => { const x = describe(fe.base, op);
      return h("div", { class: "fe-pi" }, h("span", { class: `fe-k ${x.kind}` }, K[x.kind]), h("span", {}, x.text, x.sub ? h("small", {}, x.sub) : null)); }))
      : h("p", { class: "muted" }, "Chưa có thay đổi. Bấm đúp vào tên để đổi tên, nút + để thêm nhánh, kéo thả để chuyển chỗ."),
    h("div", { class: "fe-pacts" },
      h("button", { type: "button", class: "btn small", disabled: !fe.ops.length || fe.busy, onClick: on.undo }, ico("undo", 15), " Hoàn tác"),
      h("button", { type: "button", class: "btn small", disabled: !fe.ops.length || fe.busy, onClick: on.reset }, "Bỏ hết"),
      h("span", { class: "rb-grow" }),
      h("button", { type: "button", class: "btn small primary fe-apply", disabled: !fe.ops.length || fe.busy, onClick: on.apply }, ico("check", 15), fe.busy ? " Đang áp dụng…" : " Áp dụng")),
    fe.ops.length ? h("p", { class: "muted fe-note" }, "Áp dụng sẽ sao lưu trước, rồi ghi taxonomy.txt, chuyển sách theo lĩnh vực mới, sửa file tóm tắt và đổi tên file lộ trình, ghi nhật ký.") : null);
}

/** Ask before deleting `k`: what goes with it, and where its books go. on: {edit, count, road} */
export function askDelete(fe, k, on) {
  const t = fe.tree, sub = subtree(t, k), books = on.count(k), roads = sub.filter((x) => on.road(x)).length;
  const inside = new Set(sub.map(String));
  const all = [];
  const walk = (x) => { if (!inside.has(String(x))) all.push(x); t.nodes[x].kids.forEach(walk); };
  t.roots.forEach(walk);
  const parent = t.nodes[k].parent;
  const sel = books ? h("select", { class: "fe-to" }, all.map((x) => h("option", { value: String(x), selected: String(x) === String(parent) },
    `${pathOf(t, x).join(" › ")}${String(x) === String(parent) ? " (nhánh cha)" : ""}`))) : null;
  const dlg = h("dialog", { class: "fe-dlg", style: `--fc:${topStyle(t, k).color}` },
    h("h3", {}, `Xoá “${t.nodes[k].name}”?`), h("p", { class: "muted" }, pathOf(t, k).join(" › ")),
    h("div", { class: "fe-impact" }, h("div", {}, h("b", {}, String(books)), h("span", {}, "cuốn sách")),
      h("div", {}, h("b", {}, String(sub.length - 1)), h("span", {}, "nhánh con xoá theo")), h("div", {}, h("b", {}, String(roads)), h("span", {}, "lộ trình nhánh"))),
    books ? h("label", { class: "fe-line" }, h("span", {}, `Chuyển ${books} cuốn sang`), sel) : h("p", { class: "muted" }, "Không có sách trong nhánh này."),
    roads ? h("p", { class: "muted" }, "File lộ trình của nhánh được chuyển vào data/paths/_legacy/, không mất.") : null,
    h("div", { class: "fe-dfoot" }, h("button", { type: "button", class: "btn", onClick: () => dlg.close() }, "Huỷ"),
      h("button", { type: "button", class: "btn danger", onClick: () => {
        const to = sel ? all.find((x) => String(x) === sel.value) : null;
        if (on.edit({ op: "delete", id: k, to: to ?? null })) dlg.close();
      } }, ico("trash", 15), " Xoá nhánh")));
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}
