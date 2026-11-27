// Trang Account, tab "Cấp chương": dòng tóm tắt, tập chương đã tick ↔ thân request, trạng thái một cuốn, tìm theo tên
// sách hoặc chương (không dấu), lọc Đã cấp / Chưa cấp theo bản chưa lưu, đếm thêm/bớt, đoạn Shift.
import assert from "node:assert/strict";
import { test } from "node:test";
import { bookState, chosenText, diffOf, grantText, idOf, liveSet, nextPending, pickedSet, rangeOf, saveMessage, setMany, shiftRange, shownBooks, toPayload } from "../../src/code/app/web/js/account/picks.js";

test("the summary of what an account may see", () => {
  assert.equal(grantText(0, 0), "Chưa cấp");
  assert.equal(grantText(2, 7), "2 sách, 7 chương");
  assert.equal(grantText(1, 1), "1 sách, 1 chương");
});

test("picked chapters go back to the request unchanged, even with odd book names", () => {
  const chapters = [
    { year: "2024", title: "X", key: "01" },
    { year: "2024", title: "C/C++ & Tips' v1.0", key: "_00" },
    { year: "unknown", title: "Sách \"lạ\"", key: "02" },
  ];
  assert.deepEqual(toPayload(pickedSet(chapters)), { chapters });
  assert.equal(pickedSet([...chapters, chapters[0]]).size, 3);
});

test("a book is all, some or none picked", () => {
  const book = { year: "2024", title: "X", chapters: [{ key: "01" }, { key: "02" }] };
  const set = (keys) => pickedSet(keys.map((key) => ({ year: "2024", title: "X", key })));
  assert.equal(bookState(book, set(["01", "02"])), "all");
  assert.equal(bookState(book, set(["02"])), "some");
  assert.equal(bookState(book, set([])), "none");
  assert.equal(bookState({ ...book, chapters: [] }, set([])), "none");
});

const RAG = { year: "2026", title: "Hands-On RAG", chapters: [
  { key: "01", title: "Introduction to RAG", read: true, slide: true },
  { key: "03", title: "Scaling Your RAG Stack", read: false, slide: false },
] };
const VI = { year: "2025", title: "Sách tiếng Việt", chapters: [{ key: "01", title: "Giới thiệu chung", read: true, slide: false }] };
const keysOf = (rows) => rows.map((r) => `${r.book.title}:${r.chapters.map((c) => c.key).join(",")}:${r.hit}`);

test("search finds chapters by title without accents, book shown with only the hits", () => {
  const none = () => false;
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "scaling", "all", none)), ["Hands-On RAG:03:true"]);
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "hands on", "all", none)), ["Hands-On RAG:01,03:false"]);
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "gioi thieu", "all", none)), ["Sách tiếng Việt:01:true"]);
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "sach tieng", "all", none)), ["Sách tiếng Việt:01:false"]);
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "  ", "all", none)), ["Hands-On RAG:01,03:false", "Sách tiếng Việt:01:false"]);
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "03", "all", none)), ["Hands-On RAG:03:true"]);     // by chapter key too
});

test("granted / missing filter follows the unsaved picks", () => {
  const has = (id) => id === idOf("2026", "Hands-On RAG", "01");
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "", "granted", has)), ["Hands-On RAG:01:false"]);   // VI has nothing: gone
  assert.deepEqual(keysOf(shownBooks([RAG, VI], "", "missing", has)), ["Hands-On RAG:03:false", "Sách tiếng Việt:01:false"]);
  assert.deepEqual(keysOf(shownBooks([RAG], "scaling", "granted", has)), []);
});

test("diff counts adds and removals", () => {
  assert.deepEqual(diffOf(new Set(["a", "b"]), new Set(["b", "c", "d"])), { add: 2, del: 1 });
  assert.deepEqual(diffOf(new Set(["a"]), new Set(["a"])), { add: 0, del: 0 });
});

test("shift range is the shown chapters between two clicks, either direction", () => {
  const keys = ["01", "02", "03", "04"];
  assert.deepEqual(rangeOf(keys, "03", "01"), ["01", "02", "03"]);
  assert.deepEqual(rangeOf(keys, "02", "04"), ["02", "03", "04"]);
  assert.deepEqual(rangeOf(keys, null, "02"), ["02"]);
  assert.deepEqual(rangeOf(keys, "09", "02"), ["02"]);                      // first click no longer shown
});

test("book state counts only the given chapters; setMany adds or removes", () => {
  const book = { year: "2024", title: "X", chapters: [{ key: "01" }, { key: "02" }] };
  const set = new Set();
  setMany(set, [idOf("2024", "X", "01")], true);
  assert.equal(bookState(book, set, ["01"]), "all");
  assert.equal(bookState(book, set), "some");
  setMany(set, [idOf("2024", "X", "01"), idOf("2024", "X", "02")], true);
  assert.equal(bookState(book, set), "all");
  setMany(set, [idOf("2024", "X", "02")], false);
  assert.equal(bookState(book, set, ["02"]), "none");
});

test("Shift range under a filter: the anchor may have left the list, hidden chapters stay untouched", () => {
  const all = ["01", "02", "03", "04"];
  // "Chưa cấp": 01 was ticked by the first click and is no longer shown
  assert.deepEqual(shiftRange(all, ["02", "03", "04"], "01", "04"), ["01", "02", "03", "04"]);
  // a search hides 02: it is not touched
  assert.deepEqual(shiftRange(all, ["01", "03", "04"], "01", "04"), ["01", "03", "04"]);
  assert.deepEqual(shiftRange(all, all, null, "03"), ["03"]);
});

test("one message after saving: what was saved and every class that failed", () => {
  assert.deepEqual(saveMessage(2, []), { text: "Đã lưu 2 lớp.", error: false });
  assert.deepEqual(saveMessage(1, ["lop-b: Không có tài khoản này"]),
    { text: "Đã lưu 1 lớp. Không lưu được: lop-b: Không có tài khoản này", error: true });
  assert.deepEqual(saveMessage(0, ["a: x", "b: y"]), { text: "Không lưu được: a: x; b: y", error: true });
});

test("after a save, ticks made while it was on the way are kept", () => {
  const sent = new Set(["a", "b"]);
  assert.deepEqual([...nextPending(new Set(["a", "b"]), sent, ["a", "b"])], ["a", "b"]);   // nothing changed meanwhile
  assert.deepEqual([...nextPending(new Set(["a", "b", "c"]), sent, ["a", "b"])].sort(), ["a", "b", "c"]);  // c ticked meanwhile
});

test("kept unsaved ticks drop chapters that are no longer in the catalog", () => {
  const cat = [{ year: "2026", title: "X", chapters: [{ key: "01" }] }];
  const set = new Set([idOf("2026", "X", "01"), idOf("2026", "Old", "01"), idOf("2026", "X", "99")]);
  assert.deepEqual([...liveSet(set, cat)], [idOf("2026", "X", "01")]);
});

test("the head line of a class", () => {
  assert.equal(chosenText(new Set()), "chưa chọn chương nào");
  assert.equal(chosenText(new Set([idOf("2026", "X", "01"), idOf("2026", "X", "02"), idOf("2026", "Y", "01")])), "đang chọn 2 sách, 3 chương");
});
