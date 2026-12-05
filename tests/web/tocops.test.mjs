// Editing a table of contents in memory (js/admin/tocOps.js): indent / outdent within 3 levels, move a block,
// merge with the next row, change the kind.
import test from "node:test";
import assert from "node:assert/strict";
import { indent, mergeDown, move, setKind, insertAfter, removeRows } from "../../src/code/app/web/js/admin/tocOps.js";

const rows = () => [
  { level: 1, kind: "chuong", title: "A", page: 1 }, { level: 2, kind: "muc", title: "A.1", page: 2 },
  { level: 1, kind: "chuong", title: "B", page: 5 }, { level: 1, kind: "chuong", title: "C", page: 9 }];

test("indent and outdent stay within 1..3 and switch chương / mục", () => {
  let r = indent(rows(), [2], 1);
  assert.equal(r[2].level, 2); assert.equal(r[2].kind, "muc");
  r = indent(indent(indent(r, [2], 1), [2], 1), [2], 1);
  assert.equal(r[2].level, 3);
  r = indent(r, [2], -5);
  assert.equal(r[2].level, 1); assert.equal(r[2].kind, "chuong");
  assert.equal(rows()[2].level, 1, "the input is not changed");
});

test("bỏ qua and phụ lục keep their kind when indented", () => {
  const r = indent([{ level: 1, kind: "phu_luc", title: "X", page: null }], [0], 1);
  assert.equal(r[0].kind, "phu_luc");
});

test("move a block of selected rows up and down", () => {
  const r = move(rows(), [2, 3], -1);
  assert.deepEqual(r.rows.map((x) => x.title), ["A", "B", "C", "A.1"]);
  assert.deepEqual(r.sel, [1, 2]);
  assert.equal(move(rows(), [0], -1).rows[0].title, "A", "cannot go above the top");
});

test("merge with the next row joins the titles and takes the next page", () => {
  const r = mergeDown([{ level: 1, kind: "chuong", title: "1", page: 9 }, { level: 1, kind: "chuong", title: "Intro", page: 10 }], 0);
  assert.deepEqual(r, [{ level: 1, kind: "chuong", title: "1. Intro", page: 10 }]);
});

test("insert, remove, set kind", () => {
  let r = insertAfter(rows(), 1);
  assert.equal(r.length, 5); assert.equal(r[2].level, 2); assert.equal(r[2].title, "Mục mới");
  r = removeRows(r, [2, 0]);
  assert.deepEqual(r.map((x) => x.title), ["A.1", "B", "C"]);
  r = setKind(r, [0], "bo_qua");
  assert.equal(r[0].kind, "bo_qua");
});
