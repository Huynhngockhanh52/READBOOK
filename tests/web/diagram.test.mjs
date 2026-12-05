// The diagram engine (js/terminology/diagram/): each of the 7 kinds lays out inside the canvas with a shape for every
// id; a step shows the ids named up to it (ids never named are there from the start).
import assert from "node:assert/strict";
import { test } from "node:test";
import { layoutOf, visibleAt } from "../../src/code/app/web/js/terminology/diagram/index.js";

const D = {
  flow: { nodes: [1, 2, 3, 4, 5, 6].map((i) => ({ id: `n${i}`, label: `Bước số ${i} có tên khá dài để xuống dòng` })), edges: [["n1", "n2", "gửi"], ["n2", "n3"], ["n5", "n6"]] },
  layers: { layers: [{ id: "a", label: "Model", note: "trọng số" }, { id: "b", label: "Harness" }, { id: "c", label: "Agent" }] },
  compare: { a: { title: "Chatbot", items: [{ id: "a1", text: "Trả lời một lượt" }] }, b: { title: "Agent", items: [{ id: "b1", text: "Tự chọn tool" }, { id: "b2", text: "Lặp đến khi xong" }] } },
  bars: { items: [{ id: "x", label: "Con mèo", value: 0.62 }, { id: "y", label: "thảm", value: 0.17 }, { id: "z", label: "khác", value: 0.21 }], unit: "%" },
  matrix: { rows: ["Q nó", "Q mèo"], cols: ["K con", "K mèo", "K thảm"], cells: [["0.1", "0.8", "0.1"], ["0.2", "0.6", "0.2"]] },
  timeline: { events: [{ id: "e1", when: "2017", label: "Transformer" }, { id: "e2", when: "2020", label: "GPT-3" }, { id: "e3", when: "2023", label: "Agents" }] },
  tree: { root: { id: "r", label: "Agent", children: [{ id: "t", label: "Tools", children: [{ id: "t1", label: "Search" }, { id: "t2", label: "Code" }] }, { id: "m", label: "Memory" }] } },
  weigh: { query: "Được hoàn tiền trong bao lâu?", chips: "embedding", top: 2, merge: "Prompt gửi LLM", merge_query: true, result: "Bạn được hoàn tiền trong 30 ngày kể từ khi nhận hàng.",
    items: [["c1", "Hoàn tiền trong 30 ngày", 0.86], ["c2", "Điều kiện hoàn tiền", 0.79], ["c3", "Phí vận chuyển", 0.41], ["c4", "Giờ làm việc", 0.12], ["c5", "Đổi size", 0.08]]
      .map(([id, label, score]) => ({ id, label, score })) },
};
const ids = { flow: ["n1", "n2", "n3", "n4", "n5", "n6"], layers: ["a", "b", "c"], compare: ["a1", "b1", "b2"], bars: ["x", "y", "z"],
  matrix: ["r0c0", "r1c2", "row0", "col2"], timeline: ["e1", "e2", "e3"], tree: ["r", "t", "t1", "t2", "m"],
  weigh: ["c1", "c5", "query", "chips", "scores", "merge", "result"] };

test("every kind lays out inside its canvas and draws every id", () => {
  for (const [kind, data] of Object.entries(D)) {
    const L = layoutOf({ kind, title: "T", ...data, steps: [] });
    assert.ok(L.w > 0 && L.h > 0, kind);
    for (const s of L.shapes) {
      if (s.x != null) assert.ok(s.x >= 0 && s.x <= L.w + 1, `${kind} x ${s.x}`);
      if (s.y != null) assert.ok(s.y >= 0 && s.y <= L.h + 1, `${kind} y ${s.y}`);
    }
    const refs = new Set(L.shapes.map((s) => s.ref).filter(Boolean));
    for (const id of ids[kind]) assert.ok(refs.has(id), `${kind} has ${id}`);
  }
});

test("a tree parent sits above the middle of its children", () => {
  const L = layoutOf({ kind: "tree", ...D.tree, steps: [] });
  const box = (id) => L.shapes.find((s) => s.ref === id && s.type === "rect");
  const mid = (b) => b.x + b.w / 2;
  assert.ok(box("t").y < box("t1").y);
  assert.ok(Math.abs(mid(box("t")) - (mid(box("t1")) + mid(box("t2"))) / 2) < 1);
});

test("a step shows what it and the earlier steps named; the rest waits, never-named ids are there from the start", () => {
  const d = { kind: "layers", ...D.layers, steps: [{ say: "1", show: ["a"] }, { say: "2", show: ["b"], focus: "b" }] };
  assert.deepEqual([...visibleAt(d, 0)].sort(), ["a", "c"]);
  assert.deepEqual([...visibleAt(d, 1)].sort(), ["a", "b", "c"]);
});

test("a branching flow is laid out in levels: each node right of what points to it, siblings in one column", () => {
  const d = { kind: "flow", nodes: ["req", "ma", "a1", "a2", "mb", "b1", "b2"].map((id) => ({ id, label: id })),
    edges: [["req", "ma"], ["ma", "a1"], ["ma", "a2"], ["ma", "mb"], ["mb", "b1"], ["mb", "b2"]], steps: [] };
  const L = layoutOf(d);
  const box = (id) => L.shapes.find((s) => s.ref === id && s.type === "rect");
  assert.ok(box("req").x < box("ma").x && box("ma").x < box("a1").x && box("mb").x < box("b1").x);
  assert.equal(box("a1").x, box("a2").x); assert.equal(box("a2").x, box("mb").x);
  assert.equal(box("b1").x, box("b2").x);
  for (const s of L.shapes) if (s.type === "rect") assert.ok(s.x + s.w <= L.w + 1 && s.y + s.h <= L.h + 1);
});

test("weigh: one arc per item, a bar segment per taken item (plus the query), each in the colour of its item", () => {
  const L = layoutOf({ kind: "weigh", ...D.weigh, steps: [] });
  const of = (ref, type) => L.shapes.filter((s) => s.ref === ref && s.type === type);
  assert.equal(of("scores", "path").length, 5);
  const segs = of("merge", "rect").filter((s) => /seg/.test(s.cls));
  assert.equal(segs.length, 3);                                   // the query, then the 2 best items
  const itemTone = (id) => L.shapes.find((s) => s.ref === id && s.type === "rect").tone;
  assert.deepEqual(segs.slice(1).map((s) => s.tone), [itemTone("c1"), itemTone("c2")]);
  const arcs = of("scores", "path");
  assert.ok(arcs[0].width > arcs[4].width, "a closer item gets a thicker arc");
  const attention = layoutOf({ kind: "weigh", query: "nó", items: D.weigh.items, merge: "“nó” sau attention", steps: [] });
  assert.equal(attention.shapes.filter((s) => s.ref === "merge" && /seg/.test(s.cls)).length, 5);   // no top: every item is mixed in
});

