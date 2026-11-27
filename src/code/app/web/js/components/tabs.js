// Top navigation in two rows, so every field is one click away without scrolling sideways:
//   row 1: "Tất cả" and the groups of taxonomy.txt ("[Group]" lines);
//   row 2: the top-level fields of the active group (the group of the chosen field, or the group chosen alone).
import { fieldStyle } from "../fieldStyle.js";
import { activeGroup, fieldCounts, rootGroups, setState, state, topOf } from "../store.js";
import { h, keepFocus, mount } from "../utils.js";

export function initTabs(root) {
  root.addEventListener("click", (e) => {
    const group = e.target.closest("[data-group]");
    if (group) { setState({ selectedField: null, group: group.dataset.group || null }); return; }
    const tab = e.target.closest("[data-tab]");
    if (tab) setState({ selectedField: Number(tab.dataset.tab), group: null });
  });
}

export function renderTabs(root) {
  const counts = fieldCounts();
  const groups = rootGroups().filter((g) => g.group);
  const active = activeGroup();
  const activeTop = state.selectedField == null ? null : topOf(state.selectedField)?.id ?? null;
  const fields = groups.find((g) => g.group === active)?.fields || [];
  keepFocus(root, () => mount(root,
    h("div", { class: "tab-row groups", role: "group", "aria-label": "Nhóm lĩnh vực" },
      groupTab("", "Tất cả", counts.get("all"), active == null, null),
      groups.map(({ group, fields: fs }) => groupTab(group, group, counts.get(`g:${group}`) || 0, active === group,
        fieldStyle(fs[0]).color))),
    fields.length ? h("div", { class: "tab-row fields", role: "group", "aria-label": `Lĩnh vực trong ${active}` },
      fields.map((f) => tab(f, counts.get(f.id) || 0, activeTop === f.id))) : null,
  ));
}

function groupTab(key, label, count, on, color) {
  return h("button", {
    type: "button", class: "tab grp", "data-group": key, "data-key": `grp-${key || "all"}`,
    "aria-current": on && state.selectedField == null ? "page" : null, "aria-pressed": String(on),
    style: color ? `--accent:${color}` : null,
  }, color ? h("span", { class: "dot", "aria-hidden": "true" }) : null, label, h("span", { class: "tab-n" }, count));
}

function tab(field, count, on) {
  const style = fieldStyle(field);
  return h("button", {
    type: "button", class: "tab sub", "data-tab": field.id, "data-key": `tab-${field.id}`,
    "aria-current": on ? "page" : null, style: `--accent:${style.color}`,
  }, h("span", { class: "dot", "aria-hidden": "true" }), field.name, h("span", { class: "tab-n" }, count));
}
