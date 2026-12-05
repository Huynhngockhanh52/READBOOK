// The path workspace (services/workspace.py): build learning paths by hand, or edit the LLM path of a branch —
// drag books between columns, add columns, link "read first" arrows (components/pathBoard.js). Moved unchanged.
import { api } from "../api.js";
import { fieldStyle } from "../fieldStyle.js";
import { bookById, branchArranged, branchLinks, LEVEL_LABELS, removeCustomPath, replaceBook, replaceBranchLayout, replaceBranchLinks,
  replaceCustomPath, setState, state, topOf, tree } from "../store.js";
import { fold, h, keepFocus, mount, storage, toast } from "../utils.js";
import { MAX_COLS, pathBoard } from "../components/pathBoard.js";
import { ctx, isBusy, ui } from "./shared.js";
import { start } from "./jobs.js";

// ---------- path workspace ----------

function branchesInfo() {
  return ui.overview?.branches || [];                    // [{field_id, path, books, leveled, links, by}]
}

/** The path on the board: the one chosen, else the first custom path, else the branch with most leveled books. */
function currentWs() {
  const custom = state.customPaths;
  if (ui.ws?.kind === "custom" && custom.some((p) => p.id === ui.ws.id)) return ui.ws;
  if (ui.ws?.kind === "branch" && branchesInfo().some((b) => b.field_id === ui.ws.id)) return ui.ws;
  if (custom.length) return { kind: "custom", id: custom[0].id };
  const best = [...branchesInfo()].sort((a, b) => b.leveled - a.leveled)[0];
  return best ? { kind: "branch", id: best.field_id } : null;
}

export function workspace() {
  if (!ui.overview) return h("p", { class: "adm-hint" }, "Đang tải…");
  ui.ws = currentWs();
  return h("div", { class: "ws" }, wsSide(), h("div", { class: "ws-main" }, wsMain()));
}

/** Re-draw the workspace in place: the page, the board and the lists keep their scroll positions. */
export function paintWorkspace() {
  const box = ctx.root?.querySelector("#adm-ws");
  if (!box) return;
  const y = window.scrollY;
  const keep = [".pb-scroll", ".ws-branches", ".ws-list"].map((sel) => [sel, box.querySelector(sel)])
    .map(([sel, el]) => [sel, el?.scrollLeft ?? 0, el?.scrollTop ?? 0]);
  box.style.minHeight = `${box.offsetHeight}px`;            // no collapse while the new content is built
  keepFocus(box, () => mount(box, workspace()));
  for (const [sel, left, top] of keep) {
    const el = box.querySelector(sel);
    if (el) { el.scrollLeft = left; el.scrollTop = top; }
  }
  box.style.minHeight = "";
  window.scrollTo({ top: y, behavior: "instant" });
}

function select(kind, id) {
  ui.ws = { kind, id };
  ui.wsQuery = "";
  ui.renaming = false;
  paintWorkspace();
}

function wsSide() {
  const custom = state.customPaths;
  const on = (kind, id) => ui.ws?.kind === kind && ui.ws.id === id;
  return h("aside", { class: "ws-side", "aria-label": "Chọn lộ trình" },
    h("section", { class: "ws-sec" },
      h("h3", {}, "Lộ trình riêng", h("span", { class: "ws-n" }, custom.length)),
      custom.length ? h("ul", { class: "ws-list" }, custom.map((p) => h("li", {},
        h("button", { type: "button", class: "ws-item", "aria-current": on("custom", p.id) ? "true" : null, "data-key": `ws-c-${p.id}`,
          title: p.title, onClick: () => select("custom", p.id) },
          h("span", { class: "ws-name" }, p.title), h("span", { class: "ws-n" }, `${p.books.length} cuốn`)))))
        : h("p", { class: "ws-none" }, "Chưa có. Đặt tên bên dưới rồi bấm Tạo, hoặc nhân bản một lộ trình theo nhánh."),
      h("form", { class: "ws-new", onSubmit: (e) => { e.preventDefault(); createPath(); } },
        h("input", { type: "text", maxlength: 120, placeholder: "Tên lộ trình mới, vd: Pentest từ con số 0", value: ui.newTitle,
          "data-key": "ws-new", "aria-label": "Tên lộ trình mới", onInput: (e) => { ui.newTitle = e.target.value; } }),
        h("button", { type: "submit", class: "btn small primary" }, "Tạo lộ trình"))),
    h("section", { class: "ws-sec" },
      h("h3", {}, "Theo nhánh", h("span", { class: "ws-sub" }, "LLM đề xuất")),
      h("input", { type: "search", class: "ws-filter", placeholder: "Lọc nhánh…", value: ui.branchFilter, "data-key": "ws-filter",
        "aria-label": "Lọc nhánh", onInput: (e) => { ui.branchFilter = e.target.value; paintBranchList(); } }),
      branchList()));
}

