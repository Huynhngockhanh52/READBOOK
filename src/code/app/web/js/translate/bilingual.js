// Chế độ Song ngữ của thẻ Đọc: ghép heading bản Việt với heading bản Anh, rồi cắt hai bên thành các hàng
// (mỗi hàng bắt đầu ở một cặp heading) để heading hai bên luôn ngang nhau.
// Bản dịch không khớp 1-1 với bản gốc (heading bị chỉnh cấp, gộp, bỏ), nên ghép bằng điểm:
// số mục, thuật ngữ tiếng Anh còn giữ, một từ điển nhỏ, vị trí trong chương. Không ghép chéo thứ tự.
// Đầu vào là các khối HTML do blocks() của markdown.js tạo ra (đã escape).

const MIN_SCORE = 1.5;                       // vị trí đơn thuần (tối đa 1) không đủ để ghép
const HEAD = /^<h([1-6])>([^]*)<\/h\1>$/;
const UNESC = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#39;": "'" };
const NUM = /\b(?:\d+(?:[.-]\d+)*|[A-Z](?:\.\d+)+)\b/g;
const STOP = new Set(["the", "and", "for", "with", "from", "into", "your", "using", "how", "what", "our", "this", "that", "its"]);
const DICT = [
  ["problem", "vấn đề"], ["solution", "giải pháp"], ["discussion", "thảo luận"], ["see also", "xem thêm"],
  ["summary", "tóm tắt"], ["question", "câu hỏi"], ["reference", "tài liệu tham khảo"], ["further reading", "đọc thêm"],
  ["chapter", "chương"], ["introduction", "giới thiệu"], ["conclusion", "kết luận"], ["appendix", "phụ lục"],
  ["exercise", "bài tập"], ["preface", "lời nói đầu"], ["technical requirement", "yêu cầu kỹ thuật"],
  ["overview", "tổng quan"], ["tip", "mẹo"], ["note", "lưu ý"],
].map(([en, vi]) => [wordRe(en, "s?"), wordRe(vi, "")]);

function wordRe(phrase, tail) {
  return new RegExp(`(?<![\\p{L}\\p{N}])${phrase}${tail}(?![\\p{L}\\p{N}])`, "iu");
}

const plain = (html) => html.replace(/<[^>]*>/g, "").replace(/&(amp|lt|gt|quot|#39);/g, (m) => UNESC[m]);

/** Headings of a list of HTML blocks: {block, level, text, pos}, pos = share of the chapter's text before it (0–1). */
export function outline(blocks) {
  const sizes = blocks.map((b) => plain(b).length);
  const total = sizes.reduce((a, b) => a + b, 0) || 1;
  const out = [];
  let before = 0;
  blocks.forEach((b, i) => {
    const m = b.match(HEAD);
    if (m) out.push({ block: i, level: Number(m[1]), text: plain(m[2]).normalize("NFC").trim(), pos: before / total });
    before += sizes[i];
  });
  return out;
}

const numbers = (text) => new Set(text.replace(/–/g, "-").match(NUM) || []);

function words(text) {
  const out = new Set();
  for (const w of text.toLowerCase().split(/[^\p{L}\p{N}]+/u)) {
    if (!/^[a-z]{3,}$/.test(w) || STOP.has(w)) continue;
    out.add(w.length > 3 && w.endsWith("s") ? w.slice(0, -1) : w);
  }
  return out;
}

const common = (a, b) => [...a].filter((x) => b.has(x)).length;

/** How well a Vietnamese heading matches an English one; -Infinity when both carry numbers and share none. */
export function headingScore(vi, en) {
  let score = 0;
  const na = numbers(vi.text), nb = numbers(en.text);
  if (na.size && nb.size) {
    const same = common(na, nb);
    if (!same) return -Infinity;
    score += same === na.size && same === nb.size ? 3 : 1;
  }
  const wa = words(vi.text), wb = words(en.text);
  if (wa.size && wb.size) score += (3 * 2 * common(wa, wb)) / (wa.size + wb.size);
  if (DICT.some(([en_, vi_]) => en_.test(en.text) && vi_.test(vi.text))) score += 2.5;
  return score + Math.max(-1, 1 - 4 * Math.abs(vi.pos - en.pos));
}

/** Pairs [i, j] of indexes into the two outlines, increasing on both sides. */
export function alignHeadings(vi, en) {
  const n = vi.length, m = en.length;
  const score = vi.map((a) => en.map((b) => headingScore(a, b)));
  // best[i][j]: the best total score using vi[i..] and en[j..]
  const best = Array.from({ length: n + 1 }, () => new Float64Array(m + 1));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      let v = Math.max(best[i + 1][j], best[i][j + 1]);
      if (score[i][j] >= MIN_SCORE) v = Math.max(v, score[i][j] + best[i + 1][j + 1]);
      best[i][j] = v;
    }
  }
  const pairs = [];
  for (let i = 0, j = 0; i < n && j < m;) {
    if (score[i][j] >= MIN_SCORE && best[i][j] === score[i][j] + best[i + 1][j + 1]) pairs.push([i++, j++]);
    else if (best[i][j] === best[i + 1][j]) i++;
    else j++;
  }
  return fillGaps(pairs, score, n, m);
}

/** Between two pairs (and before the first / after the last), as many unpaired headings on each side: pair them in
 * order — only if every such pair is still a plausible match (score > 0: no clashing numbers, positions within about
 * a quarter of the chapter), so a figure title on one side never takes the place of a real heading on the other. */
function fillGaps(pairs, score, n, m) {
  const out = [];
  const bounds = [[-1, -1], ...pairs, [n, m]];
  for (let k = 1; k < bounds.length; k++) {
    const [a, b] = bounds[k - 1], [c, d] = bounds[k];
    const gap = c - a - 1;
    if (gap > 0 && gap === d - b - 1) {
      const fill = Array.from({ length: gap }, (_, t) => [a + 1 + t, b + 1 + t]);
      if (fill.every(([i, j]) => score[i][j] > 0)) out.push(...fill);
    }
    if (k < bounds.length - 1) out.push(bounds[k]);
  }
  return out;
}

/** English headings of one row, re-levelled to read like the Vietnamese side (EPUB text often makes every heading
 * an h1): the row's paired heading takes the Vietnamese level, the others sit at least one level below it. */
function relevel(blocks, level) {
  if (level == null) return blocks;                 // before the first pair: as written
  return blocks.map((b, k) => {
    const m = b.match(HEAD);
    if (!m) return b;
    const n = k === 0 ? level : Math.min(6, Math.max(Number(m[1]), level + 1));
    return n === Number(m[1]) ? b : `<h${n}>${m[2]}</h${n}>`;
  });
}

/** Rows of the bilingual page: [{vi: blocks, en: blocks}], each row after the first starting at a pair of headings. */
export function pairSections(viBlocks, enBlocks) {
  const vo = outline(viBlocks), eo = outline(enBlocks);
  const cuts = alignHeadings(vo, eo).map(([i, j]) => [vo[i].block, eo[j].block, vo[i].level]);
  const rows = [];
  let pv = 0, pe = 0, level = null;
  for (const [bv, be, next] of [...cuts, [viBlocks.length, enBlocks.length, null]]) {
    if (bv > pv || be > pe) rows.push({ vi: viBlocks.slice(pv, bv), en: relevel(enBlocks.slice(pe, be), level) });
    [pv, pe, level] = [bv, be, next];
  }
  return rows;
}
