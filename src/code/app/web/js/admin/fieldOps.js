// The field tree in memory for Management › Phân loại › Cây lĩnh vực (pure: every function returns a new tree).
// Same operations and rules as the server (management/services/fieldtree.py), checked one change at a time so the
// page can refuse a drop or a name at once. Pending changes are a list of operations over the tree loaded from the
// server: undo drops the last one and the tree is rebuilt (applyAll).
const MAX = 3;
const HEX = /^#[0-9a-fA-F]{6}$/;

/** rows: the library's fields in tree order ({id, name, parent_id, grp}). */
export function fromFields(rows) {
  const t = { nodes: {}, roots: [] };
  for (const r of rows) t.nodes[r.id] = { key: r.id, name: r.name, parent: r.parent_id ?? null, group: r.parent_id == null ? r.grp ?? null : null, kids: [] };
  for (const r of rows) (r.parent_id == null ? t.roots : t.nodes[r.parent_id].kids).push(r.id);
  return t;
}

const clone = (t) => ({ roots: [...t.roots], nodes: Object.fromEntries(Object.entries(t.nodes).map(([k, n]) => [k, { ...n, kids: [...n.kids] }])) });
const sibs = (t, parent) => (parent == null ? t.roots : t.nodes[parent].kids);

export function pathOf(t, key) {
  const out = [];
  for (let k = key; k != null; k = t.nodes[k].parent) out.unshift(t.nodes[k].name);
  return out;
}
export const depthOf = (t, key) => pathOf(t, key).length;
export const heightOf = (t, key) => 1 + Math.max(0, ...t.nodes[key].kids.map((k) => heightOf(t, k)));
export const subtree = (t, key) => [key, ...t.nodes[key].kids.flatMap((k) => subtree(t, k))];

/** "" when `key` may go under `parent` (null = top level), else why not. */
export function canMove(t, key, parent) {
  if (parent != null && subtree(t, key).some((k) => String(k) === String(parent))) return "Không chuyển một lĩnh vực vào chính nó hoặc nhánh con của nó.";
  if ((parent == null ? 0 : depthOf(t, parent)) + heightOf(t, key) > MAX) return "Không chuyển được: cây chỉ có tối đa 3 cấp.";
  return "";
}

function checkName(t, name, parent, self = null) {
  const v = String(name ?? "").trim();
  if (!v) throw new Error("Tên lĩnh vực không được để trống.");
  if (v.includes("/")) throw new Error("Tên lĩnh vực không được có dấu “/”.");
  if (v.startsWith("#") || /^\[.+\]$/.test(v)) throw new Error("Tên không được bắt đầu bằng # hay có dạng [Nhóm] (taxonomy.txt đọc thành chú thích / nhóm).");
  if (sibs(t, parent).some((k) => String(k) !== String(self) && t.nodes[k].name.toLowerCase() === v.toLowerCase())) throw new Error(`Tên “${v}” trùng với một lĩnh vực cùng nhánh.`);
  return v;
}
const need = (t, key) => { if (!t.nodes[key]) throw new Error(`Lĩnh vực ${key} không còn trong cây.`); return t.nodes[key]; };
const put = (t, key, parent, index) => {
  const s = sibs(t, parent);
  s.splice(index == null ? s.length : Math.max(0, Math.min(index, s.length)), 0, key);
  t.nodes[key].parent = parent;
};

