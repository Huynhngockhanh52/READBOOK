// Management › Nội dung › Mục lục: pick a book (by state), fix its table of contents as a tree, save a draft, approve.
// The file data/management/toc/<stem>.md is the source (management/services/tocedit.py); a draft never replaces the
// bookmarks, an approved one does (book window, Terminology notebook chapters).
import { forgetToc } from "../components/detail.js";
import { setState } from "../store.js";
import { hero, statChip } from "../shell/hero.js";
import { ico } from "../shell/icons.js";
import { fold, h, mount, toast } from "../utils.js";
import { ui as adminUi } from "./shared.js";
import { indent, insertAfter, mergeDown, move, removeRows, setKind } from "./tocOps.js";
import { loadTocStates, setTocState, tocApi, tocStates } from "./tocApi.js";

const STATE = { approved: ["Đã duyệt", "ok"], draft: ["Nháp", "draft"], bad: ["Nghi lỗi", "bad"], new: ["Chưa xem", "new"] };
const KIND = { chuong: "Chương", muc: "Mục", phu_luc: "Phụ lục", bo_qua: "Bỏ qua" };
const ui = { filter: "bad", q: "", list: null, id: null, data: null, rows: [], sel: new Set(), dirty: false, view: "edit", stale: "", keys: false };
let root = null;

/** Open book `id` in the editor next time the page is drawn (the book window's "Sửa mục lục"). */
export function openToc(id) {
  if (ui.dirty && ui.id !== id && !confirm("Mục lục đang sửa chưa lưu. Bỏ thay đổi?")) return;
  Object.assign(ui, { id, filter: "all", q: "", data: null, dirty: false });
}

export async function renderToc(el) {
  root = el;
  if (!ui.list) { try { ui.list = await tocApi.list(); } catch (err) { toast(err.message, { error: true }); ui.list = []; } }
  if (!tocStates()) await loadTocStates();
  if (ui.id == null) ui.id = (ui.list.find((r) => r.state === "bad") || ui.list[0])?.book_id ?? null;
  if (ui.id != null && ui.data?.book_id !== ui.id) await load(ui.id, false);
  paint();
}

async function load(id, redraw = true) {
  if (ui.dirty && !confirm("Mục lục đang sửa chưa lưu. Bỏ thay đổi?")) return;
  try { ui.data = await tocApi.get(id); } catch (err) { toast(err.message, { error: true }); return; }
  Object.assign(ui, { id, rows: ui.data.items.map((r) => ({ ...r })), sel: new Set(), dirty: false, stale: "" });
  if (redraw) paint();
}

const counts = () => Object.fromEntries(Object.keys(STATE).map((k) => [k, ui.list.filter((r) => r.state === k).length]));
const flat = () => ui.rows.length > 3 && ui.rows.every((r) => r.level === 1);

function paint() {
  if (!root || adminUi.area !== "toc") return;
  const c = counts();
  mount(root,
    hero({ icon: "toc", title: "Mục lục", lead: "Sửa mục lục từng cuốn cho đúng phân cấp rồi duyệt. Chưa duyệt thì app vẫn dùng bookmark của file sách; đã duyệt thì sổ tay thuật ngữ và cửa sổ sách dùng bản này.",
      stats: [statChip(c.approved, "đã duyệt", "check", () => pick("approved")), statChip(c.bad, "nghi lỗi", "warn", () => pick("bad")),
        statChip(c.draft, "nháp", "pen", () => pick("draft")), statChip(c.new, "chưa xem", "toc", () => pick("new"))] }),
    h("div", { class: "tc" }, bookList(c), ui.data ? editor() : h("section", { class: "pt-card adm-pad" }, h("p", { class: "muted" }, "Chọn một cuốn ở cột trái."))));
  requestAnimationFrame(() => root.querySelector(".tc-book.on")?.scrollIntoView({ block: "nearest" }));
}
function pick(filter) { ui.filter = filter; paint(); }

