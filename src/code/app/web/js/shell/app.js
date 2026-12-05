// The shell controller: which module and area are shown, what a ribbon command does, and the page registry.
// Each module registers {el(area), render(el, area), actions?, isOn?(cmd, area), onState?(state, patch, area)}.
// The address bar follows (shell/url.js, /<module>/<area>): every shown page pushes its path; Back / Forward and a
// pasted link open that page.
import { storage } from "../utils.js";
import { modulesFor } from "./modules.js";
import { legacyArea, nextState, openModule } from "./router.js";
import { moveMarker, paintRibbon } from "./ribbon.js";
import { spotlight, clearSpotlight } from "./spotlight.js";
import { paintTabs, selectTab } from "./topbar.js";
import { fromPath, toPath } from "./url.js";

const pages = new Map();
const dock = { action: () => {}, isOn: () => false, live: () => false, place: () => {} };
let mods = [], nav = { mod: "library", area: "lib", last: {} }, focus = null, shownEl = null;

export const registerPage = (mod, page) => pages.set(mod, page);
export const setDockHooks = (hooks) => Object.assign(dock, hooks);
export const currentNav = () => ({ mod: nav.mod, area: nav.area });
const modDef = (key) => mods.find((m) => m.key === key);
const hasArea = (m, area) => m?.groups.some((g) => g.area === area || g.cmds.some((c) => c.area === area));

/** After login: the user's modules, the remembered place (or the old area/page), the first page. */
let isClassUser = false;
export function startShell(user, tabsEl) {
  mods = modulesFor(user);
  isClassUser = user?.kind === "class";
  nav = { ...placeOf(fromPath(location.pathname)), last: storage.get("navLast", {}) };
  paintTabs(tabsEl, mods, nav.mod, openMod);
  show(true, "replace");
  window.addEventListener("popstate", () => {                 // Back / Forward: the page of the address, no new entry
    const at = fromPath(location.pathname);
    if (!at || location.pathname === hereNow()) return;        // only the #sach- of the book window changed
    nav = { ...placeOf(at), last: { ...nav.last, [nav.mod]: nav.area } };
    focus = null;
    show(true, "none");
  });
}

/** The page an address asks for; else the place remembered last time. */
function placeOf(at) {
  if (at && modDef(at.mod) && (at.area === "monitor" || hasArea(modDef(at.mod), at.area))) return { mod: at.mod, area: at.area };
  let start = storage.get("nav", null) || legacyArea(storage.get("area", "management"), storage.get("page", "library"));
  if (!modDef(start.mod)) start = isClassUser && mods[1] ? { mod: mods[1].key } : { mod: mods[0].key };   // a class goes to its reading
  const m = modDef(start.mod);
  return { mod: m.key, area: hasArea(m, start.area) ? start.area : m.home };
}

const hereNow = () => toPath(nav);

/** Put the shown page in the address bar. how: "push" (a new entry for Back), "replace" (same entry; keeps a
 * #sach-<id> the book window reads at start), "none". */
export function syncUrl(how = "push") {
  const path = hereNow();
  if (how === "none" || path === location.pathname) return;
  if (how === "replace") history.replaceState(null, "", path + location.hash);
  else history.pushState(null, "", path);
}

function openMod(key) {
  const s = openModule(nav, key);
  const m = modDef(key);
  nav = { mod: key, area: hasArea(m, s.area) ? s.area : m.home, last: s.last };
  focus = null;
  show(true);
}

/** Press a ribbon command (also used by links inside pages: go("abooks")). */
export function go(key) {
  const s = nextState(nav, key);
  if (!modDef(s.mod)) return;
  if (s.action?.type === "dock") { if (s.mod !== nav.mod) { nav = { ...nav, ...s }; show(true); } dock.action(s.action.value); repaint(); return; }
  const page = pages.get(s.mod);
  const changed = s.changed;
  nav = { mod: s.mod, area: s.area, last: s.last };
  focus = s.focus ? key : null;
  if (s.action) page?.actions?.[s.action.type]?.(s.action.value, { area: s.area, beforeRender: changed });
  if (changed) show(s.mod !== currentModOnScreen);
  else if (s.action && page?.refreshOnAction !== false) { renderPage(); repaint(); }
  else repaint();
  if (s.action?.type === "pop") setTimeout(() => page?.actions?.popOpen?.(s.action.value, document.querySelector(`.rb-cmd[data-cmd="${key}"]`)), changed ? 150 : 0);
  if (s.focus) setTimeout(() => spotlight(s.focus, () => { focus = null; repaint(); }), changed ? 150 : 0);
}

/** Show an area of the current module directly (links inside pages, the monitor's "back"). */
export function showArea(mod, area) {
  const m = modDef(mod);
  if (!m) return;
  const swap = mod !== nav.mod;
  nav = { mod, area: hasArea(m, area) ? area : m.home, last: { ...nav.last, [nav.mod]: nav.area } };
  focus = null;
  show(swap);
}

let currentModOnScreen = null;
function show(swap, how = "push") {
  clearSpotlight();
  storage.set("nav", { mod: nav.mod, area: nav.area });
  storage.set("navLast", nav.last);
  const m = modDef(nav.mod);
  document.documentElement.style.setProperty("--accent", `var(${m.color})`);
  document.body.dataset.mod = nav.mod;
  selectTab(nav.mod, m.color);
  renderPage();
  paintRibbon(m, nav.area, { isOn, focus, live: dock.live(), swap });
  dock.place(nav.mod, nav.area);
  currentModOnScreen = nav.mod;
  syncUrl(how);
  window.scrollTo({ top: 0 });
}

function renderPage() {
  const page = pages.get(nav.mod);
  const el = nav.area === "monitor" ? pages.get("_monitor")?.el() : page?.el(nav.area);
  document.querySelectorAll("main.page").forEach((p) => { p.hidden = p !== el; });
  shownEl = el;
  if (!el) return;
  if (nav.area === "monitor") pages.get("_monitor").render(el, nav.mod, nav.last[nav.mod]);
  else page.render(el, nav.area);
}

const isOn = (c) => c.key === focus || (c.act?.type === "dock" ? dock.isOn(c.act.value, nav.area) : !!pages.get(nav.mod)?.isOn?.(c, nav.area));
export function repaint() { const m = modDef(nav.mod); if (m) paintRibbon(m, nav.area, { isOn, focus, live: dock.live() }); }

/** The library changed (store): let the shown page redraw what depends on it. */
export function refresh(state, patch) {
  const page = pages.get(nav.mod);
  if (nav.area !== "monitor" && shownEl && page?.onState) page.onState(state, patch, nav.area, shownEl);
  moveMarker(focus);
}
