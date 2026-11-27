// Account, tab "Cấp chương" (design guide/account/step/16_grants_tab.md). Two ways to look at the same unsaved picks:
//   "Theo lớp"         the class accounts on the left, the books and chapters of the chosen class on the right
//   "So sánh các lớp"  one row per chapter, one column per class
// Search (book or chapter, no accents), filter Tất cả / Đã cấp / Chưa cấp on the unsaved picks, a click anywhere on a
// row ticks it, Shift+click ticks the shown chapters in between, "Chọn hết" / a book's box act on the shown chapters.
// The unsaved picks live here (module level): switching class, view, tab or function keeps them; "Lưu" saves every
// changed class (one PUT each); closing the browser with unsaved picks asks first.
import { h, mount, storage, toast } from "../utils.js";
import { aapi } from "./api.js";
import { bookState, chosenText, diffOf, idOf, liveSet, nextPending, pickedSet, saveMessage, setMany, shiftRange, shownBooks,
  toPayload } from "./picks.js";

let catalog = [];               // books of data/ with their chapters (GET /api/account/catalog)
let classes = [];               // class accounts, in the order of the Tài khoản tab
const saved = new Map();        // class id -> Set of chapter ids as saved on the server
const pending = new Map();      // class id -> Set of chapter ids with the unsaved ticks
const opened = new Set();       // books opened by hand (no search, no filter)
const shut = new Set();         // books closed by hand while searching or filtering (reset when those change)
let current = storage.get("grantsClass", null);
let view = storage.get("grantsView", "class");                // "class" | "compare"
let query = "";
let mode = "all";                                             // "all" | "granted" | "missing"
let last = null;                                              // last click, for Shift: {scope, key}
let first = true;

const bookId = (b) => idOf(b.year, b.title, "");
const changed = (c) => { const d = diffOf(saved.get(c.id), pending.get(c.id)); return d.add + d.del ? d : null; };

export function hasUnsaved() {
  return classes.some((c) => changed(c));
}

/** A class deleted on the Tài khoản tab: forget its unsaved ticks (or closing the browser would still warn). */
export function dropClass(id) {
  classes = classes.filter((c) => c.id !== id);
  saved.delete(id);
  pending.delete(id);
}

window.addEventListener("beforeunload", (e) => {
  if (hasUnsaved()) { e.preventDefault(); e.returnValue = ""; }
});

/** Read the catalog, the class accounts and their saved chapters; a class's unsaved ticks survive the reload. */
async function load() {
  const [cat, list] = await Promise.all([aapi.catalog(), aapi.list()]);
  const found = list.filter((a) => a.kind === "class");
  const grants = await Promise.all(found.map((c) => aapi.grants(c.id)));
  catalog = cat;                        // set only once everything arrived: no class without its saved / pending
  classes = found;
  classes.forEach((c, i) => {
    const before = saved.get(c.id), mine = pending.get(c.id);
    const dirty = before && mine && diffOf(before, mine).add + diffOf(before, mine).del > 0;
    const now = pickedSet(grants[i].chapters);
    saved.set(c.id, now);
    // unsaved ticks survive, minus chapters gone from the catalog (they could never be saved nor unticked)
    pending.set(c.id, dirty ? liveSet(mine, catalog) : new Set(now));
  });
  const ids = new Set(classes.map((c) => c.id));
  for (const id of [...saved.keys()]) if (!ids.has(id)) { saved.delete(id); pending.delete(id); }   // deleted meanwhile
  if (first) {                          // the first time: open the books that already have chapters granted
    first = false;
    const any = new Set(classes.flatMap((c) => [...pending.get(c.id)]));
    for (const b of catalog) if (b.chapters.some((ch) => any.has(idOf(b.year, b.title, ch.key)))) opened.add(bookId(b));
  }
  if (!classes.some((c) => c.id === current)) current = classes[0]?.id ?? null;
}