/** The branches grouped by top field; a branch shows "books with a level / all books". */
function branchList() {
  const on = (id) => ui.ws?.kind === "branch" && ui.ws.id === id;
  const q = fold(ui.branchFilter.trim());
  const groups = new Map();
  for (const b of branchesInfo()) {
    if (q && !fold(b.path).includes(q)) continue;
    const [top, ...rest] = b.path.split("/");
    if (!groups.has(top)) groups.set(top, []);
    groups.get(top).push({ ...b, name: rest.join(" / ") || "(chung)" });
  }
  if (!groups.size) return h("div", { class: "ws-branches" }, h("p", { class: "ws-none" }, "Không có nhánh nào khớp."));
  return h("div", { class: "ws-branches" }, [...groups].map(([top, items]) => h("div", { class: "ws-group" },
    h("p", { class: "ws-gname" }, top),
    h("ul", { class: "ws-list flat" }, items.map((b) => h("li", {},
      h("button", { type: "button", class: "ws-item", "aria-current": on(b.field_id) ? "true" : null, "data-key": `ws-b-${b.field_id}`,
        title: b.path, onClick: () => select("branch", b.field_id) },
        h("span", { class: "ws-name" }, b.name), h("span", { class: "ws-n" }, `${b.leveled}/${b.books}`))))))));
}

function paintBranchList() {
  const old = ctx.root?.querySelector(".ws-branches");
  if (old) old.replaceWith(branchList());
}

function wsMain() {
  const ws = ui.ws;
  if (!ws) return h("p", { class: "adm-hint" }, "Chưa có sách nào để dựng lộ trình.");
  const hint = h("p", { class: "ws-hint" },
    "Kéo thẻ sang làn khác để đổi cấp độ của cuốn sách (áp dụng ở mọi nơi). Trong một cấp, đặt số Cột ở đầu làn (hoặc thả thẻ vào ô +) rồi kéo sách vào từng cột: học Cột 1 rồi Cột 2. Kéo từ chấm tròn bên phải thẻ sang cuốn khác để nối mũi tên. Bấm vào thẻ để xem chi tiết.");
  const common = { onLevel: setLevel, onOpen: (id) => setState({ openBookId: id }) };
  if (ws.kind === "custom") {
    const p = state.customPaths.find((x) => x.id === ws.id);
    const books = p.books.map(bookById).filter(Boolean);
    return [
      h("header", { class: "ws-head" },
        ui.renaming ? renameForm(p) : [h("h3", {}, p.title), h("span", { class: "rm-n" }, `${books.length} cuốn`)],
        ui.renaming ? null : h("span", { class: "ws-acts" },
          h("button", { type: "button", class: "btn ghost small", onClick: () => { ui.renaming = true; paintWorkspace(); } }, "Đổi tên"),
          h("button", { type: "button", class: "btn ghost small", onClick: () => deletePath(p) }, "Xoá lộ trình"))),
      p.note && !ui.renaming ? h("p", { class: "ws-note" }, p.note) : null,
      hint,
      pathBoard({ ...common, books, steps: p.steps, columns: p.columns, links: p.links, query: ui.wsQuery,
        onQuery: (q) => { ui.wsQuery = q; },
        onColumns: (level, n) => setColumns(customTarget(p), level, n),
        onMove: (id, level, step, beforeId, insert) => moveCard(customTarget(p), id, level, step, beforeId, insert),
        onAdd: (id, level, step, beforeId, insert) => addBook(p, id, level, step, beforeId, insert),
        onRemove: (id) => removeBook(p, id),
        onLink: (a, b) => customLink(p, a, b), onEdge: (l, o) => customUnlink(p, l, o) }),
    ];
  }
  const info = branchesInfo().find((b) => b.field_id === ws.id);
  const by = state.branchBy[ws.id];
  const field = tree.byId.get(ws.id);
  return [
    h("header", { class: "ws-head", style: field ? `--accent:${fieldStyle(topOf(field.id)).color}` : null },
      h("h3", {}, info.path), h("span", { class: "rm-n" }, `${info.books} cuốn`),
      h("span", { class: `pg-by${by === "ban" ? " ban" : ""}` }, by === "ban" ? "đã chỉnh tay" : by ? "LLM đề xuất" : "chưa có lộ trình"),
      h("span", { class: "ws-acts" },
        h("button", { type: "button", class: "btn ghost small", onClick: () => duplicate(info) }, "Nhân bản thành lộ trình riêng"),
        h("button", { type: "button", class: "btn ghost small", disabled: isBusy(ui.job) || info.leveled < 2,
          onClick: () => regenerate(info, by) }, "Cho LLM tạo lại nhánh này"))),
    hint,
    pathBoard({ ...common, ...branchArranged(ws.id), links: branchLinks(ws.id),
      onColumns: (level, n) => setColumns(branchTarget(ws.id), level, n),
      onMove: (id, level, step, beforeId, insert) => moveCard(branchTarget(ws.id), id, level, step, beforeId, insert),
      onLink: (a, b) => branchLink(ws.id, a, b), onEdge: (l, o) => branchUnlink(l, o) }),
  ];
}

