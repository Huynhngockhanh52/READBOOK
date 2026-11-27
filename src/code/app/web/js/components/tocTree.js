// Table of contents as a tree: Part → Chapter → Section, the way publishers (O'Reilly, Manning, No Starch)
// structure their books. Parts are headers, chapters are collapsible rows with their sections inside.
import { h } from "../utils.js";

const PART_RE = /^(part|phần|section)\s+([ivxlcdm]+|\d+|one|two|three|four|five|six)\b[\s.:–—-]*/i;
const CHAP_RE = /^(?:chapter|chương|ch\.)\s*(\d+)\b[\s.:–—-]*/i;
const NUM_RE = /^(\d{1,2})(?:[.:)]|\s)\s*(?=\D)/;          // "1 Understanding…", "3. Coding…"
const APPX_RE = /^(appendix|phụ lục)\s+([a-z\d]+)\b[\s.:–—-]*/i;

/** [[level, title, page]] -> [{ title, page, kind, num, text, kids }] */
export function buildTree(toc) {
  const root = { lvl: 0, kids: [] };
  const stack = [root];
  for (const [lvl, title, page] of toc) {
    const node = { lvl, title, page, kids: [], ...parseTitle(title) };
    while (stack.length > 1 && stack.at(-1).lvl >= lvl) stack.pop();
    stack.at(-1).kids.push(node);
    stack.push(node);
  }
  // a top-level entry that holds chapters is a part even when its title does not say "Part"
  for (const n of root.kids) {
    if (n.kind === "other" && n.kids.filter((k) => k.kind === "chapter").length >= 2) n.kind = "part";
  }
  return root.kids;
}

function parseTitle(title) {
  let m = title.match(PART_RE);
  if (m) return { kind: "part", num: m[2].toUpperCase(), text: title.slice(m[0].length) || title };
  m = title.match(CHAP_RE) || title.match(NUM_RE);
  if (m) return { kind: "chapter", num: m[1], text: title.slice(m[0].length) || title };
  m = title.match(APPX_RE);
  if (m) return { kind: "appendix", num: m[2].toUpperCase(), text: title.slice(m[0].length) || title };
  return { kind: "other", num: "", text: title };
}

export function tocCounts(tree) {
  let parts = 0, chapters = 0;
  const walk = (nodes, depth) => nodes.forEach((n) => {
    if (n.kind === "part") { parts++; walk(n.kids, depth + 1); }
    else if (depth <= 1) chapters++;
  });
  walk(tree, 0);
  return { parts, chapters };
}

/** The tree as DOM. expandAll opens every chapter. */
export function tocTree(toc, expandAll = false) {
  const tree = buildTree(toc);
  return h("div", { class: "toc2" }, tree.map((n) => (n.kind === "part" ? partEl(n, expandAll) : h("ol", { class: "toc-chs" }, chapterEl(n, expandAll)))));
}

function partEl(node, expandAll) {
  return h("section", { class: "toc-part" },
    h("header", { class: "toc-part-h" },
      h("span", { class: "toc-pn" }, node.num ? `Part ${node.num}` : "Phần"),
      h("span", { class: "toc-pt" }, node.text),
      node.page ? h("span", { class: "toc-p" }, node.page) : null),
    node.kids.length ? h("ol", { class: "toc-chs" }, node.kids.map((k) => chapterEl(k, expandAll))) : null);
}

function badge(node) {
  if (node.kind === "chapter") return h("span", { class: "toc-num" }, node.num);
  if (node.kind === "appendix") return h("span", { class: "toc-num appx" }, node.num);
  return h("span", { class: "toc-num dot", "aria-hidden": "true" });
}

function chapterEl(node, expandAll) {
  const head = [badge(node), h("span", { class: "toc-t" }, node.text), node.page ? h("span", { class: "toc-p" }, node.page) : null];
  if (!node.kids.length) return h("li", { class: "toc-ch leaf" }, h("div", { class: "toc-row" }, head));
  return h("li", { class: "toc-ch" },
    h("details", { open: expandAll || null },
      h("summary", { class: "toc-row" }, head, h("span", { class: "toc-n" }, node.kids.length)),
      h("ol", { class: "toc-secs" }, node.kids.map((k) => sectionEl(k)))));
}

function sectionEl(node) {
  return h("li", {},
    h("div", { class: "toc-sec" }, h("span", { class: "toc-t" }, node.title), node.page ? h("span", { class: "toc-p" }, node.page) : null),
    node.kids.length ? h("ol", { class: "toc-secs sub" }, node.kids.map((k) => sectionEl(k))) : null);
}
