// Page header: where you are, the numbers, and either the field overview tiles or the sub-field chips.
import { fieldStyle } from "../fieldStyle.js";
import { fieldCounts, fieldTrail, isAdmin, LEVEL_LABELS, rootGroups, sampleCovers, setState, shownChildren, state, statsOf,
  STATUS_LABELS, visibleBooks } from "../store.js";
import { h, icon, ICONS, keepFocus, mount, storage } from "../utils.js";

// Folding: the numbers and the overview tiles can be folded away to get to the list at once (remembered),
// and every group of the overview ("Cybersecurity", …) folds on its own.
let folded = storage.get("heroFolded", false);
const closedGroups = new Set(storage.get("closedGroups", []));
let hero = null;

export function initHero(root) {
  root.addEventListener("click", (e) => {
    const pick = e.target.closest("[data-pick]");
    if (pick) {
      const [key, value] = pick.dataset.pick.split(":");
      setState({ [key]: state[key] === value ? "all" : value });
      return;
    }
    const target = e.target.closest("[data-field]");
    if (target) setState({ selectedField: target.dataset.field === "" ? null : Number(target.dataset.field) });
  });
}

function foldButton() {
  return h("button", { type: "button", class: "btn ghost small hero-fold", "aria-expanded": String(!folded), "data-key": "hero-fold",
    title: folded ? "Hiện số liệu và các ô lĩnh vực" : "Thu gọn để xem danh sách sách ngay",
    onClick: () => { folded = !folded; storage.set("heroFolded", folded); renderHero(hero); } },
  icon(ICONS.chevron, 14), folded ? "Mở rộng" : "Thu gọn");
}

function groupSection({ group, fields }, counts) {
  const open = !closedGroups.has(group);
  const total = counts.get(`g:${group}`) || 0;            // books, each counted once
  return h("section", { class: `ov-group${open ? "" : " closed"}`, "aria-label": group || "Other" },
    group ? h("button", { type: "button", class: "ov-grp", "aria-expanded": String(open), "data-key": `ovg-${group}`,
      onClick: () => {
        if (open) closedGroups.add(group); else closedGroups.delete(group);
        storage.set("closedGroups", [...closedGroups]);
        renderHero(hero);
      } }, icon(ICONS.chevron, 14), group, h("span", { class: "ov-grp-n" }, `${fields.length} lĩnh vực, ${total} cuốn`)) : null,
    open ? h("div", { class: "overview" }, fields.map((f) => overviewTile(f, counts.get(f.id) || 0))) : null);
}

export function renderHero(root) {
  hero = root;
  root.classList.toggle("folded", folded);
  const counts = fieldCounts();
  const stats = statsOf(visibleBooks());
  keepFocus(root, () => {
    if (state.selectedField == null && state.group != null) {
      const group = rootGroups().find((g) => g.group === state.group);
      root.style.setProperty("--accent", fieldStyle(group?.fields[0]).color);
      mount(root,
        h("div", { class: "hero-top" }, h("p", { class: "eyebrow" }, h("span", { class: "dot", "aria-hidden": "true" }), "Nhóm lĩnh vực"), foldButton()),
        h("h1", { id: "hero-title" }, state.group),
        folded ? null : statsPanel(stats),
        folded ? null : h("div", { class: "overview" }, (group?.fields || []).map((f) => overviewTile(f, counts.get(f.id) || 0))),
      );
      return;
    }
    if (state.selectedField == null) {
      root.style.removeProperty("--accent");
      mount(root,
        h("div", { class: "hero-top" }, h("p", { class: "eyebrow" }, h("span", { class: "dot", "aria-hidden": "true" }), "Thư viện của tôi"), foldButton()),
        h("h1", { id: "hero-title" }, "Tất cả sách"),
        folded ? null : h("p", { class: "lead" }, "Sách về an ninh mạng, trí tuệ nhân tạo, mật mã, hạ tầng và phần mềm trong READBOOK\\BOOKS. Chọn một nhóm hoặc lĩnh vực để xem sâu hơn."),
        folded ? null : statsPanel(stats),
        folded ? null : rootGroups().map((g) => groupSection(g, counts)),
      );
      return;
    }
    const trail = fieldTrail(state.selectedField);
    const style = fieldStyle(trail[0]);
    root.style.setProperty("--accent", style.color);
    mount(root,
      h("div", { class: "hero-top" }, h("p", { class: "eyebrow" },
        h("span", { class: "dot", "aria-hidden": "true" }),
        h("span", { class: "code" }, style.code),
        trail.slice(0, -1).map((f) => [h("span", { class: "sep", "aria-hidden": "true" }, "›"),
          h("button", { class: "crumb", "data-field": f.id, "data-key": `crumb-${f.id}` }, f.name)])), foldButton()),
      h("h1", { id: "hero-title" }, trail.at(-1).name),
      folded ? null : statsPanel(stats),
      chipRows(trail, counts),
    );
  });
}

const nf = new Intl.NumberFormat("vi-VN");
const LEVEL_KEYS = ["co_ban", "trung_cap", "nang_cao", "none"];

/** The numbers of the books on screen: a hero figure with the summary meter, the level split, the reading split.
 *  Every segment and legend row is a filter button (press again to clear). */
