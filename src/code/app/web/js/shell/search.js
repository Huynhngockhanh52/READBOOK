// The search box of the top bar: typing drops a list of books (opens the book window), fields and tags (filter the
// library) and, for the admin, terms (Terminology › Thuật ngữ). Enter with nothing highlighted filters the library.
import { fieldTrail, isAdmin, setState, state, tree } from "../store.js";
import { termApi } from "../terminology/api.js";
import { showTerm } from "../terminology/terms.js";
import { fold, h, mount } from "../utils.js";
import { go } from "./app.js";
import { ico } from "./icons.js";

let input, drop, items = [], cur = -1, termSeq = 0, timer = 0;

export function initSearch(el) {
  input = el;
  drop = h("div", { class: "rb-sdrop", role: "listbox" });
  el.closest(".rb-search").after(drop);
  el.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(paint, 90); });
  el.addEventListener("focus", paint);
  el.addEventListener("blur", () => setTimeout(close, 150));
  el.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); move(e.key === "ArrowDown" ? 1 : -1); }
    else if (e.key === "Enter") { e.preventDefault(); if (cur >= 0) items[cur].go(); else toLibrary(); }
    else if (e.key === "Escape") { close(); input.blur(); }
  });
}

const close = () => drop.classList.remove("open");
function toLibrary() { setState({ query: input.value, tag: null }); go("lview"); close(); input.blur(); }

/** Matches for `q` (pure enough to read): books, fields, tags. */
export function matches(q, books, fields, limit = { books: 6, fields: 4, tags: 4 }) {
  const want = fold(q.trim());
  if (!want) return { books: books.slice(0, 0), fields: [], tags: [] };
  const counts = new Map();
  for (const b of books) for (const t of b.tags) counts.set(t, (counts.get(t) || 0) + 1);
  return {
    books: books.filter((b) => b.haystack.includes(want)).sort((a, b) => Number(!fold(a.title).includes(want)) - Number(!fold(b.title).includes(want))).slice(0, limit.books),
    fields: fields.filter((f) => fold(f.name).includes(want)).slice(0, limit.fields),
    tags: [...counts].filter(([t]) => fold(t).includes(want)).sort((a, b) => b[1] - a[1]).slice(0, limit.tags),
  };
}

function paint() {
  const q = input.value;
  const m = matches(q, state.books, state.fields);
  items = [];
  const row = (icon, title, sub, onGo, cover) => {
    const i = items.length;
    const el = h("button", { type: "button", class: "rb-sr", role: "option", onMousedown: (e) => { e.preventDefault(); onGo(); }, onMouseenter: () => mark(i) },
      cover !== undefined ? (cover ? h("img", { src: `/covers/${cover}`, alt: "", loading: "lazy" }) : h("span", { class: "rb-sr-ph" })) : h("span", { class: "rb-sr-ic" }, ico(icon, 17)),
      h("span", { class: "rb-sr-t" }, h("b", {}, title), sub ? h("small", {}, sub) : null));
    items.push({ el, go: () => { onGo(); close(); input.blur(); } });
    return el;
  };
  const sec = (label, list) => (list.length ? [h("div", { class: "rb-sh" }, label), list] : null);
  const trail = (id) => fieldTrail(id).map((f) => f.name).join(" › ");
  const parts = [
    sec("Sách", m.books.map((b) => row("book", b.title, [b.field_ids[0] ? trail(b.field_ids[0]) : "", b.year].filter(Boolean).join(" · "), () => setState({ openBookId: b.id }), b.cover))),
    sec("Lĩnh vực", m.fields.map((f) => row("fields", f.name, `${trail(f.id)} · ${tree.total.get(f.id) || 0} cuốn`, () => { setState({ selectedField: f.id, group: null, query: "" }); input.value = ""; go("lview"); }))),
    sec("Tag", m.tags.map(([t, n]) => row("tag", t, `${n} cuốn`, () => { setState({ tag: t, query: "" }); input.value = ""; go("lview"); }))),
  ];
  const termBox = h("div");
  mount(drop, q.trim() ? parts : h("p", { class: "rb-sempty" }, "Gõ tên sách, tag, lĩnh vực" + (isAdmin() ? " hoặc thuật ngữ" : "") + ". Enter để lọc thư viện."), termBox,
    q.trim() && !m.books.length && !m.fields.length && !m.tags.length ? h("p", { class: "rb-sempty" }, `Không có sách khớp “${q}”. Enter để lọc thư viện.`) : null);
  cur = -1;
  drop.classList.add("open");
  if (isAdmin() && q.trim().length >= 2) loadTerms(q, termBox);
}

async function loadTerms(q, box) {
  const mine = ++termSeq;
  let rows = [];
  try { rows = await termApi.list({ q, limit: 5 }); } catch { return; }
  if (mine !== termSeq || !rows.length) return;
  const start = items.length;
  mount(box, h("div", { class: "rb-sh" }, "Thuật ngữ"), rows.map((r, k) => {
    const el = h("button", { type: "button", class: "rb-sr", onMousedown: (e) => { e.preventDefault(); openTerm(r.key); }, onMouseenter: () => mark(start + k) },
      h("span", { class: "rb-sr-ic" }, ico("term", 17)), h("span", { class: "rb-sr-t" }, h("b", {}, r.name), h("small", {}, `${r.books} cuốn`)));
    items.push({ el, go: () => openTerm(r.key) });
    return el;
  }));
}
function openTerm(key) { showTerm(key); go("mterms"); close(); input.blur(); }
function mark(i) { cur = i; items.forEach((it, k) => it.el.classList.toggle("on", k === i)); }
function move(d) { if (!items.length) return; mark((cur + d + items.length) % items.length); items[cur].el.scrollIntoView({ block: "nearest" }); }
