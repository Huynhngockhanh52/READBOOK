// Editing the field tree in memory (js/admin/fieldOps.js): the same rules as the server (management/services/fieldtree.py).
import assert from "node:assert/strict";
import { test } from "node:test";
import { applyAll, applyOp, canMove, describe, fromFields, pathOf, pushOp } from "../../src/code/app/web/js/admin/fieldOps.js";

const ROWS = [
  { id: 1, name: "Offensive Security", parent_id: null, grp: "Cybersecurity" },
  { id: 2, name: "Penetration Testing", parent_id: 1, grp: null },
  { id: 3, name: "Offensive Scripting", parent_id: 2, grp: null },
  { id: 4, name: "Web Application Security", parent_id: 1, grp: null },
  { id: 5, name: "AI Agents", parent_id: null, grp: "Artificial Intelligence" },
];
const names = (t, parent = null) => (parent == null ? t.roots : t.nodes[parent].kids).map((k) => t.nodes[k].name);

test("add, rename, move build the tree and keep the base untouched", () => {
  const base = fromFields(ROWS);
  const t = applyAll(base, [
    { op: "add", ref: "n1", parent: 5, name: "Agent Evaluation" },
    { op: "rename", id: 4, name: "Web App Security" },
    { op: "move", id: 5, parent: null, index: 0 },
  ]);
  assert.deepEqual(names(t), ["AI Agents", "Offensive Security"]);
  assert.deepEqual(names(t, 5), ["Agent Evaluation"]);
  assert.deepEqual(pathOf(t, "n1"), ["AI Agents", "Agent Evaluation"]);
  assert.deepEqual(names(base), ["Offensive Security", "AI Agents"]);
  assert.equal(base.nodes[4].name, "Web Application Security");
});

test("moves that break 3 levels or go into their own branch are refused", () => {
  const t = fromFields(ROWS);
  assert.match(canMove(t, 2, 4), /3 cấp/);              // Penetration Testing has a child: 2 + 2 levels
  assert.match(canMove(t, 1, 3), /chính nó/);
  assert.equal(canMove(t, 4, 5), "");
  assert.throws(() => applyOp(t, { op: "move", id: 2, parent: 4 }), /3 cấp/);
  assert.throws(() => applyOp(t, { op: "add", ref: "x", parent: 3, name: "Too deep" }), /3 cấp/);
});

test("names: not empty, no slash, unique among siblings (any case)", () => {
  const t = fromFields(ROWS);
  assert.throws(() => applyOp(t, { op: "rename", id: 4, name: "  " }), /trống/);
  assert.throws(() => applyOp(t, { op: "rename", id: 4, name: "A/B" }), /\//);
  assert.throws(() => applyOp(t, { op: "rename", id: 4, name: "penetration testing" }), /trùng/);
  assert.equal(applyOp(t, { op: "rename", id: 4, name: "Web Application Security" }).nodes[4].name, "Web Application Security");
});

test("delete removes the branch; describe says what each change does", () => {
  const base = fromFields(ROWS);
  const ops = [{ op: "delete", id: 2, to: 4 }, { op: "rename", id: 5, name: "Agentic AI" }, { op: "style", id: 5, color: "#123456" }];
  const t = applyAll(base, ops);
  assert.deepEqual(names(t, 1), ["Web Application Security"]);
  assert.equal(t.nodes[3], undefined);
  assert.match(describe(base, ops[0]).text, /Xoá “Penetration Testing”/);
  assert.match(describe(base, ops[0]).sub, /Web Application Security/);
  assert.match(describe(base, ops[1]).text, /“AI Agents” → “Agentic AI”/);
  assert.throws(() => applyOp(base, { op: "style", id: 2, code: "X" }), /gốc/);
});

test("naming a field added in this session edits its add; a move in the same branch reads as reordering", () => {
  const base = fromFields(ROWS);
  let ops = pushOp([], { op: "add", ref: "n1", parent: 5, name: "Nhánh mới" });
  ops = pushOp(ops, { op: "rename", id: "n1", name: "Agent Evaluation" });
  assert.deepEqual(ops, [{ op: "add", ref: "n1", parent: 5, name: "Agent Evaluation" }]);
  assert.equal(pushOp(ops, { op: "rename", id: 4, name: "X" }).length, 2);
  assert.match(describe(base, { op: "move", id: 5, parent: null, index: 0 }).text, /Đổi thứ tự “AI Agents”/);
  assert.match(describe(base, { op: "move", id: 4, parent: 5 }).text, /Chuyển “Web Application Security”/);
});

test("names that taxonomy.txt would read as a comment or a group are refused", () => {
  const t = fromFields(ROWS);
  assert.throws(() => applyOp(t, { op: "rename", id: 4, name: "# note" }), /#/);
  assert.throws(() => applyOp(t, { op: "add", ref: "x", parent: 5, name: "[Group]" }), /Nhóm/);
});
