// Where a book of Translate / Slide stands (js/parts/progress.js), for the "Tình trạng" filter of the two lists.
import assert from "node:assert/strict";
import { test } from "node:test";
import { STAGES, stageOf } from "../../src/code/app/web/js/parts/progress.js";

test("translate: not started, translating, translated, approved", () => {
  const b = (md, done, n = 10) => ({ chapters: n, counts: { part: n, text: n, md, docx: md, done } });
  assert.equal(stageOf("translate", b(0, 0)), "new");
  assert.equal(stageOf("translate", b(4, 0)), "doing");
  assert.equal(stageOf("translate", b(10, 3)), "made");
  assert.equal(stageOf("translate", b(10, 10)), "done");
  assert.deepEqual(Object.keys(STAGES.translate), ["new", "doing", "made", "done"]);
});

test("slide: no slide, some chapters, every chapter viewable; broken rows have no stage", () => {
  const b = (pdf, n = 8) => ({ chapters: n, counts: { done: n, pptx: pdf, pdf } });
  assert.equal(stageOf("slide", b(0)), "new");
  assert.equal(stageOf("slide", b(3)), "doing");
  assert.equal(stageOf("slide", b(8)), "done");
  assert.equal(stageOf("slide", { error: "x" }), null);
});
