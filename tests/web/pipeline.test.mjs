// Trang Pipeline: bảng tiến độ ghép Translate + Slide theo chương, dòng tóm tắt, chương chờ duyệt, lượt đang chạy của
// cuốn, giá trị mặc định của form từ [options] đã nhớ.
import assert from "node:assert/strict";
import { test } from "node:test";
import { blockReason, defaultsFrom, pickedKeys, runFor, stageRows, stageSummary, waitingReview } from "../../src/code/app/web/js/pipeline/status.js";

const tch = (key, steps) => ({ key, title: `C${key}`, steps: { part: false, text: false, md: false, docx: false, done: false, ...steps } });
const sch = (key, steps) => ({ key, steps: { done: false, md: false, sum: false, section: false, pptx: false, pdf: false, ...steps } });

test("rows join Translate and Slide by chapter, in the book's order", () => {
  const rows = stageRows([tch("01", { part: true, text: true, md: true, docx: true }), tch("02", {})],
    [sch("02", { md: true }), sch("01", { md: true, sum: true, section: true, pptx: true, pdf: true })]);
  assert.deepEqual(rows.map((r) => r.key), ["01", "02"]);
  assert.deepEqual(rows[0].cells, { part: true, text: true, md: true, docx: true, done: false,
    smd: true, sum: true, section: true, pptx: true, pdf: true });
  assert.equal(rows[1].cells.smd, true);
  assert.equal(stageRows([tch("03", {})], []).at(0).cells.pdf, false);      // no slide row yet
});

test("the summary counts translated, reviewed, slides and PDF", () => {
  const rows = stageRows([tch("01", { md: true, docx: true, done: true }), tch("02", { md: true }), tch("03", {})],
    [sch("01", { pptx: true, pdf: true })]);
  assert.equal(stageSummary(rows), "Dịch 2/3 · Duyệt 1/3 · Slide 1/3 · PDF 1/3");
  assert.equal(stageSummary([]), "Chưa có chương nào");
});

test("waiting for review: chapters with a DOCX and no approved copy, among the picked ones", () => {
  const rows = stageRows([tch("01", { docx: true, done: true }), tch("02", { docx: true }), tch("03", {})], []);
  assert.deepEqual(waitingReview(rows, []), ["02"]);
  assert.deepEqual(waitingReview(rows, ["01", "03"]), []);
});

test("the run of this book, waiting or running, whatever its kind", () => {
  const run = (id, title, kind = "pipeline") => ({ id, kind, year: "2026", title });
  const snap = { lanes: { ai: { current: run(1, "A"), waiting: [run(2, "B", "slide")] }, quick: { current: null, waiting: [] } } };
  assert.equal(runFor(snap, "2026", "A").id, 1);
  assert.equal(runFor(snap, "2026", "B").id, 2);
  assert.equal(runFor(snap, "2026", "C"), null);
  assert.equal(runFor(null, "2026", "A"), null);
});

test("form defaults come from the book's remembered options", () => {
  assert.deepEqual(defaultsFrom({}, ["base_red", "base_blue"], "base_red"),
    { model: "codex", columns: 1, ocr: false, review: "skip", slide_model: "codex", template: "base_red", pdf: true });
  assert.deepEqual(defaultsFrom({ model: "claude", columns: 2, ocr: true, pipeline_review: "wait", slide_model: "gemini",
    slide_template: "base_blue", pipeline_pdf: false }, ["base_red", "base_blue"], "base_red"),
  { model: "claude", columns: 2, ocr: true, review: "wait", slide_model: "gemini", template: "base_blue", pdf: false });
  assert.equal(defaultsFrom({ model: "gpt", slide_template: "gone" }, ["base_red"], "base_red").model, "codex");
  assert.equal(defaultsFrom({ slide_template: "gone" }, ["base_red"], "base_red").template, "base_red");
});

test("picked chapters are only those still in the book; the run is blocked with a reason", () => {
  const chapters = [{ key: "01" }, { key: "02" }];
  assert.deepEqual(pickedKeys({ all: true, keys: ["01"] }, chapters), []);
  assert.deepEqual(pickedKeys({ all: false, keys: ["02", "13"] }, chapters), ["02"]);
  const free = { all: false, keys: ["13"] };                       // the only ticked chapter was split away
  assert.equal(blockReason(free, chapters, null, true), "Chọn ít nhất một chương.");
  assert.equal(blockReason({ all: true, keys: [] }, chapters, null, false), "Đang đọc hàng đợi…");
  assert.equal(blockReason({ all: true, keys: [] }, [], null, true), "Cuốn này chưa có chương nào.");
  assert.match(blockReason({ all: true, keys: [] }, chapters, { kind: "pipeline" }, true), /đang có lượt/);
  assert.equal(blockReason({ all: false, keys: ["01"] }, chapters, null, true), "");
});
