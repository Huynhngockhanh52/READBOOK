// Numbers of the Management overview, from the library payload (pure; no DOM).

const DRAFT = new Set(["meap", "chưa xong", "chua xong", "non"]);

/** Publication of a book: its own setting, else a guess from the file-name marker (MEAP, chưa xong, _non → draft). */
export function pubGuess(b) {
  if (b.pub) return b.pub;
  const m = (b.marker || "").toLowerCase();
  return m === "paper" ? "paper" : DRAFT.has(m) ? "draft" : "pub";
}

/** [[label, count]]: everything before `from` in "≤(from-1)", then one bucket per year up to the newest. */
export function yearBuckets(years, from = 2018) {
  const known = years.filter((y) => Number.isInteger(y));
  const max = Math.max(from, ...known);
  const out = [[`≤${from - 1}`, known.filter((y) => y < from).length]];
  for (let y = from; y <= max; y++) out.push([String(y), known.filter((v) => v === y).length]);
  return out;
}

/** books: the library's books; tocStates: Map(book id → approved | draft | bad | new) or null. */
export function libraryStats(books, tocStates = null) {
  const fmt = (b) => new Set((b.files || []).map((f) => f.format));
  const levels = { co_ban: 0, trung_cap: 0, nang_cao: 0, none: 0 };
  const pub = { pub: 0, draft: 0, paper: 0 };
  const formats = { pdf: 0, epub: 0, both: 0 };
  for (const b of books) {
    const f = fmt(b);
    formats[f.has("pdf") && f.has("epub") ? "both" : f.has("epub") ? "epub" : "pdf"] += 1;
    levels[b.level || "none"] += 1;
    pub[pubGuess(b)] += 1;
  }
  let toc = null;
  if (tocStates) {
    toc = { approved: 0, draft: 0, bad: 0, new: 0 };
    for (const b of books) toc[tocStates.get(b.id) || "new"] += 1;
  }
  return {
    total: books.length, formats, levels, pub, toc,
    summarized: books.filter((b) => b.summary).length,
    leveled: books.filter((b) => b.level).length,
    edited: books.filter((b) => b.meta_by === "ban").length,
    years: yearBuckets(books.map((b) => b.year)),
  };
}