function renameForm(p) {
  let title = p.title, note = p.note || "";
  return h("form", { class: "ws-rename", onSubmit: async (e) => {
    e.preventDefault();
    try {
      replaceCustomPath(await api.patchPath(p.id, { title, note: note || null }));
      ui.renaming = false;
      paintWorkspace();
    } catch (err) { toast(err.message, { error: true }); }
  } },
    h("input", { type: "text", maxlength: 120, value: title, "data-key": "ws-title", "aria-label": "Tên lộ trình",
      onInput: (e) => { title = e.target.value; } }),
    h("input", { type: "text", maxlength: 300, value: note, placeholder: "Ghi chú (không bắt buộc)", "aria-label": "Ghi chú",
      onInput: (e) => { note = e.target.value; } }),
    h("button", { type: "submit", class: "btn small primary" }, "Lưu"),
    h("button", { type: "button", class: "btn ghost small", onClick: () => { ui.renaming = false; paintWorkspace(); } }, "Huỷ"));
}

async function act(promise, done) {
  try {
    const out = await promise;
    done?.(out);
    return out;
  } catch (err) {
    toast(err.message, { error: true });
    return null;
  }
}

async function setLevel(id, level) {
  const book = bookById(id);
  const out = await act(api.updateBook(id, { level: level || "" }));
  if (!out) return;
  replaceBook(out);
  toast(`“${book?.title ?? "Sách"}”: ${level ? LEVEL_LABELS[level] : "chưa phân cấp"}`);
}

async function createPath() {
  const title = ui.newTitle.trim();
  if (!title) { toast("Nhập tên lộ trình trước", { error: true }); return; }
  const p = await act(api.createPath({ title }));
  if (!p) return;
  ui.newTitle = "";
  ui.ws = { kind: "custom", id: p.id };
  replaceCustomPath(p);
  toast(`Đã tạo lộ trình “${p.title}”. Tìm sách để thêm vào.`);
}

async function duplicate(info) {
  const name = info.path.split("/").at(-1);
  const p = await act(api.createPath({ title: `${name} (bản của tôi)`, from_field: info.field_id }));
  if (!p) return;
  ui.ws = { kind: "custom", id: p.id };
  replaceCustomPath(p);
  toast(`Đã nhân bản thành “${p.title}”`);
}

async function deletePath(p) {
  if (!confirm(`Xoá lộ trình “${p.title}”? File của nó được chuyển vào data/management/backup/deleted_paths.`)) return;
  if (await act(api.deletePath(p.id)) === null) return;
  ui.ws = null;
  removeCustomPath(p.id);
  toast("Đã xoá lộ trình");
}

// ---------- layout: the order of the books, their column inside each level, the columns of each lane ----------

const colKey = (level) => level || "none";

/** Where a board's layout comes from and how it is saved: a custom path or a branch path. */
function customTarget(p) {
  return { ids: p.books, steps: p.steps || {}, columns: p.columns || {},
    save: async (ids, steps, columns) => {
      const out = await act(api.orderPath(p.id, ids, steps, columns));
      if (out) replaceCustomPath(out);
    } };
}
function branchTarget(fieldId) {
  const { books, steps, columns } = branchArranged(fieldId);
  return { ids: books.map((b) => b.id), steps, columns,
    save: async (ids, st, cols) => {
      const out = await act(api.branchLayout(fieldId, ids, st, cols));
      if (out) replaceBranchLayout(fieldId, out.layout, out.columns);
    } };
}

/** The layout after moving book `id` into column `step` of `level`: before `beforeId`, or at the end of that
 *  column. isNew = dropped on "+": that column is new, so the lane gets one more column. */
