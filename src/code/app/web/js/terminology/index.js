// The Terminology area (design guide/terminology/step/18_app_terminology.md, phase A: no AI). Four tabs: Sổ tay (a
// notebook per book, kept in data/terminology/notes/<stem>.md), Thuật ngữ (look up every term from the Index and the
// notebooks), Bản đồ (tree / tiers / network) and Xử lý (steps 1-2 through the shared queue, the change log).
import { h, mount, storage } from "../utils.js";
import { renderMap } from "./mapview.js";
import { renderNotes } from "./notes.js";
import { renderProcess } from "./process.js";
import { renderTerms } from "./terms.js";

const TABS = [["notes", "Sổ tay"], ["terms", "Thuật ngữ"], ["map", "Bản đồ"], ["process", "Xử lý"]];
const RENDER = { notes: renderNotes, terms: renderTerms, map: renderMap, process: renderProcess };
let tab = storage.get("termTab", "notes");
let root = null;

export function renderTerminology(el) {
  root = el;
  if (!RENDER[tab]) tab = "notes";
  const body = h("div", { class: "tm-body" });
  const bar = h("div", { class: "tm-tabs", role: "tablist" }, TABS.map(([key, label]) =>
    h("button", { type: "button", role: "tab", "aria-pressed": String(key === tab), onClick: () => goTab(key) }, label)));
  mount(el,
    h("header", { class: "tm-head" }, h("h1", {}, "Thuật ngữ"),
      h("p", { class: "muted" }, "Sổ tay khi đọc sách, thuật ngữ lấy từ Index, bản đồ liên kết — không cần dịch.")),
    bar, body);
  RENDER[tab](body);
}

/** Switch tab (and redraw); `then` runs after the tab is drawn, e.g. to open one term. */
export function goTab(key, then) {
  tab = key;
  storage.set("termTab", key);
  if (root) renderTerminology(root);
  if (then) then();
}
