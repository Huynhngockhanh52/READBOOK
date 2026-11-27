// Hàng đợi chung: mỗi lượt ghi rõ trang nào xếp (Dịch / Slide), cuốn nào, bước nào, chương nào.
import assert from "node:assert/strict";
import { test } from "node:test";
import { resultText, runName } from "../../src/code/app/web/js/queue.js";

test("translate runs read as before, with the page in front", () => {
  assert.equal(runName({ kind: "translate", title: "X", steps: "34", keys: ["01", "02"], model: "codex", options: {} }),
    "Dịch · X · bước 34 · chương 01, 02 · codex");
  assert.equal(runName({ kind: "translate", title: "X", steps: "12", keys: [], model: "codex", options: {} }),
    "Dịch · X · bước 12 · cả cuốn");                      // no AI step: the model does not matter
});

test("slide runs name the template; the model only when an AI step runs", () => {
  assert.equal(runName({ kind: "slide", title: "X", steps: "45", keys: ["03"], model: "codex", options: { template: "base_red" } }),
    "Slide · X · bước 45 · chương 03 · base_red");
  assert.equal(runName({ kind: "slide", title: "X", steps: "12345", keys: [], model: "claude", options: { template: "base_blue" } }),
    "Slide · X · bước 12345 · cả cuốn · claude · base_blue");
  assert.equal(runName({ kind: "slide", title: "X", steps: "5", keys: ["01"], model: "codex", options: {} }),
    "Slide · X · bước 5 · chương 01");
  // step 5 only exports the PPTX as it is: the template plays no part, so it is not shown
  assert.equal(runName({ kind: "slide", title: "X", steps: "5", keys: ["02"], model: "codex", options: { template: "base_red" } }),
    "Slide · X · bước 5 · chương 02");
});

test("a pipeline run reads as one line too", () => {
  assert.equal(runName({ kind: "pipeline", title: "X", steps: "all", keys: [], model: "codex", options: { template: "base_red" } }),
    "Pipeline · X · cả cuốn · dịch codex · slide codex · base_red");
  assert.equal(runName({ kind: "pipeline", title: "X", steps: "all", keys: ["01"], model: "claude", options: {} }),
    "Pipeline · X · chương 01 · dịch claude · slide codex");
});

test("a pipeline run that stopped to wait for review reads 'Chờ duyệt', not 'Xong'", () => {
  assert.equal(resultText({ result: "done", lines: ["10:00:01  [CHỜ DUYỆT] 2 chương chưa duyệt: 01, 02."] }), "Chờ duyệt");
  assert.equal(resultText({ result: "done", lines: ["10:00:01  [XONG] Pipeline đã chạy hết cuốn."] }), "Xong");
  assert.equal(resultText({ result: "quota", lines: [] }), "Hết quota");
});

test("a terminology run names its field and steps", () => {
  assert.equal(runName({ kind: "term", title: "Thuật ngữ", steps: "12", keys: [], model: "codex", options: { scope_name: "AI Agents" } }),
    "Thuật ngữ · AI Agents · bước 12");
  assert.equal(runName({ kind: "term", title: "Thuật ngữ", steps: "1", keys: ["A", "B"], model: "codex", options: {} }),
    "Thuật ngữ · cả thư viện · bước 1 · 2 cuốn");
});
