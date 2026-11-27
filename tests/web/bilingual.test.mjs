// Chế độ Song ngữ của thẻ Đọc: ghép heading Việt – Anh và cắt hai bên thành các hàng.
// node --test tests/web   (pytest chạy file này qua tests/translate/test_markdown_js.py)
import assert from "node:assert/strict";
import { test } from "node:test";
import { blocks } from "../../src/code/app/web/js/translate/markdown.js";
import { alignHeadings, headingScore, outline, pairSections } from "../../src/code/app/web/js/translate/bilingual.js";

/** A chapter: each heading followed by one paragraph of the same length, so positions spread evenly. */
const chapter = (...heads) => blocks(heads.map((t, i) => `${t}\n\nĐoạn văn số ${i} có độ dài vừa phải.`).join("\n\n"), {});
const heads = (...titles) => outline(chapter(...titles));

test("outline finds headings, their level, plain text and relative position", () => {
  const out = outline(blocks("# Chương **1** &\n\nĐoạn một.\n\n## B\n\n```\n# not a heading\n```", {}));
  assert.deepEqual(out.map(({ block, level, text }) => ({ block, level, text })),
    [{ block: 0, level: 1, text: "Chương 1 &" }, { block: 2, level: 2, text: "B" }]);
  assert.equal(out[0].pos, 0);
  assert.ok(out[1].pos > 0.3 && out[1].pos < 1);
});

test("numbers: the same section pairs; Figure 1-1 never pairs with section 1.1", () => {
  const vi = heads("# Chương 1. Bắt đầu với RAG", "## 1.1 Xác định các trường hợp sử dụng");
  const en = heads("# Chapter 1. Getting Started with RAG", "# Figure 1-1. A RAG chatbot", "## 1.1 Identifying High-Value Use Cases");
  assert.equal(headingScore(vi[1], en[1]), -Infinity);
  assert.deepEqual(alignHeadings(vi, en), [[0, 0], [1, 2]]);
});

test("repeated Problem / Solution headings pair in order, never across sections", () => {
  const vi = heads("## 1.1 Chọn IDE", "### Vấn đề", "### Giải pháp", "## 1.2 Lưu secret", "### Vấn đề", "### Giải pháp");
  const en = heads("## 1.1 Choosing an IDE", "### Problem", "### Solution", "### Figure 1-3. Copilot",
    "## 1.2 Storing Secrets", "### Problem", "### Solution");
  assert.deepEqual(alignHeadings(vi, en), [[0, 0], [1, 1], [2, 2], [3, 4], [4, 5], [5, 6]]);
});

test("kept English terms pair headings without numbers", () => {
  const vi = heads("# Tổng quan", "## Khởi tạo Pinecone index", "## Định nghĩa các agent");
  const en = heads("# Overview", "## Initializing the Pinecone index", "## Defining the agents");
  assert.deepEqual(alignHeadings(vi, en), [[0, 0], [1, 1], [2, 2]]);
});

test("equal gaps between paired headings are paired in order; unequal gaps are not", () => {
  const vi = heads("# Giai đoạn 1: Chuẩn bị", "## Cài đặt và thiết lập", "## Khởi tạo Pinecone index");
  const en = heads("# Phase 1: Preparation", "## Installation and setup", "## Initializing the Pinecone index");
  assert.ok(headingScore(vi[1], en[1]) < 1.5);                   // nothing in common but the position
  assert.deepEqual(alignHeadings(vi, en), [[0, 0], [1, 1], [2, 2]]);

  const vi2 = heads("# Giai đoạn 1", "## Cài đặt", "## Cấu hình", "## Khởi tạo Pinecone index");
  const en2 = heads("# Phase 1", "## Installation", "## Initializing the Pinecone index");
  assert.deepEqual(alignHeadings(vi2, en2), [[0, 0], [3, 2]]);
});

test("rows keep every block exactly once and in order; paired headings start rows on both sides", () => {
  const vi = blocks("Lời dẫn.\n\n# Chương 2\n\nA\n\n## 2.1 Mục\n\nB\n\n### Vấn đề\n\nC\n\nD", {});
  const en = blocks("# 2\n\n# Building Things\n\nA\n\nA2\n\n## 2.1 Section\n\nB\n\n### Note\n\n### Problem\n\nC", {});
  const rows = pairSections(vi, en);
  const anyLevel = (b) => b.replace(/^<h[1-6]>([^]*)<\/h[1-6]>$/, "<h>$1</h>");   // English headings are re-levelled
  assert.deepEqual(rows.flatMap((r) => r.vi), vi);
  assert.deepEqual(rows.flatMap((r) => r.en).map(anyLevel), en.map(anyLevel));
  assert.deepEqual(rows.map((r) => [r.vi[0], r.en[0]]), [
    ["<p>Lời dẫn.</p>", undefined],                       // before the first pair: only the Vietnamese side has text
    ["<h1>Chương 2</h1>", "<h1>2</h1>"],                  // "Building Things" has no partner: stays in this row
    ["<h2>2.1 Mục</h2>", "<h2>2.1 Section</h2>"],         // "Note" has no partner: stays in this row
    ["<h3>Vấn đề</h3>", "<h3>Problem</h3>"],
  ]);
});

test("no headings, or nothing in common: one row with everything", () => {
  const vi = blocks("Một.\n\nHai.", {});
  const en = blocks("One.\n\nTwo.\n\nThree.", {});
  assert.deepEqual(pairSections(vi, en), [{ vi, en }]);
  assert.deepEqual(pairSections([], en), [{ vi: [], en }]);
  assert.deepEqual(pairSections([], []), []);
});

test("English headings take the level of their Vietnamese partner; unpaired ones sit one level below", () => {
  const vi = blocks("# Chương 3. Tiêu đề\n\nA\n\n### Các hàm hỗ trợ cho chunking và embedding\n\nB", {});
  const en = blocks("# 3\n\n# Building Things\n\nA\n\n# Helper functions for chunking and embedding\n\nB", {});
  assert.deepEqual(pairSections(vi, en).map((r) => r.en.filter((b) => b.startsWith("<h"))), [
    ["<h1>3</h1>", "<h2>Building Things</h2>"],
    ["<h3>Helper functions for chunking and embedding</h3>"],
  ]);
});

test("equal gaps are not filled with headings far apart in the chapter", () => {
  const long = "Đoạn dài. ".repeat(80), short = "Ngắn.";
  const vi = outline(blocks(`## 1.1 Giới thiệu\n\n${short}\n\n## Một số lưu ý\n\n${long}\n\n## 1.2 Kết luận\n\n${short}`, {}));
  const en = outline(blocks(`## 1.1 Intro\n\n${long}\n\n## Figure 1-1 Pipeline\n\n${short}\n\n## 1.2 Conclusion\n\n${short}`, {}));
  assert.ok(vi[1].pos < 0.1 && en[1].pos > 0.8);
  assert.deepEqual(alignHeadings(vi, en), [[0, 0], [2, 2]]);
});
