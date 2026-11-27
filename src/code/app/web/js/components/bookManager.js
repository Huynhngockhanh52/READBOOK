// "Quản lý sách" on the admin page: every book in one table, with filters (marks, edited by hand or not, level,
// reading status, no summary yet, search) and quick edits on each row (level, reading status, the five marks).
// "Mở" opens the book window, where everything else (fields, tags, summary) is edited.
// Every edit is saved at once through PATCH /api/books/{id}; the store then re-renders this table.
import { api } from "../api.js";
import { fieldStyle } from "../fieldStyle.js";
import { MARK_KEYS, MARKS, markIcon } from "../marks.js";
import { LEVEL_LABELS, replaceBook, setState, SOURCE_LABELS, sourceOf, state, STATUS_LABELS } from "../store.js";
import { fold, h, keepFocus, mount, placeholderColour, toast } from "../utils.js";

const PAGE = 50;
const bm = { q: "", level: "all", status: "all", edited: "all", mark: "all", noSummary: false, show: PAGE };
let box = null;

export function renderBookManager(container) {
  box = container;
  keepFocus(box, () => mount(box, view()));
}

function repaint() {
  if (box?.isConnected) renderBookManager(box);
}

const marksOf = (b) => b.marks || [];

function filtered() {
  const q = fold(bm.q.trim());
  return state.books.filter((b) => (!q || b.haystack.includes(q))
    && (bm.level === "all" || (bm.level === "none" ? !b.level : b.level === bm.level))
    && (bm.status === "all" || b.status === bm.status)
    && (bm.edited === "all" || sourceOf(b) === bm.edited)
    && (bm.mark === "all" || (bm.mark === "none" ? !marksOf(b).length : marksOf(b).includes(bm.mark)))
    && (!bm.noSummary || !b.summary))
    .sort((a, b) => a.title.localeCompare(b.title));
}

function view() {
  const list = filtered();
  const count = (fn) => state.books.filter(fn).length;
  const set = (key) => (value) => { bm[key] = value; bm.show = PAGE; repaint(); };
  return [
    h("div", { class: "bm-filters" },
      h("input", { type: "search", class: "bm-search", placeholder: "Tìm theo tên, tag, nội dung (không cần dấu)…", value: bm.q,
        "data-key": "bm-q", "aria-label": "Tìm sách",
        onInput: (e) => { bm.q = e.target.value; bm.show = PAGE; repaintResults(); } }),   // the box itself stays
      select("bm-level", "Cấp độ", bm.level, set("level"),
        [["all", "Mọi cấp độ"], ...Object.entries(LEVEL_LABELS), ["none", `Chưa phân cấp (${count((b) => !b.level)})`]]),
      select("bm-status", "Trạng thái đọc", bm.status, set("status"), [["all", "Mọi trạng thái"], ...Object.entries(STATUS_LABELS)]),
      select("bm-edited", "Nguồn thông tin", bm.edited, set("edited"), [["all", "Mọi nguồn"],
        ...Object.entries(SOURCE_LABELS).map(([k, label]) => [k, `${label} (${count((b) => sourceOf(b) === k)})`])]),
      h("label", { class: "bm-check" },
        h("input", { type: "checkbox", checked: bm.noSummary, "data-key": "bm-nosum", onChange: (e) => set("noSummary")(e.target.checked) }),
        `Chưa có tóm tắt (${count((b) => !b.summary)})`)),
    h("div", { class: "bm-marks", role: "group", "aria-label": "Lọc theo đánh dấu" },
      markChip("all", "Tất cả", state.books.length),
      MARK_KEYS.map((k) => markChip(k, MARKS[k].label, count((b) => marksOf(b).includes(k)))),
      markChip("none", "Chưa đánh dấu", count((b) => !marksOf(b).length))),
    h("div", { class: "bm-results" }, results(list)),
  ];
}