function bookList(c) {
  const want = fold(ui.q);
  const rows = ui.list.filter((r) => (ui.filter === "all" || r.state === ui.filter) && (!want || fold(r.title).includes(want)));
  return h("aside", { class: "pt-card tc-books" },
    h("input", { type: "search", class: "pt-in", placeholder: "Tìm sách…", value: ui.q, onInput: (e) => { ui.q = e.target.value; paint(); root.querySelector(".tc-books .pt-in")?.focus(); } }),
    h("div", { class: "tc-tabs" }, [["all", "Tất cả", ui.list.length], ["bad", "Nghi lỗi", c.bad], ["draft", "Nháp", c.draft], ["approved", "Đã duyệt", c.approved], ["new", "Chưa xem", c.new]]
      .map(([k, l, n]) => h("button", { type: "button", class: ui.filter === k ? "on" : "", onClick: () => pick(k) }, h("b", {}, String(n)), l))),
    h("div", { class: "tc-list" }, rows.slice(0, 400).map((r) => h("button", { type: "button", class: `tc-book${r.book_id === ui.id ? " on" : ""}`, onClick: () => load(r.book_id) },
      h("span", {}, r.title), h("span", { class: `tc-st ${STATE[r.state][1]}` }, STATE[r.state][0]))),
      rows.length ? null : h("p", { class: "muted" }, "Không có cuốn nào.")));
}

function banner() {
  const s = ui.data.state;
  if (ui.stale) return h("div", { class: "tc-banner bad" }, ico("warn", 20), h("span", {}, `${ui.stale}. Chưa ghi gì.`), h("button", { type: "button", class: "btn small", onClick: () => { ui.dirty = false; load(ui.id); } }, "Tải lại"));
  if (s === "approved" && !ui.dirty) return h("div", { class: "tc-banner ok" }, ico("check", 20), h("span", {}, `Đã duyệt ${ui.data.approved_at}. Sổ tay thuật ngữ và cửa sổ sách dùng mục lục này.`));
  if ((s === "bad" || flat()) && !ui.dirty) return h("div", { class: "tc-banner bad" }, ico("warn", 20), h("span", {}, ui.rows.length ? "Bookmark nghi lỗi: chỉ có một cấp, hoặc có dòng chỉ là số chương. Bấm " : "File sách không có bookmark. Thêm dòng bằng nút Thêm, hoặc bấm ", h("b", {}, ui.rows.length ? "Tự sửa" : "Thêm"), " rồi chỉnh tay và duyệt."));
  return h("div", { class: "tc-banner draft" }, ico("info", 20), h("span", {}, ui.dirty ? "Có thay đổi chưa lưu." : s === "draft" ? "Bản nháp. Kiểm tra tên, cấp và trang của từng chương rồi bấm Duyệt." : "Đây là bookmark gốc của file sách. Sửa rồi lưu nháp, hoặc duyệt luôn nếu đã đúng."));
}

