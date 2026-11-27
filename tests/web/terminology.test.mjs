// Terminology (giai đoạn A): các hàm thuần của trang — trạng thái học, gom mục theo chương, gộp trang thành khoảng,
// lượt chạy bước 1–2, và (task 12) dàn cây / đặt nhãn của bản đồ.
import assert from "node:assert/strict";
import { test } from "node:test";
import { STATUS, fold, groupByChapter, linkGroups, mentionGroups, pageRanges, runPayload, statusNext } from "../../src/code/app/web/js/terminology/status.js";

test("fold drops Vietnamese accents", () => {
  assert.equal(fold("Kỹ thuật Đa agent"), "ky thuat da agent");
});

test("status labels and the click cycle NON → CHUA → HIEU → NON", () => {
  assert.deepEqual(STATUS, { NON: "Chưa xem", CHUA: "Chưa hiểu", HIEU: "Đã hiểu" });
  assert.equal(statusNext("NON"), "CHUA");
  assert.equal(statusNext("CHUA"), "HIEU");
  assert.equal(statusNext("HIEU"), "NON");
  assert.equal(statusNext(""), "CHUA");
});

test("entries grouped by chapter in file order; empty chapters kept; entries of an unknown chapter appended", () => {
  const e = (name, chapter) => ({ name, chapter });
  const got = groupByChapter([e("a", "C1"), e("b", "C3"), e("c", "C1"), e("d", "X")], ["C1", "C2", "C3"]);
  assert.deepEqual(got.map((g) => [g.chapter, g.entries.map((x) => x.name)]),
    [["C1", ["a", "c"]], ["C2", []], ["C3", ["b"]], ["X", ["d"]]]);
});

test("pages fold into ranges", () => {
  assert.equal(pageRanges([74, 75, 76, 81, 90, 91]), "74–76, 81, 90–91");
  assert.equal(pageRanges([5, null, 5]), "5");
  assert.equal(pageRanges([]), "");
});

test("the step 1-2 run body for the shared queue", () => {
  assert.deepEqual(runPayload(216, "AI Agents", ["A", "B"]), {
    kind: "term", year: "terms", title: "Thuật ngữ", steps: "12", keys: ["A", "B"], model: "codex",
    options: { field: 216, scope_name: "AI Agents" },
  });
  assert.deepEqual(runPayload(null, "", []).options, { scope_name: "cả thư viện" });
});

test("mentions grouped by book: chapters, page ranges, sources, the first page to open", () => {
  const m = (book, title, chapter, page, pdf, source) => ({ book, title, chapter, page, pdf, source });
  const got = mentionGroups([m("B", "Beta", "Ch.2", 81, 100, "index"), m("A", "Alpha", "Ch.1", 74, 90, "index"),
    m("A", "Alpha", "Ch.1", 75, 91, "index"), m("A", "Alpha", "Ch.3", 74, null, "note")]);
  assert.deepEqual(got, [
    { book: "A", title: "Alpha", chapters: ["Ch.1", "Ch.3"], pages: "74–75", sources: ["index", "note"], pdf: 90, label: 74 },
    { book: "B", title: "Beta", chapters: ["Ch.2"], pages: "81", sources: ["index"], pdf: 100, label: 81 },
  ]);
});

test("links grouped by kind: parents, children, see also, same page (strongest first)", () => {
  const l = (key, name, type, dir, weight = 1) => ({ key, name, type, dir, weight });
  const g = linkGroups([l("a", "agents", "sub", "in"), l("c", "chunk", "sub", "out"), l("s", "search", "see", "out"),
    l("x", "x", "co", "out", 2), l("y", "y", "co", "in", 5)]);
  assert.deepEqual(g.map(([label, rows]) => [label, rows.map((r) => r.name)]),
    [["Thuộc về", ["agents"]], ["Mục con", ["chunk"]], ["Xem thêm", ["search"]], ["Cùng trang", ["y", "x"]]]);
});

import { buildTree, placeLabels, treeLayout } from "../../src/code/app/web/js/terminology/map.js";

