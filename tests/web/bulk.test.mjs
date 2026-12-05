// Changes for many books at once (js/components/bulkOps.js): add a tag, add a field (max 5), level, publication.
import assert from "node:assert/strict";
import { test } from "node:test";
import { bulkChanges } from "../../src/code/app/web/js/components/bulkOps.js";

const book = (over = {}) => ({ id: 1, tags: ["LLM"], field_ids: [3], level: "co_ban", pub: null, marker: null, ...over });

test("a tag or a field is added once; already there means nothing to do", () => {
  assert.deepEqual(bulkChanges(book(), "tag", " RAG "), { tags: ["LLM", "RAG"] });
  assert.equal(bulkChanges(book(), "tag", "llm"), null);
  assert.deepEqual(bulkChanges(book(), "field", 7, 5), { field_ids: [3, 7] });
  assert.equal(bulkChanges(book(), "field", 3, 5), null);
});

test("a book that already has 5 fields is skipped with a reason", () => {
  assert.deepEqual(bulkChanges(book({ field_ids: [1, 2, 3, 4, 5] }), "field", 9, 5), { skip: "đủ 5 lĩnh vực" });
});

test("level and publication are set only when they change", () => {
  assert.deepEqual(bulkChanges(book(), "level", "nang_cao"), { level: "nang_cao" });
  assert.equal(bulkChanges(book(), "level", "co_ban"), null);
  assert.deepEqual(bulkChanges(book(), "pub", "draft"), { pub: "draft" });
  assert.equal(bulkChanges(book({ pub: "draft" }), "pub", "draft"), null);
  assert.throws(() => bulkChanges(book(), "nope", 1), /không rõ/);
});
