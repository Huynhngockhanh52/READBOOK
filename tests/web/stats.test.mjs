// Numbers of the Management overview (js/admin/stats.js).
import test from "node:test";
import assert from "node:assert/strict";
import { libraryStats, pubGuess, yearBuckets } from "../../src/code/app/web/js/admin/stats.js";

const book = (o) => ({ files: [{ format: "pdf" }], marker: null, level: "trung_cap", status: "chua_doc", year: 2024, summary: "x", meta_by: "claude", ...o });

test("publication is guessed from the file-name marker until it is set", () => {
  assert.equal(pubGuess({ marker: "MEAP" }), "draft");
  assert.equal(pubGuess({ marker: "chưa xong" }), "draft");
  assert.equal(pubGuess({ marker: "non" }), "draft");
  assert.equal(pubGuess({ marker: "paper" }), "paper");
  assert.equal(pubGuess({ marker: "tham khảo" }), "pub");
  assert.equal(pubGuess({ marker: "MEAP", pub: "pub" }), "pub");
});

test("formats, summaries, levels, hand edits, publication", () => {
  const s = libraryStats([
    book({}), book({ files: [{ format: "epub" }] }), book({ files: [{ format: "pdf" }, { format: "epub" }], level: null, summary: null }),
    book({ marker: "MEAP", meta_by: "ban", level: "co_ban" }), book({ marker: "paper", level: "nang_cao" }),
  ]);
  assert.equal(s.total, 5);
  assert.deepEqual(s.formats, { pdf: 3, epub: 1, both: 1 });
  assert.equal(s.summarized, 4); assert.equal(s.leveled, 4); assert.equal(s.edited, 1);
  assert.deepEqual(s.levels, { co_ban: 1, trung_cap: 2, nang_cao: 1, none: 1 });
  assert.deepEqual(s.pub, { pub: 3, draft: 1, paper: 1 });
});

test("years: old books in one bucket, then one per year up to the newest", () => {
  const b = yearBuckets([2010, 2016, 2018, 2020, 2020, null], 2018);
  assert.deepEqual(b, [["≤2017", 2], ["2018", 1], ["2019", 0], ["2020", 2]]);
});

test("table-of-contents states are counted when given", () => {
  const s = libraryStats([book({ id: 1 }), book({ id: 2 }), book({ id: 3 })], new Map([[1, "approved"], [2, "bad"]]));
  assert.deepEqual(s.toc, { approved: 1, draft: 0, bad: 1, new: 1 });
});
