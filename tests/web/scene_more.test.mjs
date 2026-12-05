// The narrow, space, hub and loop scenes (js/terminology/diagram/scenes/): their pure parts — what a step shows and
// where things go. The look is checked in the browser.
import assert from "node:assert/strict";
import { test } from "node:test";
import { narrowLayout, narrowState } from "../../src/code/app/web/js/terminology/diagram/scenes/narrow.js";
import { spaceLayout, spaceState } from "../../src/code/app/web/js/terminology/diagram/scenes/space.js";
import { along, hubLayout } from "../../src/code/app/web/js/terminology/diagram/scenes/hub.js";
import { loopLayout, loopState } from "../../src/code/app/web/js/terminology/diagram/scenes/loop.js";

test("narrow: each added part closes the cloud in, to 14 % at the last; the answer is the latest part's", () => {
  const d = { task: "Viết mô tả.", answer: "Chung chung.", parts: ["role", "ctx", "fmt"].map((id) => ({ id, label: id, text: id, answer: `sau ${id}` })),
    steps: [{ say: "a", show: [] }, { say: "b", show: ["role"] }, { say: "c", show: ["ctx"] }, { say: "d", show: ["fmt"] }] };
  const S = [0, 1, 2, 3].map((k) => narrowState(d, k));
  assert.deepEqual(S.map((s) => s.n), [0, 1, 2, 3]);
  assert.equal(S[0].spread, 1);
  assert.ok(Math.abs(S[3].spread - 0.14) < 1e-9);
  assert.deepEqual(S.map((s) => s.answer), ["Chung chung.", "sau role", "sau ctx", "sau fmt"]);
  assert.equal(narrowLayout(d).dots.length, 56);
});

test("space: a closer meaning sits closer to ★; the circle falls between the k-th and the next nearest", () => {
  const d = { query: "q", top: 2, groups: [{ name: "a", items: [{ label: "x", score: .86 }, { label: "y", score: .79 }, { label: "z", score: .64 }] },
    { name: "b", items: [{ label: "u", score: .41 }, { label: "v", score: .12 }] }], steps: [{ say: "s", show: ["points"] }, { say: "t", show: ["nearest"] }] };
  const L = spaceLayout(d), r = Object.fromEntries(L.items.map((it) => [it.label, it.r]));
  assert.ok(r.x < r.y && r.y < r.z && r.z < r.u && r.u < r.v);
  assert.deepEqual(L.near.map((it) => it.label), ["x", "y"]);
  assert.ok(L.radius > r.y && L.radius < r.z);
  for (const it of L.items) assert.ok(it.x > L.F.x && it.x < L.F.x + L.F.w && it.y > L.F.y && it.y < L.F.y + L.F.h, it.label);
  assert.ok(!spaceState(d, 0).vis.has("nearest") && spaceState(d, 1).vis.has("nearest"));
});

test("hub: the counts come from the lists; the packet's route starts at the app and ends at the tool", () => {
  const d = { left: ["A", "B", "C"], right: ["P", "Q", "R", "S"], call: { from: "B", to: "R" } };
  const L = hubLayout(d);
  assert.equal(L.many, 12);
  assert.equal(L.few, 7);
  const [x0, y0] = along(L.route, 0), [x1, y1] = along(L.route, 1);
  assert.deepEqual([x0, y0], [L.from.x + L.bw, L.from.y + L.bh / 2]);
  assert.deepEqual([x1, y1], [L.to.x, L.to.y + L.bh / 2]);
  assert.equal(L.from.t, "B");
  assert.equal(L.to.t, "R");
});

test("loop: stations fit left of the log; arcs draw between visited stations, the last one when the loop is done", () => {
  const stations = ["a", "b", "c", "d", "e"].map((id) => ({ id, label: id }));
  const d = { stations, log: [{ id: "l0", text: "x" }],
    steps: [{ say: "0", show: ["l0"], focus: "center" }, { say: "1", show: ["a"] }, { say: "2", show: ["b"] }, { say: "3", show: ["c", "d", "e", "done"] }] };
  const L = loopLayout(d);
  for (const s of L.stations) assert.ok(s.x - L.pw / 2 >= 0 && s.x + L.pw / 2 <= 398, s.id);
  assert.deepEqual(loopState(d, 2).arcs, [true, false, false, false, false]);
  assert.deepEqual(loopState(d, 3).arcs, [true, true, true, true, true]);
  assert.deepEqual([...loopState(d, 2).now], ["b"]);
});
