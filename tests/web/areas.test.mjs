// Thanh chức năng theo loại tài khoản (Account): admin đủ 5 thẻ, tài khoản lớp theo quyền Đọc / Slide, viewer chỉ Management.
import assert from "node:assert/strict";
import { test } from "node:test";
import { areasFor } from "../../src/code/app/web/js/shell/areas.js";

const admin = { role: "admin", kind: "admin", learn: true, lecture: true, pptx: true };
const viewer = { role: "viewer", kind: "viewer", learn: false, lecture: false, pptx: false };
const cls = (learn, lecture) => ({ role: "viewer", kind: "class", learn, lecture, pptx: false });

test("admin sees the five big functions", () => {
  assert.deepEqual(areasFor(admin), ["management", "translate", "slide", "pipeline", "terminology", "account"]);
});

test("a viewer only has Management", () => {
  assert.deepEqual(areasFor(viewer), ["management"]);
  assert.deepEqual(areasFor(null), ["management"]);
});

test("a class account follows its Đọc / Slide switches", () => {
  assert.deepEqual(areasFor(cls(true, true)), ["management", "translate", "slide"]);
  assert.deepEqual(areasFor(cls(false, true)), ["management", "slide"]);
  assert.deepEqual(areasFor(cls(false, false)), ["management"]);
});

