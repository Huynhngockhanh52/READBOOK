// The "predict" scene (js/terminology/diagram/scenes/predict.js): an LLM writing token by token. Its pure part:
// where tokens and bars go, and what each step shows (a later round's bars replace the earlier ones).
import assert from "node:assert/strict";
import { test } from "node:test";
import { predictLayout, predictState } from "../../src/code/app/web/js/terminology/diagram/scenes/predict.js";

const round = (pick, ...opts) => ({ options: opts.map(([label, p]) => ({ label, p })), pick });
const D = {
  kind: "predict", context: ["Con", "mèo", "nằm", "trên", "tấm"],
  rounds: [round("thảm", ["thảm", .62], ["ghế", .14], ["sàn", .11], ["giường", .08], ["(khác)", .05]), round(".", [".", .48], ["và", .21], ["rất", .12])],
  steps: [{ say: "a", show: [] }, { say: "b", show: ["model"] }, { say: "c", show: ["dist1"] }, { say: "d", show: ["pick1"] }, { say: "e", show: ["dist2", "pick2"] }],
};

test("predict: the context and the picked tokens fit the width, the bars follow p", () => {
  const L = predictLayout(D);
  assert.deepEqual(L.toks.map((t) => t.t), ["Con", "mèo", "nằm", "trên", "tấm", "thảm", "."]);
  assert.deepEqual(L.toks.map((t) => t.made), [-1, -1, -1, -1, -1, 0, 1]);
  const last = L.toks[L.toks.length - 1];
  assert.ok(last.x + last.w <= L.W - 16);
  assert.ok(Math.abs(L.scale * .62 - L.B.w) < .01, "the largest p fills the bar width");
  assert.ok(L.H >= L.B.y + 5 * L.B.s, "room for the longest round");

  const long = { ...D, context: Array.from({ length: 12 }, (_, i) => `token${i}`) };
  const L2 = predictLayout(long), end = L2.toks[L2.toks.length - 1];
  assert.ok(end.x + end.w <= L2.W - 16, "a long context shrinks to fit");
});

test("predict: the model, then a round's bars, then its pick; the next round replaces the bars", () => {
  const S = [0, 1, 2, 3, 4].map((k) => predictState(D, k));
  assert.ok(S[0].vis.has("context") && !S[0].vis.has("model"));
  assert.ok(S[1].vis.has("model"));
  assert.deepEqual(S.map((s) => s.round), [-1, -1, 0, 0, 1]);
  assert.deepEqual(S.map((s) => s.picked), [[false, false], [false, false], [false, false], [true, false], [true, true]]);
});
