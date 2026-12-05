// The ribbon under the top bar: the groups of the current module (big buttons for the main functions, stacked
// small buttons for the sub-functions), a marker under the shown area / focused command, ScreenTips, fold (Ctrl+F1).
import { h, mount, storage } from "../utils.js";
import { ico } from "./icons.js";
import { DESC } from "./modules.js";
import { areaOfCmd } from "./router.js";

let box, clip, marker, tipEl, tipTimer = 0, onCommand = () => {};

export function initRibbon(el, { onCmd }) {
  box = el;
  onCommand = onCmd;
  marker = h("span", { class: "rb-marker", "aria-hidden": "true" });
  clip = h("div", { class: "rb-clip" }, h("div", { class: "rb-ribbon", id: "rb-ribbon", role: "toolbar", "aria-label": "Chức năng" }), marker);
  mount(box, h("div", { class: "rb-shell" }, clip));
  tipEl = h("div", { class: "rb-tip", role: "tooltip" });
  document.body.append(tipEl);
  if (storage.get("ribbonFolded", false)) document.body.classList.add("rb-folded");
  document.addEventListener("keydown", (e) => { if (e.ctrlKey && e.key === "F1") { e.preventDefault(); toggleFold(); } });
  document.addEventListener("click", (e) => { if (document.body.classList.contains("rb-peek") && !e.target.closest(".rb")) document.body.classList.remove("rb-peek"); });
  window.addEventListener("resize", () => moveMarker());
}

export function toggleFold() {
  const folded = document.body.classList.toggle("rb-folded");
  document.body.classList.remove("rb-peek");
  storage.set("ribbonFolded", folded);
}
/** While folded, a click on a module tab lets the ribbon slide down until something is chosen. */
export function peek() { if (document.body.classList.contains("rb-folded")) document.body.classList.add("rb-peek"); }

/**
 * Draw the groups of `mod` (a module of modules.js, already filtered for the user).
 * isOn(cmd) says whether a command shows as pressed; live says the queue has a running run.
 */
export function paintRibbon(mod, area, { isOn = () => false, focus = null, live = false, swap = false } = {}) {
  const ribbon = clip.querySelector(".rb-ribbon");
  ribbon.style.setProperty("--accent", `var(${mod.color})`);
  const shownGroup = mod.groups.find((g) => g.cmds.some((c) => areaOfCmd(g, c) === area));
  const button = (c) => h("button", { type: "button", class: `rb-cmd${c.small ? " small" : ""}${isOn(c) || c.key === focus ? " on" : ""}`, "data-cmd": c.key,
    onClick: () => { hideTip(); document.body.classList.remove("rb-peek"); onCommand(c.key); },
    onMouseenter: (e) => { clearTimeout(tipTimer); tipTimer = setTimeout(() => showTip(e.currentTarget, mod, c), 450); }, onMouseleave: hideTip },
    h("span", { class: "rb-ic" }, ico(c.icon, c.small ? 15 : 22)), h("span", { class: "rb-lb" }, c.label),
    c.nw ? h("b", { class: "rb-new" }, "MỚI") : null, c.live && live ? h("b", { class: "rb-live", title: "Có lượt đang chạy" }) : null);
  mount(ribbon, mod.groups.map((g) => {
    const big = g.cmds.filter((c) => !c.small), small = g.cmds.filter((c) => c.small), cols = [];
    for (let i = 0; i < small.length; i += 3) cols.push(small.slice(i, i + 3));
    return h("div", { class: `rb-grp${g === shownGroup ? " area" : ""}${g.area === "monitor" ? " watch" : ""}` },
      h("div", { class: "rb-cmds" }, big.map(button), cols.map((col) => h("div", { class: "rb-scol" }, col.map(button)))),
      h("div", { class: "rb-gname" }, g.name));
  }));
  if (swap) { ribbon.classList.remove("swap"); void ribbon.offsetWidth; ribbon.classList.add("swap"); }
  requestAnimationFrame(() => moveMarker(focus));
}

/** The marker sits under the focused command, else under the commands of the shown area's group. */
export function moveMarker(focus) {
  if (!clip) return;
  const target = (focus && clip.querySelector(`.rb-cmd[data-cmd="${focus}"]`)) || clip.querySelector(".rb-cmd.on.small, .rb-grp.area .rb-cmds");
  if (!target) { marker.style.opacity = 0; return; }
  const c = clip.getBoundingClientRect(), r = target.getBoundingClientRect(), pad = target.classList.contains("rb-cmd") ? 12 : 4;
  marker.style.opacity = 1;
  marker.style.left = `${r.left - c.left + pad}px`;
  marker.style.width = `${Math.max(12, r.width - pad * 2)}px`;
}

function showTip(btn, mod, c) {
  const g = mod.groups.find((x) => x.cmds.includes(c));
  tipEl.style.setProperty("--accent", `var(${mod.color})`);
  mount(tipEl, h("span", { class: "rb-tip-p" }, h("i"), `${mod.label} › ${g?.name || ""}`), h("b", {}, c.label), DESC[c.key] ? h("span", { class: "rb-tip-d" }, DESC[c.key]) : null);
  const r = btn.getBoundingClientRect();
  tipEl.style.left = `${Math.min(innerWidth - 290, Math.max(8, r.left))}px`;
  tipEl.style.top = `${r.bottom + 8}px`;
  tipEl.classList.add("show");
}
function hideTip() { clearTimeout(tipTimer); tipEl?.classList.remove("show"); }