/** One operation on a copy of the tree; throws Error(message) when it is not allowed. */
export function applyOp(tree, op) {
  const t = clone(tree);
  if (op.op === "add") {
    if (op.parent != null) need(t, op.parent);
    if (op.parent != null && depthOf(t, op.parent) >= MAX) throw new Error("Không thêm được: cây chỉ có tối đa 3 cấp.");
    t.nodes[op.ref] = { key: op.ref, name: checkName(t, op.name, op.parent ?? null), parent: null, group: null, kids: [] };
    put(t, op.ref, op.parent ?? null, op.index);
  } else if (op.op === "rename") {
    const n = need(t, op.id);
    n.name = checkName(t, op.name, n.parent, op.id);
  } else if (op.op === "move") {
    const n = need(t, op.id), parent = op.parent ?? null;
    const why = canMove(t, op.id, parent);
    if (why) throw new Error(why);
    const s = sibs(t, n.parent);
    s.splice(s.indexOf(op.id) >= 0 ? s.indexOf(op.id) : s.findIndex((k) => String(k) === String(op.id)), 1);
    checkName(t, n.name, parent, op.id);
    put(t, op.id, parent, op.index);
  } else if (op.op === "delete") {
    const n = need(t, op.id);
    const s = sibs(t, n.parent);
    s.splice(s.findIndex((k) => String(k) === String(op.id)), 1);
    for (const k of subtree(tree, op.id)) delete t.nodes[k];
    if (op.to != null && !t.nodes[op.to]) throw new Error("Nơi chuyển sách phải là một lĩnh vực còn lại trong cây.");
  } else if (op.op === "style") {
    const n = need(t, op.id);
    if (n.parent != null) throw new Error("Nhóm, mã và màu chỉ đặt cho lĩnh vực gốc.");
    if (op.color != null && !HEX.test(op.color)) throw new Error("Màu phải có dạng #rrggbb.");
    if (op.code != null && !/^[A-Za-z0-9]{1,8}$/.test(op.code)) throw new Error("Mã chỉ gồm chữ và số, tối đa 8 ký tự.");
    if (op.group != null) n.group = op.group;
    if (op.code != null) n.code = op.code.toUpperCase();
    if (op.color != null) n.color = op.color;
  } else throw new Error(`Thao tác không rõ: ${op.op}`);
  return t;
}

export const applyAll = (base, ops) => ops.reduce(applyOp, base);

/** The pending list with `op` added: naming a field added in this session changes its "add" instead of a new line. */
export function pushOp(ops, op) {
  const at = op.op === "rename" && typeof op.id === "string" ? ops.findIndex((o) => o.op === "add" && o.ref === op.id) : -1;
  return at < 0 ? [...ops, op] : ops.map((o, i) => (i === at ? { ...o, name: op.name } : o));
}

/** What a pending change does, for the "Thay đổi chưa áp dụng" panel: {kind: add|ren|mv|del|style, text, sub}. */
export function describe(before, op) {
  const name = (k) => before.nodes[k]?.name ?? "lĩnh vực mới";
  const where = (k) => (k == null ? "lĩnh vực gốc" : pathOf(before, k).join(" › "));
  if (op.op === "add") return { kind: "add", text: `Thêm “${op.name}”`, sub: `trong ${before.nodes[op.parent] ? where(op.parent) : op.parent == null ? "lĩnh vực gốc" : "nhánh mới"}` };
  if (op.op === "rename") return { kind: "ren", text: `Đổi tên “${name(op.id)}” → “${op.name}”`, sub: "sách, file tóm tắt và file lộ trình đi theo" };
  if (op.op === "move" && before.nodes[op.id] && String(before.nodes[op.id].parent) === String(op.parent ?? null))
    return { kind: "mv", text: `Đổi thứ tự “${name(op.id)}”`, sub: `trong ${where(op.parent ?? null)}` };
  if (op.op === "move") return { kind: "mv", text: `Chuyển “${name(op.id)}”`, sub: `vào ${before.nodes[op.parent] || op.parent == null ? where(op.parent) : "nhánh mới"}` };
  if (op.op === "delete") return { kind: "del", text: `Xoá “${name(op.id)}”`, sub: op.to != null ? `sách chuyển sang ${before.nodes[op.to] ? where(op.to) : "nhánh mới"}` : "không có sách" };
  return { kind: "style", text: `Đổi ${[op.group != null && "nhóm", op.code != null && "mã", op.color != null && "màu"].filter(Boolean).join(", ")} của “${name(op.id)}”`, sub: "" };
}