function editor() {
  const d = ui.data, nk = Object.fromEntries(Object.keys(KIND).map((k) => [k, ui.rows.filter((r) => r.kind === k).length]));
  const tb = (icon, label, fn, title) => h("button", { type: "button", class: "tc-tb", title, onClick: fn }, ico(icon, 16), label ? ` ${label}` : null);
  return h("section", { class: "pt-card tc-ed" },
    h("div", { class: "tc-head" }, h("h2", {}, d.title), h("span", { class: `tc-st ${STATE[d.state][1]}` }, STATE[d.state][0]), h("span", { class: "muted" }, `bookmark gốc ${d.raw.length} dòng`),
      h("span", { class: "rb-grow" }),
      h("div", { class: "lib-views" }, [["edit", "Đang sửa"], ["raw", "Bookmark gốc"]].map(([v, l]) => h("button", { type: "button", "aria-pressed": String(ui.view === v), onClick: () => { ui.view = v; paint(); } }, l))),
      h("button", { type: "button", class: "btn small", onClick: () => setState({ openBookId: d.book_id }) }, "Cửa sổ sách"),
      h("button", { type: "button", class: "btn small ghost", onClick: () => { ui.keys = !ui.keys; paint(); } }, "Phím tắt"),
      ui.keys ? h("div", { class: "tc-keys" }, ["Tab", "vào một cấp", "Shift+Tab", "ra một cấp", "Alt+↑ / ↓", "chuyển dòng", "Enter", "thêm dòng dưới", "Delete", "xoá dòng", "Shift+bấm", "chọn nhiều dòng"].map((x, i) => (i % 2 ? h("span", {}, x) : h("kbd", {}, x)))) : null),
    banner(),
    ui.view === "raw" ? h("pre", { class: "tc-raw" }, d.raw.map((r, i) => `${String(i + 1).padStart(3)}  [${r[0]}]  ${r[1]}${r[2] != null ? `   tr. ${r[2]}` : ""}`).join("\n") || "(file không có bookmark)") : [
      h("div", { class: "tc-bar" },
        h("button", { type: "button", class: "btn small tc-magic", onClick: autofix }, ico("spark", 15), " Tự sửa"),
        tb("undo", "Về bookmark gốc", () => edit(d.raw.map(([level, title, page]) => ({ level: Math.min(3, level), kind: level === 1 ? "chuong" : "muc", title, page: page ?? null })))),
        h("span", { class: "tc-gap" }),
        tb("out", "Ra cấp", () => edit(indent(ui.rows, [...ui.sel], -1)), "Shift+Tab"), tb("in", "Vào cấp", () => edit(indent(ui.rows, [...ui.sel], 1)), "Tab"),
        tb("up", "", () => shift(-1), "Alt+↑"), tb("dn", "", () => shift(1), "Alt+↓"),
        h("span", { class: "tc-gap" }),
        tb("plus", "Thêm", addRow, "Enter"), tb("merge", "Gộp dòng dưới", () => { const [i] = [...ui.sel]; if (ui.sel.size === 1) edit(mergeDown(ui.rows, i)); }),
        tb("trash", "", () => { edit(removeRows(ui.rows, [...ui.sel])); ui.sel.clear(); }, "Delete"),
        h("span", { class: "tc-gap" }),
        h("select", { class: "tc-kindall", "aria-label": "Đổi loại các dòng đang chọn", onChange: (e) => { if (e.target.value) edit(setKind(ui.rows, [...ui.sel], e.target.value)); } },
          h("option", { value: "" }, "Đổi loại…"), Object.entries(KIND).map(([k, l]) => h("option", { value: k }, l)))),
      h("div", { class: "tc-counts" }, Object.entries(KIND).map(([k, l]) => h("span", {}, h("b", {}, String(nk[k])), ` ${l.toLowerCase()}`)), h("span", {}, ui.sel.size ? `${ui.sel.size} dòng đang chọn` : "Bấm một dòng để chọn")),
      h("div", { class: "tc-rows", onKeydown: keys }, ui.rows.map(rowEl))],
    h("div", { class: "tc-foot" }, h("span", { class: "muted" }, `data/management/toc/${d.stem}.md`), h("span", { class: "rb-grow" }),
      d.state === "approved" && !ui.dirty ? h("button", { type: "button", class: "btn", onClick: () => approve(false) }, "Bỏ duyệt")
        : [h("button", { type: "button", class: "btn", disabled: !ui.dirty, onClick: () => save() }, "Lưu nháp"),
          h("button", { type: "button", class: "btn primary tc-ok", disabled: !ui.rows.some((r) => r.kind !== "bo_qua"), title: ui.rows.length ? "" : "Mục lục trống: thêm chương trước",
            onClick: () => approve(true) }, ico("check", 16), " Duyệt mục lục")]));
}

function rowEl(r, i) {
  return h("div", { class: `tc-row l${r.level}${r.kind === "bo_qua" ? " skip" : ""}${ui.sel.has(i) ? " sel" : ""}`, tabIndex: 0, "data-i": i,
    onMousedown: (e) => { if (e.target.closest("input, select, [contenteditable]")) return; select(i, e); } },
  h("span", { class: "tc-n" }, String(i + 1)),
  h("span", { class: "tc-t" }, h("span", { class: "tc-ind" }, Array.from({ length: r.level - 1 }, () => h("i"))),
    h("span", { contenteditable: "true", spellcheck: "false", onBlur: (e) => { const v = e.target.textContent.trim(); if (v && v !== r.title) edit(ui.rows.map((x, k) => (k === i ? { ...x, title: v } : x)), false); },
      onKeydown: (e) => { if (e.key === "Enter") { e.preventDefault(); e.target.blur(); } } }, r.title)),
  h("input", { class: "tc-pg", value: r.page ?? "", placeholder: "trang", inputmode: "numeric", onChange: (e) => { const v = e.target.value.trim(); edit(ui.rows.map((x, k) => (k === i ? { ...x, page: v === "" ? null : Math.max(0, Number.parseInt(v, 10) || 0) } : x)), false); } }),
  h("select", { class: `tc-kind ${r.kind}`, onChange: (e) => edit(setKind(ui.rows, [i], e.target.value)) }, Object.entries(KIND).map(([k, l]) => h("option", { value: k, selected: k === r.kind }, l))));
}