function statsPanel(s) {
  const pct = (n) => (s.total ? Math.round((n * 100) / s.total) : 0);
  const levels = LEVEL_KEYS.map((k) => ({ key: k, pick: `level:${k}`, label: k === "none" ? "Chưa phân cấp" : LEVEL_LABELS[k],
    n: s.levels[k], on: state.level === k }));
  const unread = Math.max(0, s.total - s.reading - s.done);
  const reading = [["da_doc", s.done], ["dang_doc", s.reading], ["chua_doc", unread]]
    .map(([k, n]) => ({ key: k, pick: `status:${k}`, label: STATUS_LABELS[k], n, on: state.status === k }));
  return h("section", { class: "kpis", "aria-label": "Số liệu" },
    h("div", { class: "kpi kpi-main" },
      h("p", { class: "kpi-label" }, "Sách"),
      h("p", { class: "kpi-value" }, nf.format(s.total), h("span", { class: "kpi-unit" }, "cuốn")),
      h("div", { class: "meter", role: "img", "aria-label": `${s.summarized} trên ${s.total} cuốn có tóm tắt` },
        h("span", { style: `width:${pct(s.summarized)}%` })),
      h("p", { class: "kpi-sub" }, h("b", {}, nf.format(s.summarized)), ` có tóm tắt (${pct(s.summarized)}%)`),
      h("p", { class: "kpi-sub" }, `${nf.format(s.pdf)} PDF, ${nf.format(s.epub)} EPUB, ${nf.format(s.both)} có cả hai`)),
    h("div", { class: "kpi" },
      h("p", { class: "kpi-label" }, "Cấp độ", h("span", { class: "kpi-hint" }, "bấm để lọc")),
      segBar(levels, s.total, "seg-level"),
      legend(levels, s.total)),
    isAdmin() ? h("div", { class: "kpi" },
      h("p", { class: "kpi-label" }, "Tiến độ đọc", h("span", { class: "kpi-hint" }, "bấm để lọc")),
      segBar(reading, s.total, "seg-read"),
      legend(reading, s.total)) : null);
}

function segBar(parts, total, cls) {
  const shown = parts.filter((p) => p.n > 0);
  return h("div", { class: `segbar ${cls}`, role: "group", "aria-label": parts.map((p) => `${p.label} ${p.n}`).join(", ") },
    shown.length ? shown.map((p) => h("button", {
      type: "button", class: `seg-part ${p.key}${p.on ? " on" : ""}`, "data-pick": p.pick, style: `flex-grow:${p.n}`,
      title: `${p.label}: ${p.n} cuốn (${Math.round((p.n * 100) / total)}%)`, "aria-pressed": String(p.on),
    }, (p.n * 100) / total >= 9 ? nf.format(p.n) : "")) : h("span", { class: "seg-empty" }));
}

function legend(parts, total) {
  return h("ul", { class: "kpi-legend" }, parts.map((p) => h("li", {},
    h("button", { type: "button", class: `${p.on ? "on" : ""}`, "data-pick": p.pick, "aria-pressed": String(p.on), disabled: !p.n && !p.on },
      h("span", { class: `sw ${p.key}`, "aria-hidden": "true" }), h("span", { class: "lg-name" }, p.label),
      h("span", { class: "lg-n" }, nf.format(p.n)), h("span", { class: "lg-p" }, `${total ? Math.round((p.n * 100) / total) : 0}%`)))));
}

function overviewTile(field, count) {
  const style = fieldStyle(field);
  const kids = shownChildren(field.id).map((k) => k.name);
  return h("button", { class: "ov-tile", "data-field": field.id, "data-key": `ov-${field.id}`, style: `--accent:${style.color}` },
    h("span", { class: "ov-head" }, h("span", { class: "code" }, style.code), h("span", { class: "ov-n" }, count)),
    h("span", { class: "ov-name" }, field.name),
    kids.length ? h("span", { class: "ov-kids" }, kids.slice(0, 3).join(", ") + (kids.length > 3 ? "…" : "")) : null,
    h("span", { class: "ov-covers", "aria-hidden": "true" },
      sampleCovers(field.id, 4).map((b) => h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy" }))),
  );
}

/** Level-2 chips under the top field, plus level-3 chips once a level-2 field is chosen. */
function chipRows(trail, counts) {
  const rows = [];
  const top = trail[0];
  const level2 = shownChildren(top.id);
  if (level2.length) rows.push(chipRow(top, level2, counts, trail[1]?.id ?? top.id));
  if (trail[1]) {
    const level3 = shownChildren(trail[1].id);
    if (level3.length) rows.push(chipRow(trail[1], level3, counts, trail[2]?.id ?? trail[1].id, true));
  }
  return rows;
}

function chipRow(parent, children, counts, currentId, nested = false) {
  return h("div", { class: `chips${nested ? " nested" : ""}`, role: "group", "aria-label": `Nhánh của ${parent.name}` },
    chip(parent.id, nested ? `Tất cả ${parent.name}` : "Tất cả", counts.get(parent.id) || 0, currentId === parent.id),
    children.map((c) => chip(c.id, c.name, counts.get(c.id) || 0, currentId === c.id)));
}

function chip(id, label, count, active) {
  return h("button", {
    class: `chip${count ? "" : " zero"}`, "data-field": id, "data-key": `chip-${id}`, "aria-pressed": String(active),
  }, label, h("span", { class: "chip-n" }, count));
}