function results(list) {
  return [
    h("p", { class: "bm-count" }, `${list.length} cuốn`, list.length > bm.show ? `, đang hiện ${bm.show} cuốn đầu` : ""),
    list.length ? h("div", { class: "bm-wrap" }, h("table", { class: "bm-table" },
      h("thead", {}, h("tr", {}, ["Sách", "Cấp độ", "Trạng thái", "Đánh dấu", "Nguồn", ""].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, list.slice(0, bm.show).map(row))))
      : h("p", { class: "adm-hint" }, "Không có cuốn nào khớp bộ lọc."),
    list.length > bm.show ? h("button", { type: "button", class: "btn bm-more", onClick: () => { bm.show += PAGE; repaintResults(); } },
      `Xem thêm ${Math.min(PAGE, list.length - bm.show)} cuốn`) : null,
  ];
}

/** Only the count and the table: used while typing in the search box, so the box keeps focus and caret. */
function repaintResults() {
  const el = box?.querySelector(".bm-results");
  if (el) keepFocus(el, () => mount(el, results(filtered())));
}

function select(key, label, value, onPick, options) {
  return h("label", { class: "select" }, h("span", { class: "sr-only" }, label),
    h("select", { "data-key": key, onChange: (e) => onPick(e.target.value) },
      options.map(([v, text]) => h("option", { value: v, selected: v === value }, text))));
}

function markChip(key, label, n) {
  const on = bm.mark === key;
  const mark = MARKS[key];
  return h("button", { type: "button", class: "bm-chip", "aria-pressed": String(on), "data-key": `bm-chip-${key}`,
    style: mark ? `--mk:${mark.color}` : null, onClick: () => { bm.mark = on && key !== "all" ? "all" : key; bm.show = PAGE; repaint(); } },
  mark ? markIcon(key, 14) : null, label, h("span", { class: "bm-n" }, n));
}

async function save(book, changes, message) {
  try {
    replaceBook(await api.updateBook(book.id, changes));
    if (message) toast(message);
  } catch (err) {
    toast(`Chưa lưu được: ${err.message}`, { error: true });
  }
}

const SOURCE_SAVED = { duyet: "Đã duyệt: LLM sẽ không viết lại cuốn này", ban: "Đánh dấu là đã sửa tay",
  claude: "Bỏ khoá: LLM có thể viết lại cuốn này" };

/** The source label, changeable after checking: LLM viết -> Đã duyệt (kept from the LLM), or back. */
export function sourceSelect(b, source = sourceOf(b)) {
  return h("select", { class: `bm-sel bm-src ${source}`, "aria-label": `Nguồn thông tin của ${b.title}`, "data-key": `bm-src-${b.id}`,
    title: "Kiểm tra xong thấy ổn thì chọn Đã duyệt; chọn LLM viết để cho phép LLM viết lại",
    onChange: (e) => save(b, { source: e.target.value }, SOURCE_SAVED[e.target.value]) },
  source === "auto" ? h("option", { value: "auto", selected: true, disabled: true }, SOURCE_LABELS.auto) : null,
  ["claude", "duyet", "ban"].map((k) => h("option", { value: k, selected: source === k }, SOURCE_LABELS[k])));
}

function row(b) {
  const style = fieldStyle(b.top);
  const path = b.trail.slice(1).map((f) => f.name).join(" › ");
  const source = sourceOf(b);
  const open = () => setState({ openBookId: b.id });
  return h("tr", { "data-key": `bm-${b.id}` },
    h("td", { class: "bm-book" }, h("div", { class: "bm-book-in" },
      h("span", { class: "bm-cover", style: `--accent:${style.color}` }, b.cover
        ? h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy" })
        : h("span", { class: "pb-ph", style: `background:${placeholderColour(b.title)}` })),
      h("span", { class: "bm-txt" },
        h("button", { type: "button", class: "bm-title", title: "Mở cửa sổ chi tiết", onClick: open }, b.title),
        h("span", { class: "bm-sub" }, h("span", { class: "code", style: `color:${style.color}` }, style.code),
          b.year ? ` ${b.year}` : "", path ? ` · ${path}` : "", b.summary ? "" : " · chưa có tóm tắt")))),
    h("td", {}, h("select", { class: "bm-sel", "aria-label": `Cấp độ của ${b.title}`, "data-key": `bm-lv-${b.id}`,
      onChange: (e) => save(b, { level: e.target.value }, "Đã đổi cấp độ (cuốn này giờ là đã sửa tay)") },
      Object.entries(LEVEL_LABELS).map(([v, t]) => h("option", { value: v, selected: b.level === v }, t)),
      h("option", { value: "", selected: !b.level }, "Chưa phân cấp"))),
    h("td", {}, h("select", { class: "bm-sel", "aria-label": `Trạng thái đọc của ${b.title}`, "data-key": `bm-st-${b.id}`,
      onChange: (e) => save(b, { status: e.target.value }, `Đã đánh dấu “${STATUS_LABELS[e.target.value]}”`) },
      Object.entries(STATUS_LABELS).map(([v, t]) => h("option", { value: v, selected: b.status === v }, t)))),
    h("td", { class: "bm-mks" }, MARK_KEYS.map((k) => {
      const on = marksOf(b).includes(k);
      const next = on ? marksOf(b).filter((m) => m !== k) : [...marksOf(b), k];
      return h("button", { type: "button", class: "bm-mk", "aria-pressed": String(on), "data-key": `bm-mk-${b.id}-${k}`,
        style: `--mk:${MARKS[k].color}`, title: `${MARKS[k].label}${on ? " (bấm để bỏ)" : ""}`, "aria-label": `${MARKS[k].label}: ${b.title}`,
        onClick: () => save(b, { marks: next }) }, markIcon(k, 15));
    })),
    h("td", {}, sourceSelect(b, source)),
    h("td", {}, h("button", { type: "button", class: "btn ghost small", onClick: open }, "Mở")));
}
