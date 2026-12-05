// Where you are (module + functional area) and what a ribbon command changes. Pure functions over MODULES.
import { MODULES } from "./modules.js";

const byKey = new Map(MODULES.map((m) => [m.key, m]));
export const moduleOf = (key) => byKey.get(key) || null;
export const areaOfCmd = (group, cmd) => cmd.area || group.area;
export const homeArea = (mod) => moduleOf(mod)?.home ?? null;

/** {mod, group, cmd, area} of a command key, or null. */
export function cmdInfo(key) {
  for (const m of MODULES) for (const g of m.groups) for (const c of g.cmds) if (c.key === key) return { mod: m.key, group: g, cmd: c, area: areaOfCmd(g, c) };
  return null;
}

/** The group that owns an area (a group may hold commands of two areas, e.g. Thuật ngữ + Bản đồ). */
export function groupOfArea(mod, area) {
  return moduleOf(mod)?.groups.find((g) => g.cmds.some((c) => areaOfCmd(g, c) === area)) || null;
}

/** Switch to a module: back to the area it showed last time, else its home. */
export function openModule(s, mod) {
  const last = { ...s.last, [s.mod]: s.area };
  return { mod, area: last[mod] || homeArea(mod), last, focus: null, action: null, changed: mod !== s.mod };
}

/**
 * What pressing a command does from state s = {mod, area, last}:
 * {mod, area, last, focus (selector | null), action ({type, value} | null), changed (the page must be drawn)}.
 * Dock commands never change the area; on the monitor page they focus its queue / log instead.
 */
export function nextState(s, key) {
  const info = cmdInfo(key);
  if (!info) return { ...s, focus: null, action: null, changed: false };
  const base = info.mod === s.mod ? { ...s } : openModule(s, info.mod);
  const act = info.cmd.act || null;
  if (act?.type === "dock") {
    if (base.area === "monitor") return { ...base, focus: act.value === "queue" ? "#mon-queue" : "#mon-log", action: null, changed: info.mod !== s.mod };
    return { ...base, focus: null, action: act, changed: info.mod !== s.mod };
  }
  const changed = info.mod !== s.mod || info.area !== s.area;
  const last = changed && info.mod === s.mod ? { ...base.last, [s.mod]: s.area } : base.last;
  return { mod: info.mod, area: info.area, last, focus: info.cmd.focus || null, action: act, changed };
}

/** Old remembered places (state.area + state.page before the ribbon) → {mod, area}. */
export function legacyArea(area, page) {
  if (area === "management") return page === "admin" ? { mod: "admin", area: "over" } : page === "roadmap" ? { mod: "library", area: "road" } : { mod: "library", area: "lib" };
  const mod = { translate: "translate", slide: "slide", pipeline: "pipeline", terminology: "terms", account: "account" }[area];
  return mod ? { mod, area: homeArea(mod) } : { mod: "library", area: "lib" };
}
