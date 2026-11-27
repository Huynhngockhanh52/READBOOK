// Mục lục chương của thẻ Đọc: ký hiệu ngắn bên trái, tên chương không lặp lại "Chapter 3:".
import assert from "node:assert/strict";
import { test } from "node:test";
import { tocEntry } from "../../src/code/app/web/js/translate/toc.js";

test("numbered chapters show their number once", () => {
  assert.deepEqual(tocEntry({ key: "03", title: "Chapter 3: Building the Context-Aware Multi-Agent System" }),
    { mark: "03", title: "Building the Context-Aware Multi-Agent System" });
  assert.deepEqual(tocEntry({ key: "01", title: "Chapter 1. Getting Started with RAG" }), { mark: "01", title: "Getting Started with RAG" });
  assert.deepEqual(tocEntry({ key: "02", title: "Chương 2 – Nền tảng" }), { mark: "02", title: "Nền tảng" });
  assert.deepEqual(tocEntry({ key: "02", title: "Chapter 5: Another number" }), { mark: "02", title: "Chapter 5: Another number" });
  assert.deepEqual(tocEntry({ key: "03", title: "Chapter 3" }), { mark: "03", title: "Chapter 3" });   // nothing left: keep
});

test("appendices show their letter; other parts have no mark", () => {
  assert.deepEqual(tocEntry({ key: "appendix_a", title: "Appendix A: Context Engine Reference Guide" }),
    { mark: "A", title: "Context Engine Reference Guide" });
  assert.deepEqual(tocEntry({ key: "preface", title: "Preface" }), { mark: "", title: "Preface" });
  assert.deepEqual(tocEntry({ key: "why_subscribe", title: "" }), { mark: "", title: "why_subscribe" });
});
