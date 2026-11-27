// Account, tab "Cấp chương": the pure part (tests/web/accountgrants.test.mjs). A chapter is the JSON of
// [year, title, key], since book names may hold "/" or quotes; a class's picks are a Set of those.
import { fold } from "../utils.js";

export function grantText(books, chapters) {
  return chapters ? `${books} sách, ${chapters} chương` : "Chưa cấp";
}

export const idOf = (year, title, key) => JSON.stringify([year, title, key]);

export function pickedSet(chapters) {
  return new Set(chapters.map((c) => idOf(c.year, c.title, c.key)));
}

export function toPayload(set) {
  return { chapters: [...set].map((s) => { const [year, title, key] = JSON.parse(s); return { year, title, key }; }) };
}

/** "all" / "some" / "none" of the chapters `keys` of `book` (default: every chapter of it) are in `set`. */
export function bookState(book, set, keys = book.chapters.map((c) => c.key)) {
  const n = keys.filter((k) => set.has(idOf(book.year, book.title, k))).length;
  return n && n === keys.length ? "all" : n ? "some" : "none";
}

// accents, case and punctuation do not matter: "hands on" finds "Hands-On", "gioi thieu" finds "Giới thiệu"
const norm = (text) => fold(text).replace(/[^a-z0-9]+/g, " ").trim();

/** The books to show and, for each, its chapters to show. `query` matches the book title (whole book) or a chapter
 * "<key> <title>" (only those chapters, `hit` = true: open the book). `mode` "granted" / "missing" keeps the chapters
 * `has(id)` says are / are not picked (the unsaved picks). Books left without a chapter are dropped. */
export function shownBooks(catalog, query, mode, has) {
  const q = norm(query);
  const out = [];
  for (const book of catalog) {
    let chapters = book.chapters;
    let hit = false;
    if (q && !norm(book.title).includes(q)) {
      chapters = chapters.filter((c) => norm(`${c.key} ${c.title}`).includes(q));
      hit = chapters.length > 0;
    }
    if (mode === "granted") chapters = chapters.filter((c) => has(idOf(book.year, book.title, c.key)));
    else if (mode === "missing") chapters = chapters.filter((c) => !has(idOf(book.year, book.title, c.key)));
    if (chapters.length) out.push({ book, chapters, hit });
  }
  return out;
}

/** How many chapters were added and removed going from `saved` to `now` (two Sets). */
export function diffOf(saved, now) {
  let add = 0, del = 0;
  for (const id of now) if (!saved.has(id)) add++;
  for (const id of saved) if (!now.has(id)) del++;
  return { add, del };
}

/** Shift+click: the chapter keys shown between the previous click `from` and this one `to`, both included. */
export function rangeOf(keys, from, to) {
  const i = keys.indexOf(from), j = keys.indexOf(to);
  if (i < 0 || j < 0) return [to];
  return keys.slice(Math.min(i, j), Math.max(i, j) + 1);
}

/** Shift+click on a filtered list: the range runs over the book's whole chapter order `all` (the first click may have
 * just left a "Đã cấp" / "Chưa cấp" list), then keeps the shown chapters and the two clicked ones; hidden chapters
 * stay untouched. */
export function shiftRange(all, shown, from, to) {
  return rangeOf(all, from, to).filter((k) => k === from || k === to || shown.includes(k));
}

/** One message after "Lưu": a later toast would hide an earlier one, so the failures go in the same message. */
export function saveMessage(ok, fails) {
  const parts = [ok ? `Đã lưu ${ok} lớp.` : "", fails.length ? `Không lưu được: ${fails.join("; ")}` : ""];
  return { text: parts.filter(Boolean).join(" "), error: fails.length > 0 };
}

/** The picks to keep after a save of `sent`: the server's list, unless more ticks were made while it was on the way. */
export function nextPending(now, sent, server) {
  const same = now.size === sent.size && [...now].every((id) => sent.has(id));
  return same ? new Set(server) : now;
}

/** Only the chapters still in the catalog (a book renamed or a chapter removed since the ticks were made). */
export function liveSet(set, catalog) {
  const live = new Set(catalog.flatMap((b) => b.chapters.map((c) => idOf(b.year, b.title, c.key))));
  return new Set([...set].filter((id) => live.has(id)));
}

/** "đang chọn 2 sách, 3 chương", or "chưa chọn chương nào". */
export function chosenText(set) {
  if (!set.size) return "chưa chọn chương nào";
  const books = new Set([...set].map((id) => JSON.stringify(JSON.parse(id).slice(0, 2))));
  return `đang chọn ${grantText(books.size, set.size)}`;
}

export function setMany(set, ids, on) {
  for (const id of ids) { if (on) set.add(id); else set.delete(id); }
}
