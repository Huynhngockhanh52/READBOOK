// Terminology, phần thuần (tests/web/terminology.test.mjs): trạng thái học của một mục sổ tay, gom mục theo chương,
// gộp trang thành khoảng, thân lượt chạy bước 1–2 cho hàng đợi chung.
import { fold } from "../utils.js";

export { fold };

export const STATUS = { NON: "Chưa xem", CHUA: "Chưa hiểu", HIEU: "Đã hiểu" };
const CYCLE = ["NON", "CHUA", "HIEU"];

/** Bấm vào nhãn trạng thái: NON → CHUA → HIEU → NON (giá trị lạ coi như NON). */
export function statusNext(s) {
  const i = Math.max(0, CYCLE.indexOf(s));            // empty or unknown = NON
  return CYCLE[(i + 1) % CYCLE.length];
}

/** [{chapter, entries}] theo thứ tự chương trong file; chương trống vẫn giữ; mục của chương không có tiêu đề ở cuối. */
export function groupByChapter(entries, chapters) {
  const groups = chapters.map((c) => ({ chapter: c, entries: [] }));
  const at = new Map(groups.map((g) => [g.chapter, g]));
  for (const e of entries) {
    if (!at.has(e.chapter)) {
      const g = { chapter: e.chapter, entries: [] };
      at.set(e.chapter, g);
      groups.push(g);
    }
    at.get(e.chapter).entries.push(e);
  }
  return groups;
}

/** [74, 75, 76, 81] -> "74–76, 81". */
export function pageRanges(pages) {
  const ps = [...new Set(pages.filter((p) => Number.isInteger(p)))].sort((a, b) => a - b);
  const out = [];
  for (let i = 0; i < ps.length; i += 1) {
    let j = i;
    while (j + 1 < ps.length && ps[j + 1] === ps[j] + 1) j += 1;
    out.push(j > i ? `${ps[i]}–${ps[j]}` : `${ps[i]}`);
    i = j;
  }
  return out.join(", ");
}

/** Lượt bước 1–2 (trích + gộp) cho hàng đợi chung; mọi lượt Thuật ngữ cùng year / title (một lượt mỗi lúc). */
export function runPayload(field, fieldName, stems) {
  const options = field == null ? { scope_name: "cả thư viện" } : { field, scope_name: fieldName };
  return { kind: "term", year: "terms", title: "Thuật ngữ", steps: "12", keys: [...stems], model: "codex", options };
}

/** Các lần xuất hiện của một thuật ngữ gom theo cuốn: chương (theo thứ tự gặp), khoảng trang, nguồn (index / note),
 * trang để mở (pdf: chỉ số trang, label: trang in nhỏ nhất). Sắp theo tên sách. */
export function mentionGroups(mentions) {
  const by = new Map();
  for (const m of mentions) {
    if (!by.has(m.book)) by.set(m.book, { book: m.book, title: m.title || m.book, rows: [] });
    by.get(m.book).rows.push(m);
  }
  const out = [...by.values()].map(({ book, title, rows }) => {
    const chapters = [...new Set(rows.map((r) => r.chapter).filter(Boolean))];
    const paged = rows.filter((r) => Number.isInteger(r.page)).sort((a, b) => a.page - b.page);
    const withPdf = paged.find((r) => Number.isInteger(r.pdf)) || rows.find((r) => Number.isInteger(r.pdf));
    return { book, title, chapters, pages: pageRanges(rows.map((r) => r.page)), sources: [...new Set(rows.map((r) => r.source))].sort(),
      pdf: withPdf ? withPdf.pdf : null, label: paged.length ? paged[0].page : null };
  });
  return out.sort((a, b) => fold(a.title).localeCompare(fold(b.title)));
}

/** Liên kết của một thuật ngữ theo loại: [[nhãn, rows]] — Thuộc về, Mục con, Xem thêm, Cùng trang (mạnh nhất trước). */
export function linkGroups(links) {
  const groups = [
    ["Thuộc về", links.filter((l) => l.type === "sub" && l.dir === "in")],
    ["Mục con", links.filter((l) => l.type === "sub" && l.dir === "out")],
    ["Xem thêm", links.filter((l) => l.type === "see")],
    ["Cùng trang", links.filter((l) => l.type === "co").sort((a, b) => b.weight - a.weight)],
  ];
  return groups.filter(([, rows]) => rows.length);
}
