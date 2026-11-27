// Trang Slide, thẻ Xử lý: ô trạng thái từng bước, chương chọn sẵn, câu hỏi trước khi làm lại, khác template.
import assert from "node:assert/strict";
import { test } from "node:test";
import { canSlide, cellOf, defaultPicks, failReason, otherTemplate, redoWarning, runOutcome, when } from "../../src/code/app/web/js/slide/status.js";

const ch = (key, steps, extra = {}) => ({ key, steps: { done: false, md: false, sum: false, section: false, pptx: false, pdf: false, ...steps }, pdf_stale: false, template: null, ...extra });

test("the PDF cell has three states: yes, older than the PPTX, none", () => {
  assert.equal(cellOf(ch("01", { pptx: true, pdf: true }), "pdf").mark, "✓");
  const stale = cellOf(ch("01", { pptx: true, pdf: true }, { pdf_stale: true }), "pdf");
  assert.equal(stale.mark, "⟳");
  assert.equal(stale.cls, "stale");
  assert.equal(cellOf(ch("01", {}), "pdf").mark, "–");
  assert.equal(cellOf(ch("01", { done: true }), "done").cls, "yes");
});

test("picked by default: approved chapters whose PDF is missing or stale", () => {
  const chapters = [ch("01", { done: true, pdf: true }), ch("02", { done: true }), ch("03", {}),
    ch("04", { done: true, pdf: true }, { pdf_stale: true })];
  assert.deepEqual(defaultPicks(chapters), ["02", "04"]);
});

test("redo asks first only for steps that overwrite hand edits (2-4)", () => {
  assert.equal(redoWarning(["01", "02"], "12345"),
    "Làm lại bước 2, 3, 4 cho chương 01, 02? Bản cũ được chép vào slide/_old/ trước khi ghi đè.");
  assert.equal(redoWarning([], "45"), "Làm lại bước 4 cho mọi chương đã duyệt? Bản cũ được chép vào slide/_old/ trước khi ghi đè.");
  assert.equal(redoWarning(["01"], "15"), null);
});

test("a chapter built with another template is flagged; unknown templates are not", () => {
  assert.equal(otherTemplate(ch("01", { pptx: true }, { template: "base_blue" }), "base_red"), true);
  assert.equal(otherTemplate(ch("01", { pptx: true }, { template: "base_red" }), "base_red"), false);
  assert.equal(otherTemplate(ch("01", { pptx: true }), "base_red"), false);
  assert.equal(otherTemplate(ch("01", {}, { template: "base_blue" }), "base_red"), false);
});

test("times read as day/month hour:minute", () => {
  assert.equal(when(new Date(2026, 10, 16, 9, 5).getTime() / 1000), "16/11 09:05");
  assert.equal(when(null), "");
});

test("a chapter can get slides from its approved DOCX or, not approved yet, from docx/", () => {
  assert.equal(canSlide(ch("01", { done: true }, { source: "done" })), true);
  assert.equal(canSlide(ch("02", {}, { source: "docx" })), true);
  assert.equal(canSlide(ch("03", {}, { source: null })), false);
});

test("not approved chapters are never picked by default (each AI run is a deliberate tick)", () => {
  assert.deepEqual(defaultPicks([ch("01", { done: true }, { source: "done" }), ch("02", {}, { source: "docx" })]), ["01"]);
});

test("an export failure names the chapter's own error, not the run summary", () => {
  const lines = ["Sách : X (1/2 chương)", "  [01] lỗi: PowerPoint đang mở một bản trình chiếu khác", "Tổng: 0 xong, 1 lỗi"];
  assert.equal(failReason(lines, "01"), "lỗi: PowerPoint đang mở một bản trình chiếu khác");
  assert.equal(failReason(["[LỖI] Không có file PPTX"], "01"), "[LỖI] Không có file PPTX");      // no chapter line
  assert.equal(failReason([], "01"), "");
});

test("failReason reads the queue's real lines (clock first)", () => {
  const lines = ["19:15:50    Sách : X (1/2 chương)", "19:15:51    [01] lỗi: PowerPoint đang mở", "19:15:51    Tổng: 1 lỗi | 1s | mã thoát 1"];
  assert.equal(failReason(lines, "01"), "lỗi: PowerPoint đang mở");
  assert.equal(failReason(["19:15:51    Tổng: 1 lỗi | 1s"], "01"), "Tổng: 1 lỗi | 1s");
});

test("a run stopped and resumed is still going: its 'stopped' record is not the end", () => {
  const lanes = (waiting = [], current = null) => ({ ai: { current: null, waiting: [] }, quick: { current, waiting } });
  const stopped = { id: 5, result: "stopped" };
  assert.equal(runOutcome({ lanes: lanes([{ id: 5 }]), done: [stopped] }, 5), null);          // queued again
  assert.equal(runOutcome({ lanes: lanes([], { id: 5 }), done: [stopped] }, 5), null);        // running again
  assert.equal(runOutcome({ lanes: lanes(), done: [stopped] }, 5), stopped);                  // stopped for good
  const ok = { id: 5, result: "done" };
  assert.equal(runOutcome({ lanes: lanes(), done: [ok, stopped] }, 5), ok);                   // the latest record
  assert.equal(runOutcome({ lanes: lanes(), done: [] }, 5), null);
});
