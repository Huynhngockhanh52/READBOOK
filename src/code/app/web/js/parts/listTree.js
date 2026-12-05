// The "Chuyên đề" column of the Translate and Slide lists: the library field tree, counted over the books of the list
// (matched to the library by stem), and the predicate that keeps the books of the chosen field.
import { state, tree } from "../store.js";
import { fieldTree } from "./fieldTree.js";
import { countTree } from "./treeCount.js";
import { STAGES, stageOf } from "./progress.js";
import { h } from "../utils.js";

const libBook = (stem) => state.books.find((b) => b.stem === stem);

/** st = {field, open: Set} (kept by the list page); items have a `stem`; onChange() redraws the list. */
export function listTree(items, st, onChange) {
  const parentOf = new Map([...tree.byId.values()].map((f) => [f.id, f.parent_id ?? null]));
  const counts = countTree(items.map((b) => libBook(b.stem)?.field_ids || []), parentOf);
  return fieldTree({ counts, total: items.length, selected: st.field, open: st.open,
    onPick: (id) => { if (id !== undefined) st.field = id; onChange(); } });
}

/** Keep a list item when it belongs to the chosen field (or no field is chosen). */
export const inField = (item, field) => field == null || !!libBook(item.stem)?.fieldSet.has(field);

/** The "Tình trạng" select of a list (admin only): st.stage is "" (all) or a key of STAGES[kind]. */
export function stageSelect(kind, st, items, onChange) {
  const n = (k) => items.filter((b) => stageOf(kind, b) === k).length;
  return h("select", { class: "tr-stage", "aria-label": "Tình trạng", onChange: (e) => { st.stage = e.target.value; onChange(); } },
    h("option", { value: "" }, "Mọi tình trạng"),
    Object.entries(STAGES[kind]).map(([k, label]) => h("option", { value: k, selected: st.stage === k }, `${label} (${n(k)})`)));
}

export const inStage = (kind, item, stage) => !stage || stageOf(kind, item) === stage;
