// Addresses of the pages (js/shell/url.js): every module and area has a path, nothing deeper.
import assert from "node:assert/strict";
import { test } from "node:test";
import { fromPath, toPath } from "../../src/code/app/web/js/shell/url.js";

const AREAS = { library: ["lib", "road"], admin: ["over", "books", "fields", "toc", "paths", "monitor"],
  translate: ["list", "read", "proc", "monitor"], slide: ["list", "view", "proc", "monitor"], pipeline: ["main", "monitor"],
  terms: ["notes", "terms", "study", "map", "proc", "monitor"], account: ["acc", "grant"] };

test("every module and area goes to a path and back", () => {
  for (const [mod, areas] of Object.entries(AREAS)) for (const area of areas) {
    const path = toPath({ mod, area });
    assert.deepEqual(fromPath(path), { mod, area }, path);
  }
  assert.equal(toPath({ mod: "admin", area: "books" }), "/management/books");
  assert.equal(toPath({ mod: "library", area: "lib" }), "/library");
  assert.equal(toPath({ mod: "terms", area: "proc" }), "/terminology/process");
});

test("unknown or empty paths give null", () => {
  for (const p of ["/", "", "/nothing", "/library/nope", "/api/library", "/translate/read/2026/x"]) assert.equal(fromPath(p), null, p);
});
