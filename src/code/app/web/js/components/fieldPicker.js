// Checkbox tree for choosing up to N fields of a book.
import { tree } from "../store.js";
import { h } from "../utils.js";

/** Returns { el, value() } ; value() gives the chosen field ids. */
export function fieldPicker(selectedIds, max) {
  const chosen = new Set(selectedIds);
  const counter = h("span", { class: "picker-count", "aria-live": "polite" });
  const list = h("div", { class: "picker" });

  function refresh() {
    counter.textContent = `Đã chọn ${chosen.size}/${max} lĩnh vực`;
    counter.classList.toggle("full", chosen.size >= max);
    list.querySelectorAll("input").forEach((box) => {
      box.disabled = !box.checked && chosen.size >= max;
    });
  }

  function branch(fields) {
    return h("ul", {}, fields.map((f) => h("li", {},
      h("label", { class: `d${f.depth}` },
        h("input", {
          type: "checkbox", value: f.id, checked: chosen.has(f.id),
          onChange: (e) => { e.target.checked ? chosen.add(f.id) : chosen.delete(f.id); refresh(); },
        }),
        h("span", {}, f.name)),
      tree.children.get(f.id) ? branch(tree.children.get(f.id)) : null)));
  }

  list.append(branch(tree.roots));
  refresh();
  return {
    el: h("div", {}, counter, list),
    value: () => [...chosen],
  };
}