function layoutAfterMove(target, id, level, step, beforeId, isNew) {
  const levelOf = (b) => (b === id ? level : bookById(b)?.level || "");
  const st = new Map(target.ids.map((b) => [b, Number(target.steps[b] ?? 0)]));
  const rest = target.ids.filter((b) => b !== id);
  st.set(id, step);
  let at = beforeId != null ? rest.indexOf(beforeId) : -1;
  if (at < 0) {                                           // end of that column: after its last card
    let last = -1;
    rest.forEach((b, i) => { if (levelOf(b) === level && st.get(b) === step) last = i; });
    at = last >= 0 ? last + 1 : rest.length;
  }
  rest.splice(at, 0, id);
  const columns = { ...target.columns };
  const key = colKey(level);
  if (isNew || step + 1 > (columns[key] ?? 1)) columns[key] = Math.min(MAX_COLS, Math.max(columns[key] ?? 1, step + 1));
  return { ids: rest, steps: Object.fromEntries([...st].filter(([b, s]) => s > 0 && rest.includes(b))), columns };
}

async function moveCard(target, id, level, step, beforeId, isNew) {
  const book = bookById(id);
  const next = layoutAfterMove(target, id, level, step, beforeId, isNew);
  const same = next.ids.every((b, i) => b === target.ids[i])
    && next.ids.every((b) => (next.steps[b] ?? 0) === Number(target.steps[b] ?? 0))
    && JSON.stringify(next.columns) === JSON.stringify(target.columns);
  if (book && (book.level || "") !== level) await setLevel(id, level);
  if (!same) await target.save(next.ids, next.steps, next.columns);
}

/** The "Cột" box of a lane: fewer columns moves the books of the removed columns into the last one left. */
async function setColumns(target, level, n) {
  const steps = { ...target.steps };
  let moved = 0;
  for (const b of target.ids) {
    if ((bookById(b)?.level || "") === level && Number(steps[b] ?? 0) > n - 1) { steps[b] = n - 1; moved++; }
  }
  for (const b of Object.keys(steps)) if (!steps[b]) delete steps[b];
  await target.save(target.ids, steps, { ...target.columns, [colKey(level)]: n });
  if (moved) toast(`Đã dồn ${moved} cuốn về Cột ${n}`);
}

async function addBook(p, id, level, step, beforeId, insert) {
  const out = await act(api.addPathBook(p.id, { book_id: id }));
  if (!out) return;
  replaceCustomPath(out);
  const book = bookById(id);
  if (level != null) {
    const next = layoutAfterMove(customTarget(out), id, level, step, beforeId, insert);
    await customTarget(out).save(next.ids, next.steps, next.columns);
  }
  if (level != null && book && (book.level || "") !== level) await setLevel(id, level);
  else toast(`Đã thêm “${book?.title ?? "sách"}”`);
}

async function removeBook(p, id) {
  const out = await act(api.dropPathBook(p.id, id));
  if (out) replaceCustomPath(out);
}

async function customLink(p, from, to) {
  const out = await act(api.addPathLink(p.id, { from_id: from, to_id: to }));
  if (out) { replaceCustomPath(out); toast("Đã nối mũi tên"); }
}

const askDrop = (link) =>
  confirm(`Xoá mũi tên “${bookById(link.from_id)?.title ?? "?"} → ${bookById(link.to_id)?.title ?? "?"}”?`);

async function customUnlink(p, link, { ask = true } = {}) {
  if (ask && !askDrop(link)) return;
  const out = await act(api.dropPathLink(p.id, link.id));
  if (out) { replaceCustomPath(out); toast("Đã xoá mũi tên"); }
}

async function branchLink(fieldId, from, to) {
  const out = await act(api.addLink({ field_id: fieldId, from_id: from, to_id: to, note: null }));
  if (out) { replaceBranchLinks(fieldId, out); toast("Đã nối mũi tên"); }
}

async function branchUnlink(link, { ask = true } = {}) {
  if (ask && !askDrop(link)) return;
  const out = await act(api.dropLink(link.id));
  if (out) { replaceBranchLinks(link.field_id, out); toast("Đã xoá mũi tên"); }
}

function regenerate(info, by) {
  if (by === "ban" && !confirm(`Nhánh “${info.path}” đang là bản bạn chỉnh tay. Cho LLM viết lại sẽ thay toàn bộ mũi tên. Tiếp tục?`)) return;
  start({ kind: "paths", field_id: info.field_id, force: true });
}
