// Markdown → HTML for the reader (thẻ Đọc). Every character of the source is escaped and only the tags below are
// produced, so raw HTML in a translation (written by an LLM) is shown as text and never runs:
// h1–h6, p, br, strong, em, code, pre, ul/ol/li, table, blockquote, hr, img (through opts.image), a (http/https only).

const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const UNESC = Object.fromEntries(Object.entries(ESC).map(([k, v]) => [v, k]));
export const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ESC[c]);
const unescapeHtml = (s) => s.replace(/&(amp|lt|gt|quot|#39);/g, (m) => UNESC[m]);

const ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/;
const FENCE = /^\s*(```|~~~)\s*([\w+#.-]*)\s*$/;
const HEADING = /^(#{1,6})\s+(.*?)\s*#*\s*$/;
const RULE = /^\s*([-*_])(\s*\1){2,}\s*$/;
const TABLE_SEP = /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$/;

/** Inline markdown of one block of text; `opts.image(src)` returns the URL to show, or null to drop the image. */
function inline(text, opts) {
  const keep = [];
  const hold = (html) => `\u0000${keep.push(html) - 1}\u0000`;
  let s = String(text)
    .replace(/`([^`]+)`/g, (_, code) => hold(`<code>${escapeHtml(code)}</code>`))
    .replace(/\\([\\`*_{}[\]()#+\-.!|>~])/g, (_, c) => hold(escapeHtml(c)));
  s = escapeHtml(s);
  s = s.replace(/&lt;br\s*\/?&gt;/gi, () => hold("<br>"));    // docx2md writes <br> in table cells: the one tag kept
  const url = String.raw`((?:[^()\s]|\([^()\s]*\))+)`;           // one level of (...) inside a URL
  s = s.replace(new RegExp(String.raw`!\[([^\]]*)\]\(` + url + String.raw`(?:\s+&quot;[^]*?&quot;)?\)`, "g"), (_, alt, src) => {
    const target = opts.image ? opts.image(unescapeHtml(src)) : null;
    return target ? hold(`<img src="${escapeHtml(target)}" alt="${alt}" loading="lazy">`) : "";
  });
  s = s.replace(new RegExp(String.raw`\[([^\]]+)\]\(` + url + String.raw`\)`, "g"), (_, label, href) => {
    const link = unescapeHtml(href);
    if (link.includes("\u0000")) return label;                    // a held fragment (image, code) inside a URL: no link
    return /^https?:\/\//i.test(link)
      ? `<a href="${escapeHtml(link)}" target="_blank" rel="noopener noreferrer">${label}</a>` : label;
  });
  s = s.replace(/\*\*(?=\S)([^]*?\S)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^\w])__(?=\S)([^]*?\S)__(?![\w])/g, "$1<strong>$2</strong>")
    .replace(/(^|[^*\w])\*(?=\S)([^*]*?\S)\*(?![*\w])/g, "$1<em>$2</em>")
    .replace(/(^|[^\w])_(?=\S)([^_]*?\S)_(?![\w])/g, "$1<em>$2</em>");
  s = s.replace(/ {2,}\n/g, "<br>").replace(/\n/g, " ");
  // A held fragment may itself contain held fragments (alt text with escaped brackets). NUL never comes from the
  // source (renderMarkdown strips it), so this ends; the bound is only a safety net.
  for (let n = 0; n < 4 && /\u0000\d+\u0000/.test(s); n++) s = s.replace(/\u0000(\d+)\u0000/g, (_, i) => keep[Number(i)] ?? "");
  return s;
}

const splitRow = (line) => line.trim().replace(/^\|/, "").replace(/(?<!\\)\|$/, "").split(/(?<!\\)\|/).map((c) => c.trim());
const isTableStart = (lines, i) => lines[i].includes("|") && i + 1 < lines.length && TABLE_SEP.test(lines[i + 1]);
const startsBlock = (lines, i) => {
  const l = lines[i];
  return FENCE.test(l) || HEADING.test(l) || RULE.test(l) || /^\s*>/.test(l) || ITEM.test(l) || isTableStart(lines, i);
};

const leading = (l) => l.length - l.trimStart().length;

/** A list from lines[start]. An item is its first line(s) of text, then blocks indented under it (code fences,
 *  more paragraphs) and nested lists, in order. Ordered lists keep their first number (<ol start>), so steps split
 *  by a code block are not numbered 1, 1, 1. */
function parseList(lines, start, opts) {
  const first = lines[start].match(ITEM);
  const indent = first[1].length;
  const ordered = /\d/.test(first[2]);
  const number = ordered ? parseInt(first[2], 10) : 1;
  const items = [];               // {text: [...], parts: [html], body: [lines not rendered yet], cut}
  const isChild = (l) => l.trim() && leading(l) > indent;
  const flush = (it) => { if (it.body.length) { it.parts.push(blocks(it.body.join("\n"), opts).join("")); it.body = []; } };
  let i = start;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      let j = i + 1;
      while (j < lines.length && !lines[j].trim()) j++;
      const next = lines[j];
      const sameLevelItem = next !== undefined && next.match(ITEM)?.[1].length === indent;
      if (next !== undefined && items.length && (isChild(next) || sameLevelItem)) {
        if (isChild(next) && !ITEM.test(next)) items[items.length - 1].body.push("");
        i = j;
        continue;
      }
      break;
    }
    const m = line.match(ITEM);
    if (m && m[1].length === indent) {
      if (items.length) flush(items[items.length - 1]);
      items.push({ text: [m[3]], parts: [], body: [], cut: m[1].length + m[2].length + 1 });
      i++;
      continue;
    }
    if (!items.length || !isChild(line)) break;
    const it = items[items.length - 1];
    const dedent = (l) => l.slice(Math.min(it.cut, leading(l)));
    const fence = line.trimStart().match(/^(```|~~~)/);
    if (fence) {                  // a code block under the item: take it whole, whatever it contains
      it.body.push(dedent(line));
      i++;
      while (i < lines.length && !new RegExp(`^\\s*${fence[1]}\\s*$`).test(lines[i])) it.body.push(dedent(lines[i++]));
      if (i < lines.length) it.body.push(dedent(lines[i++]));
      continue;
    }
    if (m) {                      // a deeper list item: nested list
      flush(it);
      const [html, j] = parseList(lines, i, opts);
      it.parts.push(html);
      i = j;
      continue;
    }
    if (it.body.length) it.body.push(dedent(line));
    else it.text.push(line.trim());
    i++;
  }
  if (items.length) flush(items[items.length - 1]);
  const tag = ordered ? "ol" : "ul";
  const startAttr = ordered && number !== 1 ? ` start="${number}"` : "";
  const body = items.map((it) => `<li>${inline(it.text.join("\n"), opts)}${it.parts.join("")}</li>`).join("");
  return [`<${tag}${startAttr}>${body}</${tag}>`, i];
}

export function renderMarkdown(md, opts = {}) {
  return blocks(md, opts).join("\n");
}

/** The HTML blocks of a markdown text (one string per heading, paragraph, list, table…; same escaping as above). */
export function blocks(md, opts = {}) {
  const lines = String(md ?? "").replace(/\u0000/g, "").replace(/\r\n?/g, "\n").split("\n");
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    let m = line.match(FENCE);
    if (m) {
      const body = [];
      i++;
      while (i < lines.length && !new RegExp(`^\\s*${m[1]}\\s*$`).test(lines[i])) body.push(lines[i++]);
      i++;
      const cls = m[2] ? ` class="lang-${escapeHtml(m[2])}"` : "";
      out.push(`<pre><code${cls}>${escapeHtml(body.join("\n"))}</code></pre>`);
      continue;
    }
    if ((m = line.match(HEADING))) {
      out.push(`<h${m[1].length}>${inline(m[2], opts)}</h${m[1].length}>`);
      i++;
      continue;
    }
    if (RULE.test(line)) { out.push("<hr>"); i++; continue; }
    if (/^\s*>/.test(line)) {
      const inner = [];
      while (i < lines.length && /^\s*>/.test(lines[i])) inner.push(lines[i++].replace(/^\s*> ?/, ""));
      out.push(`<blockquote>${renderMarkdown(inner.join("\n"), opts)}</blockquote>`);
      continue;
    }
    if (isTableStart(lines, i)) {
      const head = splitRow(lines[i]);
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].includes("|") && lines[i].trim()) rows.push(splitRow(lines[i++]));
      const th = head.map((c) => `<th>${inline(c, opts)}</th>`).join("");
      const tb = rows.map((r) => `<tr>${r.map((c) => `<td>${inline(c, opts)}</td>`).join("")}</tr>`).join("");
      out.push(`<table><thead><tr>${th}</tr></thead><tbody>${tb}</tbody></table>`);
      continue;
    }
    if (ITEM.test(line)) {
      const [html, j] = parseList(lines, i, opts);
      out.push(html);
      i = j;
      continue;
    }
    const para = [line];
    i++;
    while (i < lines.length && lines[i].trim() && !startsBlock(lines, i)) para.push(lines[i++]);
    out.push(`<p>${inline(para.join("\n"), opts)}</p>`);
  }
  return out;
}
