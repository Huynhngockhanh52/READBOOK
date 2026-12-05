// Tab Sổ tay: a notebook per book (data/terminology/notes/<stem>.md). Pick a book (field filter + search), its
// chapters (from the book's table of contents), the entries of a chapter: add quickly, edit, rename, change the status
// (Chưa xem → Chưa hiểu → Đã hiểu), delete, open the book at the page. Every save sends the file's hash; a file edited
// elsewhere since it was loaded answers 409 and nothing is written (banner "Tải lại").
import { addRun, watchQueue } from "../queue.js";
import { fold, h, mount, storage, toast } from "../utils.js";
import { openPage, termApi } from "./api.js";
import { STATUS, groupByChapter, statusNext } from "./status.js";

let proposal = null;                                  // the AI filter's proposal for this book (filter/<stem>.json)
let picks = new Set();                                // proposed names ticked to go into the notebook
let aiModel = storage.get("termAiModel", "claude");

let field = storage.get("termField", "");
let stem = storage.get("termBook", "");
let query = "";
let chapter = storage.get("termChapter", "");
let nb = null;
let editing = null;                                   // name of the entry being edited
let stale = "";                                       // why the last save was refused (409), "" = none
let loadSeq = 0;                                      // the newest book asked for; an older answer draws nothing

export async function renderNotes(el) {
  const books = h("aside", { class: "tm-col tm-books" });
  const chaps = h("aside", { class: "tm-col tm-chaps" });
  const main = h("section", { class: "tm-col tm-main" });
  const watch = h("span");                             // a finished AI filter run brings its proposal in
  mount(el, h("div", { class: "tm-notes" }, books, chaps, main), watch);
  watchQueue(watch, async (snap) => {
    if (snap?.kind !== "term" || !nb) return;
    await loadProposal();
    paintMain(chaps, main);
    if (proposal?.terms?.length && String(snap.steps) === "f") toast(`AI đã lọc xong: ${proposal.terms.length} thuật ngữ đề xuất, xem ở khung “AI lọc thuật ngữ”.`);
  });
  paintBooks(books, chaps, main);
  if (stem) await loadBook(chaps, main);
  else mount(main, h("p", { class: "muted tm-empty" }, "Chọn một cuốn ở cột trái để mở sổ tay của cuốn đó."));
}

async function paintBooks(box, chaps, main) {
  let fields = [];
  let list = [];
  try {
    [fields, list] = await Promise.all([termApi.fields(), termApi.books(field || undefined)]);
  } catch (err) {
    toast(err.message, { error: true });
  }
  const pick = h("select", { "aria-label": "Lĩnh vực", class: "tm-field" },
    h("option", { value: "" }, "Mọi lĩnh vực"),
    fields.filter((f) => f.books > 0).map((f) => h("option", { value: f.id, selected: String(f.id) === String(field) },
      `${"  ".repeat(f.depth - 1)}${f.name} (${f.books})`)));
  pick.addEventListener("change", () => { field = pick.value; storage.set("termField", field); paintBooks(box, chaps, main); });
  const search = h("input", { type: "search", class: "tm-search", placeholder: "Tìm sách…", value: query });
  const rows = h("div", { class: "tm-booklist" });
  const draw = () => {
    const want = fold(query);
    mount(rows, list.filter((b) => !want || fold(`${b.title} ${b.stem}`).includes(want)).map((b) =>
      h("button", { type: "button", class: `tm-book${b.stem === stem ? " on" : ""}`, title: b.stem,
        onClick: () => { stem = b.stem; chapter = ""; storage.set("termBook", stem); storage.set("termChapter", ""); draw(); loadBook(chaps, main); } },
      h("span", { class: "tm-book-title" }, b.title),
      h("span", { class: "tm-book-meta" },
        b.index ? `Index ${b.index} · ${b.entries} mục` : "chưa trích Index",
        b.notes ? ` · sổ ${b.notes}` : "", b.chua ? h("b", { class: "tm-chua" }, ` · ${b.chua} chưa hiểu`) : ""))));
  };
  search.addEventListener("input", () => { query = search.value; draw(); });
  mount(box, pick, search, rows);
  draw();
}

