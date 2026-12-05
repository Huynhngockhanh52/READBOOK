// The "tokens" scene (js/terminology/diagram/scenes/tokens.js): token chips wrap inside the width; a step shows rows,
// then the cut, the ids and the counts.
import assert from "node:assert/strict";
import { test } from "node:test";
import { tokensLayout, tokensState } from "../../src/code/app/web/js/terminology/diagram/scenes/tokens.js";

const long = Array.from({ length: 30 }, (_, i) => ({ t: ` word${i}`, id: 1000 + i }));
const D = {
  rows: [{ id: "en", label: "Tiếng Anh", text: "Tokenization splits text", tokens: [{ t: "Token", id: 3404 }, { t: "ization", id: 2065 }, { t: " splits", id: 30778 }, { t: " text", id: 1495 }] },
    { id: "long", label: "Dài", text: long.map((t) => t.t).join(""), tokens: long }],
  steps: [{ say: "a", show: ["en"] }, { say: "b", show: ["split"] }, { say: "c", show: ["ids", "long"] }, { say: "d", show: ["count"] }],
};

test("tokens: chips stay inside the width, wrapping to more lines, and rows do not overlap", () => {
  const L = tokensLayout(D);
  for (const r of L.rows) for (const c of r.chips) assert.ok(c.x >= 24 && c.x + c.w <= L.W - 24, `${r.id} ${c.t}`);
  const lines = new Set(L.rows[1].chips.map((c) => c.y));
  assert.ok(lines.size > 1, "a long row wraps");
  assert.ok(L.rows[1].top > Math.max(...L.rows[0].chips.map((c) => c.y)), "the second row starts under the first");
  assert.ok(L.H > Math.max(...L.rows[1].chips.map((c) => c.y)));
});

test("tokens: the raw text first, then the cut, the ids and the counts", () => {
  const S = [0, 1, 2, 3].map((k) => tokensState(D, k));
  assert.deepEqual(S.map((s) => s.rows), [[true, false], [true, false], [true, true], [true, true]]);
  assert.deepEqual(S.map((s) => [s.split, s.ids, s.count]), [[false, false, false], [true, false, false], [true, true, false], [true, true, true]]);
});
