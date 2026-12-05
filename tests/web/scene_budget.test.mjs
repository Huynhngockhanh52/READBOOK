// The "budget" scene (js/terminology/diagram/scenes/budget.js): a context window as a fixed budget. Its pure part:
// the scale (the fullest state fits the width) and what each step pours in, cuts down or leaves free.
import assert from "node:assert/strict";
import { test } from "node:test";
import { budgetLayout, budgetState } from "../../src/code/app/web/js/terminology/diagram/scenes/budget.js";

const D = {
  kind: "budget", capacity: 128, unit: "K", key: "q",
  parts: [["sys", 2], ["tools", 6], ["mem", 30], ["docs", 120], ["hist", 48], ["q", 1]].map(([id, size]) => ({ id, label: id, size })),
  stages: [{ id: "select", sizes: { docs: 18 } }, { id: "compress", sizes: { hist: 6, mem: 3 } }, { id: "trim", sizes: { tools: 2 } }],
  steps: [{ say: "a", show: [] }, { say: "b", show: ["fill"] }, { say: "c", show: ["select"] }, { say: "d", show: ["compress"] }, { say: "e", show: ["trim"] }],
};

test("budget: the fullest state (207K) fits the width, the limit sits at the capacity", () => {
  const L = budgetLayout(D);
  assert.ok(Math.abs(L.X0 + 207 * L.px - (L.W - 24)) < .01);
  assert.ok(Math.abs(L.limit - (L.X0 + 128 * L.px)) < .01);
});

test("budget: nothing, then everything poured in (overflow, the question cut), then each stage cuts down", () => {
  const S = [0, 1, 2, 3, 4].map((k) => budgetState(D, k));
  assert.deepEqual(S.map((s) => s.filled), [false, true, true, true, true]);
  assert.deepEqual(S.map((s) => s.total), [207, 207, 105, 36, 32]);
  assert.deepEqual(S.map((s) => s.over), [0, 79, 0, 0, 0]);
  assert.equal(S[1].keyCut, true);
  assert.equal(S[4].keyCut, false);
  assert.deepEqual(S[4].sizes, [2, 2, 3, 18, 6, 1]);
});
