// Mục lục chương của thẻ Đọc: a short mark on the left (chapter number, appendix letter, or nothing) and the title
// without a "Chapter 3:" prefix that would repeat the mark.

const SEP = String.raw`\s*[:.\-–—]\s*`;
const CHAPTER = new RegExp(String.raw`^(?:chapter|chương)\s+(\d+)` + SEP, "iu");
const APPENDIX = new RegExp(String.raw`^(?:appendix|phụ lục)\s+([a-z\d]+)` + SEP, "iu");

/** {mark, title} for one chapter {key, title} of book.toml. */
export function tocEntry(chapter) {
  const key = String(chapter.key);
  const title = String(chapter.title || key).trim();
  let mark = "", prefix = null;
  if (/^\d+$/.test(key)) {
    mark = key;
    const m = title.match(CHAPTER);
    if (m && Number(m[1]) === Number(key)) prefix = m[0];
  } else {
    const a = key.match(/^appendix[_-]?([a-z\d]+)$/i);
    if (a) {
      mark = a[1].toUpperCase();
      const m = title.match(APPENDIX);
      if (m && m[1].toUpperCase() === mark) prefix = m[0];
    }
  }
  const rest = prefix ? title.slice(prefix.length).trim() : "";
  return { mark, title: rest || title };
}
