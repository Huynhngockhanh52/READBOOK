// Modules, functional areas and what a ribbon command does (js/shell/modules.js, js/shell/router.js).
import test from "node:test";
import assert from "node:assert/strict";
import { MODULES, modulesFor } from "../../src/code/app/web/js/shell/modules.js";
import { cmdInfo, groupOfArea, homeArea, legacyArea, nextState, openModule } from "../../src/code/app/web/js/shell/router.js";

const admin = { kind: "admin", role: "admin" };
const cls = { kind: "class", role: "viewer", learn: true, lecture: false };
const viewer = { kind: "viewer", role: "viewer" };

test("seven modules with English names and unique command keys", () => {
  assert.deepEqual(MODULES.map((m) => m.label), ["Library", "Management", "Translate", "Slide", "Pipeline", "Terminology", "Account"]);
  const keys = MODULES.flatMap((m) => m.groups.flatMap((g) => g.cmds.map((c) => c.key)));
  assert.equal(new Set(keys).size, keys.length);
});

test("who sees which module", () => {
  assert.equal(modulesFor(admin).length, 7);
  assert.deepEqual(modulesFor(cls).map((m) => m.key), ["library", "translate"]);
  assert.deepEqual(modulesFor({ ...cls, learn: false, lecture: true }).map((m) => m.key), ["library", "slide"]);
  assert.deepEqual(modulesFor(viewer).map((m) => m.key), ["library"]);
});

test("a class account gets no processing, no queue and no add-book button", () => {
  const tr = modulesFor(cls).find((m) => m.key === "translate");
  const keys = tr.groups.flatMap((g) => g.cmds.map((c) => c.key));
  assert.ok(keys.includes("tread") && keys.includes("tbi"));
  assert.ok(!keys.includes("trun") && !keys.includes("tq") && !keys.includes("tadd"));
});

test("command info and the group of an area", () => {
  const i = cmdInfo("ascan");
  assert.equal(i.mod, "admin"); assert.equal(i.area, "books"); assert.equal(i.cmd.focus, "#tool-scan");
  assert.equal(cmdInfo("mmap").area, "map");                      // a command may name its own area
  assert.equal(groupOfArea("terms", "map").name, "Tra cứu");
  assert.equal(homeArea("admin"), "over");
  assert.equal(cmdInfo("nope"), null);
});

test("opening a module goes back to the area used last there", () => {
  let s = { mod: "admin", area: "toc", last: {} };
  s = openModule(s, "slide");
  assert.equal(s.mod, "slide"); assert.equal(s.area, "list"); assert.equal(s.last.admin, "toc");
  s = openModule(s, "admin");
  assert.equal(s.area, "toc");
});

test("a sub-command keeps its area and brings its region into focus", () => {
  const s = nextState({ mod: "admin", area: "books", last: {} }, "ascan");
  assert.equal(s.area, "books"); assert.equal(s.focus, "#tool-scan"); assert.equal(s.changed, false);
  const t = nextState({ mod: "admin", area: "over", last: {} }, "ascan");
  assert.equal(t.changed, true); assert.equal(t.area, "books");
});

test("dock, mode, view and filter commands are actions", () => {
  const d = nextState({ mod: "slide", area: "view", last: {} }, "sq");
  assert.deepEqual(d.action, { type: "dock", value: "queue" }); assert.equal(d.area, "view"); assert.equal(d.changed, false);
  const onMonitor = nextState({ mod: "slide", area: "monitor", last: {} }, "sq");
  assert.equal(onMonitor.action, null); assert.equal(onMonitor.focus, "#mon-queue");
  const m = nextState({ mod: "translate", area: "list", last: {} }, "tbi");
  assert.deepEqual(m.action, { type: "mode", value: "bi" }); assert.equal(m.area, "read"); assert.equal(m.changed, true);
  const v = nextState({ mod: "library", area: "lib", last: {} }, "llist");
  assert.deepEqual(v.action, { type: "view", value: "list" });
  const p = nextState({ mod: "library", area: "road", last: {} }, "lfilter");
  assert.deepEqual(p.action, { type: "pop", value: "filter" }); assert.equal(p.area, "lib");
});

test("old saved places map to the new modules", () => {
  assert.deepEqual(legacyArea("management", "library"), { mod: "library", area: "lib" });
  assert.deepEqual(legacyArea("management", "roadmap"), { mod: "library", area: "road" });
  assert.deepEqual(legacyArea("management", "admin"), { mod: "admin", area: "over" });
  assert.deepEqual(legacyArea("terminology", null), { mod: "terms", area: "notes" });
  assert.deepEqual(legacyArea("weird", null), { mod: "library", area: "lib" });
});
