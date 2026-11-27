// Thanh chức năng theo loại tài khoản (Account): admin đủ 5 thẻ, tài khoản lớp theo quyền Đọc / Slide, viewer chỉ Management.
import assert from "node:assert/strict";
import { test } from "node:test";
import { areasFor, startArea } from "../../src/code/app/web/js/shell/areas.js";

const admin = { role: "admin", kind: "admin", learn: true, lecture: true, pptx: true };
const viewer = { role: "viewer", kind: "viewer", learn: false, lecture: false, pptx: false };
const cls = (learn, lecture) => ({ role: "viewer", kind: "class", learn, lecture, pptx: false });

test("admin sees the five big functions", () => {
  assert.deepEqual(areasFor(admin), ["management", "translate", "slide", "pipeline", "terminology", "account"]);
});

test("a viewer only has Management", () => {
  assert.deepEqual(areasFor(viewer), ["management"]);
  assert.deepEqual(areasFor(null), ["management"]);
  assert.equal(startArea(viewer, "translate"), "management");
});

test("a class account follows its Đọc / Slide switches", () => {
  assert.deepEqual(areasFor(cls(true, true)), ["management", "translate", "slide"]);
  assert.deepEqual(areasFor(cls(false, true)), ["management", "slide"]);
  assert.deepEqual(areasFor(cls(false, false)), ["management"]);
  assert.equal(startArea(cls(false, true), "translate"), "slide");        // Đọc was turned off since last time
});

test("a class account starts on Translate the first time, then where it was", () => {
  assert.equal(startArea(cls(true, true), null), "translate");
  assert.equal(startArea(cls(true, true), "slide"), "slide");
  assert.equal(startArea(cls(true, true), "account"), "translate");      // left by the admin in the same browser
  assert.equal(startArea(cls(false, false), null), "management");
  assert.equal(startArea(admin, "account"), "account");
  assert.equal(startArea(admin, null), "management");
});