export async function renderGrants(el, { focusId = null } = {}) {
  if (focusId != null) { current = focusId; view = "class"; storage.set("grantsView", "class"); }
  mount(el, h("p", { class: "muted" }, "Đang tải…"));
  try {
    await load();
  } catch (err) {
    mount(el, h("p", { class: "tr-warn" }, err.message));
    return;
  }
  if (focusId != null && !classes.some((c) => c.id === focusId)) current = classes[0]?.id ?? null;
  storage.set("grantsClass", current);

  const filtering = () => Boolean(query.trim()) || mode !== "all";
  const isOpen = (row) => (filtering() ? !shut.has(bookId(row.book)) : opened.has(bookId(row.book)));
  const setOpen = (b, on) => {
    const id = bookId(b);
    if (filtering()) { if (on) shut.delete(id); else shut.add(id); }
    else if (on) opened.add(id); else opened.delete(id);
  };

  // ---------- the bar on top (built once, so the search box keeps the cursor) ----------
  const seg = (items, value, onPick, label) => {
    const box = h("div", { class: "seg", role: "group", "aria-label": label });
    for (const [val, text] of items) {
      box.append(h("button", { type: "button", "aria-pressed": String(val === value()), onClick: () => {
        onPick(val);
        for (const b of box.children) b.setAttribute("aria-pressed", String(b === box.children[items.findIndex((x) => x[0] === val)]));
      } }, text));
    }
    return box;
  };
  const search = h("input", { type: "search", class: "gr-search", placeholder: "Tìm sách hoặc chương…", value: query,
    autocomplete: "off", "aria-label": "Tìm sách hoặc chương" });
  search.addEventListener("input", () => { query = search.value; shut.clear(); paint(); });
  const bar = h("div", { class: "gr-bar" },
    seg([["class", "Theo lớp"], ["compare", "So sánh các lớp"]], () => view,
      (v) => { view = v; storage.set("grantsView", v); paint(); }, "Cách xem"),
    search,
    seg([["all", "Tất cả"], ["granted", "Đã cấp"], ["missing", "Chưa cấp"]], () => mode,
      (m) => { mode = m; shut.clear(); paint(); }, "Lọc"),
    h("div", { class: "gr-fold" },
      h("button", { type: "button", class: "btn ghost small", onClick: () => foldAll(true) }, "Mở hết"),
      h("button", { type: "button", class: "btn ghost small", onClick: () => foldAll(false) }, "Thu hết")));
  let busy = false;
  const saveText = h("span", { role: "status", "aria-live": "polite" });
  const undoBtn = h("button", { type: "button", class: "btn ghost small", onClick: () => {
    for (const c of classes) pending.set(c.id, new Set(saved.get(c.id)));
    paint();
  } }, "Bỏ thay đổi");
  const saveBtn = h("button", { type: "button", class: "btn primary small", onClick: save }, "Lưu");
  const saveBar = h("div", { class: "gr-save" }, saveText, undoBtn, saveBtn);
  const body = h("div", { class: "gr-body" });
  mount(el, bar, saveBar, body);

  function foldAll(on) {
    for (const row of rows()) setOpen(row.book, on);
    paint();
  }

  // the chapters shown, for the chosen class (Theo lớp) or any class (So sánh)
  function rows() {
    const sets = view === "class" ? [pending.get(current) || new Set()] : classes.map((c) => pending.get(c.id));
    return shownBooks(catalog, query, mode, (id) => sets.some((s) => s.has(id)));
  }

  /** Tick or untick `key` of `book` for class `cid`; Shift: every shown chapter between the last click and this one. */
  function tick(cid, book, key, shift, shown) {
    const set = pending.get(cid);
    const on = !set.has(idOf(book.year, book.title, key));
    const scope = `${cid}|${bookId(book)}`;
    const all = book.chapters.map((c) => c.key);
    const keys = shift && last?.scope === scope ? shiftRange(all, shown, last.key, key) : [key];
    setMany(set, keys.map((k) => idOf(book.year, book.title, k)), on);
    last = { scope, key };
    keepOpen(book);
    paint(`${scope}|${key}`);
  }

  function tickBook(cid, book, shown, on, focus) {
    setMany(pending.get(cid), shown.map((k) => idOf(book.year, book.title, k)), on);
    keepOpen(book);
    paint(focus);
  }

  // a book being worked on stays open when the search or the filter is cleared afterwards
  function keepOpen(book) {
    opened.add(bookId(book));
    shut.delete(bookId(book));
  }

  // ---------- save bar ----------
  function paintSave() {
    const dirty = classes.map((c) => [c, changed(c)]).filter(([, d]) => d);
    const text = busy ? "Đang lưu…" : dirty.length
      ? `Chưa lưu: ${dirty.map(([c, d]) => `${c.username} (${[d.add ? `+${d.add}` : "", d.del ? `−${d.del}` : ""].filter(Boolean).join(" ")})`).join(", ")}`
      : "Đã lưu hết.";
    if (saveText.textContent !== text) saveText.textContent = text;
    saveText.className = dirty.length && !busy ? "gr-dirty" : "muted";
    undoBtn.disabled = saveBtn.disabled = busy || !dirty.length;
    el.style.setProperty("--gr-save-h", `${saveBar.offsetHeight}px`);     // the class list sticks under the bar
  }

  async function save() {
    if (busy) return;
    const dirty = classes.filter((c) => changed(c));
    const sent = new Map(dirty.map((c) => [c.id, new Set(pending.get(c.id))]));
    busy = true;
    paintSave();
    const results = await Promise.allSettled(dirty.map((c) => aapi.setGrants(c.id, toPayload(sent.get(c.id)))));
    busy = false;
    let ok = 0;
    const fails = [];
    results.forEach((r, i) => {
      const c = dirty[i];
      if (!pending.has(c.id)) return;                 // deleted on the Tài khoản tab meanwhile
      if (r.status === "fulfilled") {
        saved.set(c.id, pickedSet(r.value.chapters));
        pending.set(c.id, nextPending(pending.get(c.id), sent.get(c.id), saved.get(c.id)));   // keep later ticks
        ok++;
      } else {
        fails.push(`${c.username}: ${r.reason?.message || "không lưu được"}`);   // its unsaved ticks stay
      }
    });
    const msg = saveMessage(ok, fails);
    toast(msg.text, { error: msg.error });
    paint();
  }

  // ---------- shared pieces ----------
  const status = (ok, yes, no) => h("span", { class: `acc-st${ok ? " ok" : ""}` }, ok ? yes : no);
  const countOf = (c) => pending.get(c.id).size;
  const empty = () => h("div", { class: "gr-empty" },
    !classes.length ? h("p", {}, "Chưa có tài khoản lớp nào. Tạo ở tab Tài khoản.")
      : !catalog.length ? h("p", {}, "Chưa có cuốn nào trong data/.")
        : h("p", { class: "muted" }, query.trim() ? "Không có chương nào khớp." : mode === "granted" ? "Chưa cấp chương nào." : "Không còn chương nào chưa cấp."));

  // ---------- Theo lớp ----------
  function classView() {
    if (!classes.length) return empty();
    const cls = classes.find((c) => c.id === current);
    const set = pending.get(current);
    const nav = h("nav", { class: "gr-classes", "aria-label": "Lớp" }, classes.map((c) =>
      h("button", { type: "button", class: "gr-class-btn", "aria-pressed": String(c.id === current), dataset: { focus: `class|${c.id}` },
        onClick: () => { current = c.id; storage.set("grantsClass", c.id); last = null; paint(`class|${c.id}`); } },
        h("span", { class: "gr-class-name" }, c.username, c.locked ? h("span", { class: "acc-lock" }, "khoá") : null),
        h("span", { class: "gr-class-n" }, changed(c) ? `${countOf(c)}*` : countOf(c)))));
    const list = rows();
    const books = list.map((row) => {
      const { book, chapters } = row;
      const shown = chapters.map((c) => c.key);
      const st = bookState(book, set, shown);
      const n = book.chapters.filter((c) => set.has(idOf(book.year, book.title, c.key))).length;
      const box = h("details", { class: `acc-book ${bookState(book, set)}`, open: isOpen(row) },
        h("summary", {},
          h("span", { class: "acc-book-name" }, h("strong", {}, book.title), h("span", { class: "muted" }, ` (${book.year})`)),
          h("span", { class: "acc-book-n", title: "đã chọn / số chương" }, `${n}/${book.chapters.length}`),
          h("span", { class: "acc-book-acts" },
            h("button", { type: "button", class: "btn ghost small", disabled: st === "all",
              dataset: { focus: `all|${current}|${bookId(book)}` },
              onClick: (e) => { e.preventDefault(); tickBook(current, book, shown, true, `none|${current}|${bookId(book)}`); } }, "Chọn hết"),
            h("button", { type: "button", class: "btn ghost small", disabled: st === "none",
              dataset: { focus: `none|${current}|${bookId(book)}` },
              onClick: (e) => { e.preventDefault(); tickBook(current, book, shown, false, `all|${current}|${bookId(book)}`); } }, "Bỏ hết"))),
        h("ul", { class: "acc-chaps" }, chapters.map((c) => {
          const on = set.has(idOf(book.year, book.title, c.key));
          const box2 = h("input", { type: "checkbox", checked: on, "aria-label": `${c.key} ${c.title}` });
          const li = h("li", { class: `acc-chap gr-row${on ? " on" : ""}`, dataset: { focus: `${current}|${bookId(book)}|${c.key}` } },
            box2, h("span", { class: "acc-chap-key", title: c.key }, c.key),
            h("span", { class: "acc-chap-title" }, c.title || h("span", { class: "muted" }, "(không có tên)")),
            status(c.read, "dịch ✓", "chưa dịch"), status(c.slide, "slide ✓", "slide –"));
          li.addEventListener("click", (e) => { e.preventDefault(); tick(current, book, c.key, e.shiftKey, shown); });
          return li;
        })));
      box.addEventListener("toggle", () => { if (box.open !== isOpen(row)) setOpen(book, box.open); });
      return box;
    });
    return h("div", { class: "gr-class" }, nav,
      h("div", { class: "gr-books" },
        cls ? h("p", { class: "gr-head" }, h("strong", {}, cls.username), h("span", { class: "muted" }, ` · ${chosenText(set)}`)) : null,
        books.length ? books : empty()));
  }

  // ---------- So sánh các lớp ----------
  function compareView() {
    const list = rows();
    if (!list.length || !classes.length) return empty();
    const head = h("tr", {}, h("th", { class: "gr-sticky gr-corner" }, "Chương"),
      classes.map((c) => h("th", { class: "gr-col", title: c.locked ? "Đang khoá" : null },
        h("span", { class: "gr-col-name" }, c.username), c.locked ? h("span", { class: "acc-lock" }, "khoá") : null,
        h("span", { class: "gr-col-n" }, changed(c) ? `${countOf(c)}*` : countOf(c)))));
    const bodyRows = [];
    for (const row of list) {
      const { book, chapters } = row;
      const shown = chapters.map((c) => c.key);
      const open = isOpen(row);
      bodyRows.push(h("tr", { class: "gr-book-row" },
        h("th", { class: "gr-sticky", scope: "row" },
          h("button", { type: "button", class: "gr-twist", "aria-expanded": String(open), dataset: { focus: `twist|${bookId(book)}` },
            "aria-label": open ? `Thu ${book.title}` : `Mở ${book.title}`,
            onClick: () => { setOpen(book, !open); paint(`twist|${bookId(book)}`); } }, open ? "▾" : "▸"),
          h("strong", {}, book.title), h("span", { class: "muted" }, ` (${book.year}) · ${chapters.length}${chapters.length < book.chapters.length ? `/${book.chapters.length}` : ""} chương`)),
        classes.map((c) => {
          const st = bookState(book, pending.get(c.id), shown);
          const cb = h("input", { type: "checkbox", checked: st === "all", "aria-label": `${book.title}: cả cuốn cho ${c.username}` });
          cb.indeterminate = st === "some";
          const td = h("td", { class: "gr-cell", dataset: { focus: `${c.id}|${bookId(book)}|` } }, cb);
          td.addEventListener("click", (e) => { e.preventDefault(); tickBook(c.id, book, shown, st !== "all", `${c.id}|${bookId(book)}|`); });
          return td;
        })));
      if (!open) continue;
      for (const ch of chapters) {
        bodyRows.push(h("tr", { class: "gr-chap-row" },
          h("th", { class: "gr-sticky", scope: "row" }, h("div", { class: "gr-chap-cell" },
            h("span", { class: "acc-chap-key", title: ch.key }, ch.key),
            h("span", { class: "gr-chap-title" }, ch.title || "(không có tên)"),
            status(ch.read, "dịch ✓", "chưa dịch"), status(ch.slide, "slide ✓", "slide –"))),
          classes.map((c) => {
            const on = pending.get(c.id).has(idOf(book.year, book.title, ch.key));
            const td = h("td", { class: `gr-cell${on ? " on" : ""}`, dataset: { focus: `${c.id}|${bookId(book)}|${ch.key}` } },
              h("input", { type: "checkbox", checked: on, "aria-label": `${ch.key} ${ch.title} cho ${c.username}` }));
            td.addEventListener("click", (e) => { e.preventDefault(); tick(c.id, book, ch.key, e.shiftKey, shown); });
            return td;
          })));
      }
    }
    return h("div", { class: "gr-cmp-wrap" }, h("table", { class: "gr-cmp" }, h("thead", {}, head), h("tbody", {}, bodyRows)));
  }

  /** Draw the save bar and the body again; keep the sideways scroll of the table and the focus of the clicked box. */
  function paint(focus = null) {
    const left = body.querySelector(".gr-cmp-wrap")?.scrollLeft;
    const top = body.querySelector(".gr-cmp-wrap")?.scrollTop;
    paintSave();
    mount(body, view === "compare" ? compareView() : classView());
    const wrap = body.querySelector(".gr-cmp-wrap");
    if (wrap && left != null) { wrap.scrollLeft = left; wrap.scrollTop = top; }
    if (focus) {
      const el = [...body.querySelectorAll("[data-focus]")].find((x) => x.dataset.focus === focus);
      (el?.querySelector("input") || el)?.focus({ preventScroll: true });
    }
  }

  paint();
}