async function loadBook(chaps, main) {
  const mine = ++loadSeq;
  mount(main, h("p", { class: "muted tm-empty" }, "Đang mở sổ tay…"));
  let got;
  try {
    got = await termApi.notes(stem);
  } catch (err) {
    if (mine !== loadSeq) return;
    nb = null;
    mount(main, h("p", { class: "tm-warn" }, err.message));
    return;
  }
  if (mine !== loadSeq) return;                       // another book was clicked meanwhile
  nb = got;
  stale = "";
  await loadProposal();
  if (mine !== loadSeq) return;
  paintChapters(chaps, main);
  paintMain(chaps, main);
}

function paintChapters(box, main) {
  const groups = groupByChapter(nb.entries, nb.chapters);
  const item = (key, label, n, chua) => h("button", { type: "button", class: `tm-chap${chapter === key ? " on" : ""}`,
    onClick: () => { chapter = key; storage.set("termChapter", key); paintChapters(box, main); paintMain(box, main); } },
  h("span", {}, label), h("small", {}, chua ? h("b", { class: "tm-chua" }, `${chua} · `) : "", String(n)));
  mount(box, h("p", { class: "tm-col-head" }, "Chương"),
    item("", "Tất cả", nb.entries.length, nb.entries.filter((e) => e.status === "CHUA").length),
    groups.map((g) => item(g.chapter, g.chapter || "(không có chương)", g.entries.length,
      g.entries.filter((e) => e.status === "CHUA").length)));
}

async function save(chaps, main, body) {
  try {
    nb = await termApi.saveNote(stem, { hash: nb.hash, ...body });
    editing = null;
    paintChapters(chaps, main);
    paintMain(chaps, main);
    return true;
  } catch (err) {
    if (err.status === 409) { stale = err.message; paintMain(chaps, main); } else toast(err.message, { error: true });
    return false;
  }
}

function paintMain(chaps, main) {
  const groups = groupByChapter(nb.entries, nb.chapters).filter((g) => !chapter || g.chapter === chapter);
  const target = chapter || nb.chapters[0] || "Ghi chú";
  const add = quickAdd(chaps, main, target);
  mount(main,
    h("div", { class: "tm-main-head" }, h("h2", {}, nb.book_id || stem),
      h("span", { class: "muted" }, `${nb.entries.length} mục · notes/${stem}.md`)),
    stale ? h("div", { class: "tm-stale" }, `${stale}. Chưa ghi gì; tải lại để thấy bản mới rồi sửa tiếp.`,
      h("button", { type: "button", class: "btn small", onClick: () => loadBook(chaps, main) }, "Tải lại")) : null,
    nb.warn?.length ? h("div", { class: "tm-warn" }, `Đã ghi file sổ tay, nhưng bảng tra chưa cập nhật: ${nb.warn.join("; ")}`) : null,
    nb.dups.length ? h("div", { class: "tm-warn" }, `${nb.dups.length} mục trùng key: chỉ mục đầu được dùng (xem Nhật ký).`) : null,
    aiBox(chaps, main),
    add,
    groups.map((g) => h("div", { class: "tm-group" },
      chapter ? null : h("h3", {}, g.chapter || "(không có chương)"),
      g.entries.length ? g.entries.map((e) => editing === e.name ? editRow(chaps, main, e) : entryRow(chaps, main, e))
        : h("p", { class: "muted tm-none" }, "Chưa có mục nào."))));
}

async function loadProposal() {
  try { proposal = await termApi.filter(stem); } catch { proposal = null; }
  picks = new Set((proposal?.terms || []).filter((t) => !t.in_notes).map((t) => t.name));
}