function select(i, e) {
  if (e.shiftKey && ui.sel.size) { const a = Math.min(...ui.sel, i), b = Math.max(...ui.sel, i); for (let k = a; k <= b; k++) ui.sel.add(k); }
  else if (e.ctrlKey) { ui.sel.has(i) ? ui.sel.delete(i) : ui.sel.add(i); }
  else ui.sel = new Set([i]);
  root.querySelectorAll(".tc-row").forEach((x) => x.classList.toggle("sel", ui.sel.has(Number(x.dataset.i))));
  const n = root.querySelector(".tc-counts span:last-child");
  if (n) n.textContent = `${ui.sel.size} dòng đang chọn`;
}
function edit(rows, redraw = true) { ui.rows = rows; ui.dirty = true; if (redraw) paint(); else root.querySelector(".tc-head .tc-st")?.replaceWith(h("span", { class: "tc-st draft" }, "Chưa lưu")); }
function shift(d) { const r = move(ui.rows, [...ui.sel], d); ui.sel = new Set(r.sel); edit(r.rows); }
function addRow() { const at = ui.sel.size ? Math.max(...ui.sel) : ui.rows.length - 1; edit(insertAfter(ui.rows, at)); ui.sel = new Set([at + 1]); paint();
  requestAnimationFrame(() => { const t = root.querySelector(`.tc-row[data-i="${at + 1}"] [contenteditable]`); if (t) { t.focus(); getSelection().selectAllChildren(t); } }); }
function keys(e) {
  if (!ui.sel.size || e.target.closest("input, select, [contenteditable]")) return;
  if (e.key === "Tab") { e.preventDefault(); edit(indent(ui.rows, [...ui.sel], e.shiftKey ? -1 : 1)); }
  else if (e.altKey && (e.key === "ArrowUp" || e.key === "ArrowDown")) { e.preventDefault(); shift(e.key === "ArrowUp" ? -1 : 1); }
  else if (e.key === "Delete") { edit(removeRows(ui.rows, [...ui.sel])); ui.sel.clear(); paint(); }
  else if (e.key === "Enter") { e.preventDefault(); addRow(); }
}

async function autofix() {
  try { edit((await tocApi.autofix(ui.id)).items); toast("Đã gợi ý cấu trúc: kiểm tra rồi lưu nháp hoặc duyệt"); } catch (err) { toast(err.message, { error: true }); }
}
async function save(quiet = false) {
  try {
    const res = await tocApi.save(ui.id, { items: ui.rows, hash: ui.data.hash });
    Object.assign(ui.data, res); ui.dirty = false; ui.stale = "";
    mark(res.state);
    if (!quiet) { toast("Đã lưu nháp"); paint(); }
    return true;
  } catch (err) {
    if (err.status === 409) { ui.stale = err.message; paint(); } else toast(err.message, { error: true });
    return false;
  }
}
async function approve(on) {
  if (ui.dirty && !(await save(true))) return;
  if (!ui.data.hash && !(await save(true))) return;
  try {
    const res = on ? await tocApi.approve(ui.id, ui.data.hash) : await tocApi.unapprove(ui.id, ui.data.hash);
    Object.assign(ui.data, res); mark(res.state);
    toast(on ? "Đã duyệt mục lục" : "Đã bỏ duyệt");
    paint();
  } catch (err) { if (err.status === 409) { ui.stale = err.message; paint(); } else toast(err.message, { error: true }); }
}
function mark(state) { const r = ui.list.find((x) => x.book_id === ui.id); if (r) r.state = state; setTocState(ui.id, state); forgetToc(ui.id); }
