// Management › Phân loại › Cây lĩnh vực: add, rename, delete (moving the books), reorder and drag fields within
// 3 levels; group / code / colour of top fields. Changes wait in a list (Hoàn tác / Bỏ hết) until "Áp dụng" sends
// them to POST /api/admin/fields/apply (management/services/fieldedit.py), which backs up first.
import { request } from "../api.js";
import { setBookFilter } from "../components/bookManager.js";
import { go } from "../shell/app.js";
import { hero, statChip } from "../shell/hero.js";
import { state, tree as libTree } from "../store.js";
import { h, mount, toast } from "../utils.js";
import { applyAll, applyOp, fromFields, pushOp } from "./fieldOps.js";
import { treeRows } from "./fieldRows.js";
import { askDelete, detailPanel, pendingPanel } from "./fieldSide.js";
import { ctx, ui as adminUi } from "./shared.js";

const fe = { base: null, tree: null, ops: [], sel: null, open: new Set(), q: "", view: "all", seq: 0, busy: false };
let root = null;

export function renderFields(el) {
  root = el;
  if (!fe.ops.length || !fe.base) { fe.base = fromFields(state.fields); fe.tree = fe.base; }   // fresh from the library
  paint();
}

// ---------- what the parts ask ----------
const isNew = (k) => typeof k === "string";
const count = (k) => (isNew(k) ? 0 : libTree.total.get(k) || 0);           // books in the field or its branches
const road = (k) => !isNew(k) && state.branchBy[k] != null;
const oldName = (k) => (!isNew(k) && fe.base.nodes[k] && fe.base.nodes[k].name !== fe.tree.nodes[k]?.name ? fe.base.nodes[k].name : "");
const booksOf = (k) => (isNew(k) ? [] : state.books.filter((b) => b.fieldSet.has(k)));

function edit(op) {
  try { fe.tree = applyOp(fe.tree, op); } catch (err) { toast(err.message, { error: true }); return false; }
  fe.ops = pushOp(fe.ops, op);
  if (op.op === "add") { fe.sel = op.ref; if (op.parent != null) fe.open.add(String(op.parent)); }
  if (op.op === "delete" && String(fe.sel) === String(op.id)) fe.sel = null;
  paint();
  return true;
}
function freeName(parent, base) {
  const sibs = (parent == null ? fe.tree.roots : fe.tree.nodes[parent].kids).map((x) => fe.tree.nodes[x].name.toLowerCase());
  let name = base;
  for (let i = 2; sibs.includes(name.toLowerCase()); i++) name = `${base} ${i}`;
  return name;
}
function add(parent) {
  const ref = `n${++fe.seq}`;
  if (!edit({ op: "add", ref, parent, name: freeName(parent, parent == null ? "Lĩnh vực mới" : "Nhánh mới") })) return;
  requestAnimationFrame(() => root.querySelector(`.fe-r[data-k="${ref}"] .fe-tx`)?.dispatchEvent(new MouseEvent("dblclick")));
}

async function applyNow() {
  if (!confirm(`Áp dụng ${fe.ops.length} thay đổi cho cây lĩnh vực? App sao lưu trước khi ghi.`)) return;
  fe.busy = true; paint();
  try {
    const res = await request("POST", "/api/admin/fields/apply", { ops: fe.ops });
    if (res.partial) toast(res.partial, { error: true });
    else toast(`Đã áp dụng. ${res.rewritten} file tóm tắt, ${res.paths} file lộ trình đã sửa. Bản sao lưu: ${res.backup}`);
    fe.ops = []; fe.base = null; fe.sel = null;
    await ctx.reload();
  } catch (err) {
    toast(err.message, { error: true });
  } finally {
    fe.busy = false;
    if (adminUi.area === "fields" && root) renderFields(root);
  }
}

// ---------- the page ----------
function paint() {
  if (!root || adminUi.area !== "fields") return;
  const t = fe.tree, branches = Object.keys(t.nodes).length - t.roots.length;
  const on = { select: (k) => { fe.sel = k; paint(); }, toggle: (k) => { const s = String(k); fe.open.has(s) ? fe.open.delete(s) : fe.open.add(s); paint(); },
    edit, add, remove: (k) => askDelete(fe, k, { edit, count, road }), count, road, isNew, oldName,
    books: booksOf, openBooks: (k) => { setBookFilter({ field: k, tag: "" }); go("abooks"); } };
  const search = h("input", { type: "search", class: "pt-in fe-q", placeholder: "Tìm lĩnh vực hoặc nhánh…", value: fe.q,
    onInput: (e) => { fe.q = e.target.value; paint(); root.querySelector(".fe-q")?.focus(); } });
  mount(root,
    hero({ icon: "fields", title: "Cây lĩnh vực", lead: "Thêm, đổi tên, xoá và sắp xếp lĩnh vực cùng các nhánh con (tối đa 3 cấp). Kéo thả để đổi chỗ hoặc chuyển nhánh. Thay đổi gom lại, chỉ ghi khi bấm Áp dụng.",
      stats: [statChip(t.roots.length, "lĩnh vực", "fields"), statChip(branches, "nhánh con", "tree"),
        statChip(Object.keys(state.branchBy).length, "lộ trình nhánh", "road"),
        statChip(fe.ops.length, "thay đổi chờ", "pen", fe.ops.length ? () => root.querySelector("#fe-pend")?.scrollIntoView({ behavior: "smooth" }) : null)] }),
    h("div", { class: "fe" },
      h("section", { class: "pt-card fe-main" },
        h("div", { class: "fe-bar" }, search,
          h("div", { class: "lib-views" }, [["all", "Tất cả"], ["has", "Có sách"], ["empty", "Trống"]].map(([v, l]) =>
            h("button", { type: "button", "aria-pressed": String(fe.view === v), onClick: () => { fe.view = v; paint(); } }, l))),
          h("button", { type: "button", class: "btn small ghost", onClick: () => { Object.values(t.nodes).forEach((n) => n.kids.length && fe.open.add(String(n.key))); paint(); } }, "Mở hết"),
          h("button", { type: "button", class: "btn small ghost", onClick: () => { fe.open.clear(); paint(); } }, "Thu hết"),
          h("span", { class: "rb-grow" }),
          h("button", { type: "button", class: "btn small primary", onClick: () => add(null) }, "+ Lĩnh vực mới")),
        h("div", { class: "fe-body" }, treeRows(fe, on))),
      h("aside", { class: "fe-side" }, detailPanel(fe, on),
        pendingPanel(fe, { undo: () => { fe.ops.pop(); fe.tree = applyAll(fe.base, fe.ops); paint(); },
          reset: () => { if (confirm("Bỏ hết các thay đổi chưa áp dụng?")) { fe.ops = []; fe.tree = fe.base; paint(); } }, apply: applyNow }))));
}