test("buildTree: sub links inside one cluster make parents; a cross-cluster sub link does not", () => {
  const nodes = [{ key: "a", books: 10, cluster: 1, level: 1 }, { key: "b", books: 3, cluster: 1, level: 2 },
    { key: "c", books: 2, cluster: 2, level: 2 }, { key: "d", books: 1, cluster: 1, level: 3 }];
  const links = [{ a: "a", b: "b", type: "sub" }, { a: "a", b: "c", type: "sub" }, { a: "b", b: "d", type: "sub" },
    { a: "a", b: "d", type: "co" }];
  const t = buildTree(nodes, links, [{ id: 1, name: "X" }, { id: 2, name: "Y" }]);
  assert.equal(t.par.b, "a");
  assert.equal(t.par.c, null);
  assert.equal(t.par.d, "b");
  assert.deepEqual(t.kids.root, ["c1", "c2"]);
  assert.deepEqual(t.kids.c1, ["ta"]);
  assert.deepEqual(t.kids.ta, ["tb"]);
  assert.deepEqual(t.kids.c2, ["tc"]);
});

test("treeLayout: a parent sits midway between its first and last child; a closed node is a leaf", () => {
  const kids = { root: ["c1"], c1: ["ta", "tb"], ta: ["tx", "ty"], tb: [], tx: [], ty: [] };
  const all = () => true;
  let { pos, leaves } = treeLayout(kids, new Set(["root", "c1", "ta"]), all);
  assert.equal(leaves, 3);
  assert.equal(pos.ta.y, (pos.tx.y + pos.ty.y) / 2);
  assert.equal(pos.c1.y, (pos.ta.y + pos.tb.y) / 2);
  assert.equal(pos.tx.x, 560);
  ({ pos, leaves } = treeLayout(kids, new Set(["root", "c1"]), all));
  assert.equal(leaves, 2);
  assert.equal(pos.tx, undefined);
  assert.equal(pos.ta.open, false);
  ({ pos, leaves } = treeLayout(kids, new Set(["root", "c1", "ta"]), (id) => id !== "ty"));
  assert.equal(pos.ty, undefined);
});

test("placeLabels: two labels at one point get different spots; a label walled in on every side is hidden", () => {
  const it = (id, x, y) => ({ id, x, y, r: 4, w: 40, h: 12 });
  const spots = placeLabels([it("a", 100, 100), it("b", 100, 100)], []);
  assert.ok(spots.get("a") && spots.get("b"));
  assert.notDeepEqual(spots.get("a").box, spots.get("b").box);
  assert.equal(spots.get("a").anchor, "start");                    // the first choice: right of the node
  assert.equal(placeLabels([it("c", 200, 200)], [{ x: 0, y: 0, w: 400, h: 400 }]).get("c"), null);
});

import { clusterAnchors } from "../../src/code/app/web/js/terminology/map.js";

test("cluster centres sit closer together on a small map", () => {
  const far = clusterAnchors(3, 1000, 600, 1);
  const near = clusterAnchors(3, 1000, 600, 0.4);
  const dist = (p) => Math.hypot(p.x - 500, p.y - 300);
  assert.ok(dist(near[1]) < dist(far[1]) * 0.5);
  assert.deepEqual(clusterAnchors(3, 1000, 600), far);           // default spread 1
});

import { termApi } from "../../src/code/app/web/js/terminology/api.js";

test("deleting a notebook entry sends its name as a query (names like CI/CD)", async () => {
  const calls = [];
  const saved = globalThis.fetch;
  globalThis.fetch = async (url, opts) => { calls.push([opts.method, url]); return { ok: true, status: 200, json: async () => ({}) }; };
  try {
    await termApi.dropNote("A (2026)", "CI/CD", "h1");
  } finally {
    globalThis.fetch = saved;
  }
  assert.deepEqual(calls, [["DELETE", "/api/terms/notes/A%20(2026)?name=CI%2FCD&hash=h1"]]);
});
