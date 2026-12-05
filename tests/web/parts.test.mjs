// Shared parts (js/parts/*): counting books on the field tree, the active-filter chips of the library.
import test from "node:test";
import assert from "node:assert/strict";
import { countTree } from "../../src/code/app/web/js/parts/treeCount.js";
import { activeFilters } from "../../src/code/app/web/js/library/filters.js";

// 1 AI › 2 Agents › 3 Memory ; 4 Security
const parent = new Map([[1, null], [2, 1], [3, 2], [4, null]]);

test("a book counts once on its field and every ancestor", () => {
  const c = countTree([[3], [2, 3], [4], []], parent);
  assert.equal(c.get(3), 2);
  assert.equal(c.get(2), 2);          // book 2 is on 2 and 3: still one book on 2
  assert.equal(c.get(1), 2);
  assert.equal(c.get(4), 1);
  assert.equal(c.has(99), false);
});

test("unknown field ids are skipped", () => {
  assert.equal(countTree([[42]], parent).size, 0);
});

test("active filters: one chip per filter, none for the defaults", () => {
  const base = { selectedField: null, group: null, mark: "all", level: "all", status: "all", format: "all", tag: null, query: "", quick: null };
  assert.deepEqual(activeFilters(base, () => ""), []);
  const chips = activeFilters({ ...base, selectedField: 3, mark: "yeu_thich", level: "co_ban", tag: "MCP", query: "agent" }, (id) => `F${id}`);
  assert.deepEqual(chips.map((c) => c.key), ["selectedField", "mark", "level", "tag", "query"]);
  assert.equal(chips[0].label, "F3");
  assert.deepEqual(chips[1].reset, { mark: "all" });
  assert.deepEqual(chips[0].reset, { selectedField: null, group: null });
});