/** "AI lọc thuật ngữ": queue the AI filter of this book (step f), then review its proposal and add the ticked terms. */
function aiBox(chaps, main) {
  const terms = proposal?.terms || [];
  const fresh = terms.filter((t) => !t.in_notes);
  const model = h("select", { "aria-label": "Model lọc", class: "tm-ai-model" },
    [["claude", "Claude"], ["codex", "Codex"]].map(([v, l]) => h("option", { value: v, selected: v === aiModel }, l)));
  model.addEventListener("change", () => { aiModel = model.value; storage.set("termAiModel", aiModel); });
  const run = h("button", { type: "button", class: "btn small primary" }, terms.length ? "Lọc lại bằng AI" : "AI lọc thuật ngữ");
  run.addEventListener("click", async () => {
    run.disabled = true;
    try {
      await addRun({ kind: "term", year: "terms", title: "Thuật ngữ", steps: "f", keys: [stem], model: aiModel,
        options: { scope_name: `AI lọc · ${nb.book_id || stem}` } });
      toast("Đã xếp hàng: AI đọc toàn bộ mục Index của cuốn này rồi đề xuất thuật ngữ (xem tiến độ ở Hàng đợi).");
    } catch (err) {
      toast(err.message, { error: true });
    } finally {
      run.disabled = false;
    }
  });
  const head = h("div", { class: "tm-ai-head" }, h("b", {}, "AI lọc thuật ngữ"),
    h("span", { class: "muted" }, terms.length
      ? `${terms.length} đề xuất · ${proposal.model} · ${proposal.at} · từ ${proposal.entries} mục Index`
      : "Gửi toàn bộ mục Index của cuốn này cho AI chọn thuật ngữ đáng học; bạn duyệt rồi mới thêm vào sổ tay."),
    h("span", { class: "rb-grow" }), model, run);
  if (!terms.length) return h("section", { class: "tm-ai" }, head);

  const label = () => `Thêm ${picks.size} mục vào Sổ tay`;
  const add = h("button", { type: "button", class: "btn small primary", disabled: !picks.size }, label());
  add.addEventListener("click", async () => {
    add.disabled = true;
    try {
      const res = await termApi.acceptFilter(stem, [...picks]);
      nb = res;
      await loadProposal();
      paintChapters(chaps, main);
      paintMain(chaps, main);
      toast(res.added.length ? `Đã thêm ${res.added.length} mục vào chương “AI đề xuất” của sổ tay.` : "Các mục đã chọn đều có trong sổ tay rồi.");
    } catch (err) {
      toast(err.message, { error: true });
      add.disabled = false;
    }
  });
  const tick = (t) => {
    const box = h("input", { type: "checkbox", checked: t.in_notes || picks.has(t.name), disabled: t.in_notes, "aria-label": `Chọn ${t.name}` });
    box.addEventListener("change", () => { if (box.checked) picks.add(t.name); else picks.delete(t.name); add.textContent = label(); add.disabled = !picks.size; });
    return box;
  };
  const all = (on) => { picks = new Set(on ? fresh.map((t) => t.name) : []); paintMain(chaps, main); };
  return h("section", { class: "tm-ai" }, head,
    h("div", { class: "tm-ai-tools" },
      h("button", { type: "button", class: "btn small ghost", onClick: () => all(true) }, `Chọn hết (${fresh.length})`),
      h("button", { type: "button", class: "btn small ghost", onClick: () => all(false) }, "Bỏ chọn"),
      h("span", { class: "muted" }, `${fresh.length} mục mới · ${terms.length - fresh.length} đã có`), h("span", { class: "rb-grow" }), add),
    h("div", { class: "tm-ai-list" }, terms.map((t) => h("label", { class: `tm-ai-row${t.in_notes ? " have" : ""}` }, tick(t),
      h("span", { class: "tm-ai-name" }, h("strong", {}, t.name), t.page ? h("span", { class: "muted" }, `tr. ${t.page}`) : null,
        t.category ? h("span", { class: "tm-cat" }, t.category) : null, t.in_notes ? h("span", { class: "tm-ai-have" }, "đã có") : null),
      h("span", { class: "muted tm-ai-why" }, t.why || "")))));
}

function quickAdd(chaps, main, target) {
  const name = h("input", { type: "text", placeholder: "Thuật ngữ / cụm từ chưa hiểu", "aria-label": "Tên", class: "tm-in-name" });
  const page = h("input", { type: "number", min: 1, placeholder: "Trang", "aria-label": "Trang", class: "tm-in-page" });
  const def = h("input", { type: "text", placeholder: "Định nghĩa (để trống nếu chưa biết)", "aria-label": "Định nghĩa", class: "tm-in-def" });
  const where = h("select", { "aria-label": "Chương", class: "tm-in-chap" },
    (nb.chapters.length ? nb.chapters : [target]).map((c) => h("option", { value: c, selected: c === target }, c)));
  const go = async () => {
    if (!name.value.trim()) { name.focus(); return; }
    const ok = await save(chaps, main, { chapter: where.value, name: name.value.trim(), old: null,
      fields: { page: page.value, definition: def.value } });
    if (ok) main.querySelector(".tm-in-name")?.focus();
  };
  const form = h("form", { class: "tm-add", onSubmit: (ev) => { ev.preventDefault(); go(); } },
    name, page, def, where, h("button", { type: "submit", class: "btn primary small" }, "Thêm"));
  return form;
}

function entryRow(chaps, main, e) {
  return h("div", { class: "tm-entry" },
    h("button", { type: "button", class: `tm-status s-${e.status}`, title: "Bấm để đổi trạng thái",
      onClick: () => save(chaps, main, { chapter: e.chapter, name: e.name, old: e.name, fields: { status: statusNext(e.status) } }) },
    STATUS[e.status] || e.status),
    h("div", { class: "tm-entry-body" },
      h("div", { class: "tm-entry-line" }, h("strong", {}, e.name),
        e.page ? h("span", { class: "muted" }, `tr. ${e.page}`) : null,
        e.category ? h("span", { class: "tm-cat" }, e.category) : null,
        h("code", { class: "tm-key", title: "key" }, e.key)),
      e.definition ? h("p", { class: "tm-def" }, e.definition) : h("p", { class: "tm-def muted" }, "Chưa có định nghĩa.")),
    h("div", { class: "tm-acts" },
      e.page ? h("button", { type: "button", class: "btn small", onClick: () => openPage(stem, { label: e.page }) }, "Mở trang") : null,
      h("button", { type: "button", class: "btn small", onClick: () => { editing = e.name; paintMain(chaps, main); } }, "Sửa"),
      h("button", { type: "button", class: "btn small ghost", onClick: async () => {
        if (!confirm(`Xoá mục "${e.name}" khỏi sổ tay? (Nhật ký vẫn giữ nội dung cũ.)`)) return;
        try { nb = await termApi.dropNote(stem, e.name, nb.hash); paintChapters(chaps, main); paintMain(chaps, main); }
        catch (err) { if (err.status === 409) { stale = err.message; paintMain(chaps, main); } else toast(err.message, { error: true }); }
      } }, "Xoá")));
}

function editRow(chaps, main, e) {
  const name = h("input", { type: "text", value: e.name, "aria-label": "Tên", class: "tm-in-name" });
  const page = h("input", { type: "number", min: 1, value: e.page ?? "", "aria-label": "Trang", class: "tm-in-page" });
  const cat = h("input", { type: "text", value: e.category, placeholder: "Nhóm", "aria-label": "Nhóm", class: "tm-in-cat" });
  const status = h("select", { "aria-label": "Trạng thái" },
    Object.entries(STATUS).map(([k, label]) => h("option", { value: k, selected: k === e.status }, label)));
  const where = h("select", { "aria-label": "Chương" },
    (nb.chapters.includes(e.chapter) ? nb.chapters : [...nb.chapters, e.chapter]).map((c) => h("option", { value: c, selected: c === e.chapter }, c)));
  const def = h("textarea", { rows: 3, "aria-label": "Định nghĩa", class: "tm-in-def" }, e.definition);
  return h("form", { class: "tm-entry tm-edit", onSubmit: (ev) => {
    ev.preventDefault();
    if (!name.value.trim()) return;
    save(chaps, main, { chapter: where.value, name: name.value.trim(), old: e.name,
      fields: { page: page.value, category: cat.value, status: status.value, definition: def.value } });
  } },
  h("div", { class: "tm-edit-grid" }, name, page, cat, status, where, def),
  name.value !== e.name ? null : h("p", { class: "muted tm-hint" }, "Đổi tên thì key được tạo lại từ tên mới (nhật ký ghi ĐỔI TÊN)."),
  h("div", { class: "tm-acts" }, h("button", { type: "submit", class: "btn primary small" }, "Lưu"),
    h("button", { type: "button", class: "btn small", onClick: () => { editing = null; paintMain(chaps, main); } }, "Huỷ")));
}
