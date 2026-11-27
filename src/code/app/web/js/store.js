// App state, derived indexes and filtering. Components read from here and call setState.
import { fold, storage } from "./utils.js";

export const STATUS_LABELS = { chua_doc: "Chưa đọc", dang_doc: "Đang đọc", da_doc: "Đã đọc" };
export const LEVEL_LABELS = { co_ban: "Cơ bản", trung_cap: "Trung cấp", nang_cao: "Chuyên sâu" };
// where a book's information stands: edited by hand, checked by the admin, written by the LLM, or a first guess
export const SOURCE_LABELS = { ban: "Đã sửa tay", duyet: "Đã duyệt", claude: "LLM viết", auto: "Máy đoán" };
export const sourceOf = (b) => (b.meta_by === "ban" ? "ban" : b.reviewed ? "duyet" : b.meta_by === "claude" ? "claude" : "auto");

export const state = {
  books: [],
  fields: [],
  maxFields: 5,
  selectedField: storage.get("selectedField", null),
  group: storage.get("group", null),   // tab group ("[Group]" in taxonomy.txt) chosen without a field
  query: "",
  format: "all",        // all | pdf | epub | both
  status: "all",        // all | chua_doc | dang_doc | da_doc
  quick: null,          // null | no_summary | auto_fields
  tag: null,
  sort: storage.get("sort", "title"),
  view: storage.get("view", "list"),   // list | grid
  level: "all",         // all | co_ban | trung_cap | nang_cao | none
  mark: "all",          // all | yeu_thich | quan_trong | chu_y | xem_them | chua_day_du | none (admin only)
  edited: "all",        // all | ban | duyet | claude | auto: the source label, see sourceOf() (admin only)
  area: storage.get("area", "management"),      // management | translate | slide | pipeline | account (shell/areas.js)
  page: storage.get("page", "library"),          // library | roadmap | admin  (inside Management)
  roadmapMode: storage.get("roadmapMode", "map"), // map | path | custom
  openBookId: null,
  user: null,           // { username, role, kind: admin | class | viewer, learn, lecture, pptx } once logged in
  links: [],            // learning-path arrows {id, field_id, from_id, to_id, note}
  branchOf: new Map(),  // book id -> branch (level-2 field) of its learning path
  branchBy: {},         // branch id -> "claude" | "ban" (edited by hand)
  customPaths: [],      // learning paths built by hand {id, title, note, books: [ids], steps: {id: step}, links: [...]}
  branchLayout: [],     // {field_id, book_id, step, sort}: branch paths arranged by hand on the board
  branchColumns: {},    // branch id -> {level: columns of its lane on the board}
};

export const isAdmin = () => state.user?.role === "admin";
export const isClass = () => state.user?.kind === "class";   // class account: Đọc / Xem only (Account)

const REMEMBERED = ["selectedField", "group", "sort", "view", "area", "page", "roadmapMode"];
const listeners = new Set();
export function subscribe(fn) { listeners.add(fn); }
export function setState(patch) {
  Object.assign(state, patch);
  for (const key of REMEMBERED) if (key in patch) storage.set(key, state[key]);
  listeners.forEach((fn) => fn(state, patch));
}

// ---------- field tree index ----------
export const tree = { byId: new Map(), children: new Map(), roots: [], total: new Map() };

function buildTree(fields) {
  tree.byId = new Map(fields.map((f) => [f.id, f]));
  tree.children = new Map();
  tree.roots = [];
  for (const f of fields) {
    if (f.parent_id == null) tree.roots.push(f);
    else (tree.children.get(f.parent_id) || tree.children.set(f.parent_id, []).get(f.parent_id)).push(f);
  }
}

/** [root, ..., field] for a field id. */
export function fieldTrail(id) {
  const trail = [];
  for (let f = tree.byId.get(id); f; f = tree.byId.get(f.parent_id)) trail.unshift(f);
  return trail;
}

/** The level-1 field above (or equal to) a field id. */
export function topOf(id) { return fieldTrail(id)[0] || null; }

// Empty fields stay in the tree (the LLM may file new books there) but are not shown.
/** Whether any book of the library is filed under a field, whatever the search and filters. */
export function hasBooks(id) { return (tree.total.get(id) || 0) > 0; }
export function shownRoots() { return tree.roots.filter((f) => hasBooks(f.id)); }
export function shownChildren(id) { return (tree.children.get(id) || []).filter((f) => hasBooks(f.id)); }

/** The group shown in the second tab row: the chosen field's group, else the group chosen on its own. */
export function activeGroup() {
  if (state.selectedField != null) return topOf(state.selectedField)?.grp ?? null;
  return state.group;
}

/** [{group, fields}] of the shown top-level fields, in taxonomy order. */
export function rootGroups() {
  const out = [];
  for (const f of shownRoots()) {
    if (!out.length || out.at(-1).group !== (f.grp || null)) out.push({ group: f.grp || null, fields: [] });
    out.at(-1).fields.push(f);
  }
  return out;
}

// ---------- books ----------
function decorate(book) {
  const ancestors = new Set();
  for (const id of book.field_ids) fieldTrail(id).forEach((f) => ancestors.add(f.id));
  const primary = book.field_ids[0] ?? null;
  const groups = new Set([...ancestors].map((id) => tree.byId.get(id)).filter((f) => f?.depth === 1 && f.grp).map((f) => f.grp));
  return {
    ...book,
    fieldSet: ancestors,
    groups,
    formats: new Set(book.files.map((f) => f.format)),
    top: primary == null ? null : topOf(primary),
    trail: primary == null ? [] : fieldTrail(primary),
    haystack: fold([book.title, book.stem, book.tags.join(" "), book.summary, book.learn, book.note].join(" ")),
  };
}

export function setLibrary(data) {
  buildTree(data.fields);
  if (state.selectedField != null && !tree.byId.has(state.selectedField)) state.selectedField = null;
  if (state.group != null && !tree.roots.some((f) => f.grp === state.group)) state.group = null;
  const books = data.books.map(decorate);
  tree.total = new Map();
  for (const b of books) for (const id of b.fieldSet) tree.total.set(id, (tree.total.get(id) || 0) + 1);
  setState({
    books, fields: data.fields, maxFields: data.max_fields_per_book,
    links: data.links || [], branchBy: data.branch_by || {}, customPaths: data.custom_paths || [], branchLayout: data.branch_layout || [], branchColumns: data.branch_columns || {},
    branchOf: new Map(Object.entries(data.branch_of || {}).map(([book, field]) => [Number(book), field])),
  });
}

/** Books of a learning-path branch, and its arrows. */
export function branchBooks(fieldId) { return state.books.filter((b) => state.branchOf.get(b.id) === fieldId); }
export function branchLinks(fieldId) { return state.links.filter((l) => l.field_id === fieldId); }

/** After the admin adds or removes an arrow: the server returns the branch's arrows. */
export function replaceBranchLinks(fieldId, links) {
  setState({ links: state.links.filter((l) => l.field_id !== fieldId).concat(links),
             branchBy: { ...state.branchBy, [fieldId]: "ban" } });
}

/** A branch's books in board order and their steps inside each level (arranged by hand, else by title). */
export function branchArranged(fieldId) {
  const rows = state.branchLayout.filter((r) => r.field_id === fieldId);
  const at = new Map(rows.map((r) => [r.book_id, r]));
  const books = branchBooks(fieldId).sort((a, b) => ((at.get(a.id)?.sort ?? 1e6) - (at.get(b.id)?.sort ?? 1e6))
    || a.title.localeCompare(b.title));
  return { books, steps: Object.fromEntries(rows.filter((r) => r.step > 0).map((r) => [r.book_id, r.step])),
           columns: state.branchColumns[fieldId] || {} };
}
export function replaceBranchLayout(fieldId, rows, columns) {
  setState({ branchLayout: state.branchLayout.filter((r) => r.field_id !== fieldId).concat(rows),
             branchColumns: { ...state.branchColumns, [fieldId]: columns || {} },
             branchBy: { ...state.branchBy, [fieldId]: "ban" } });
}

/** After the admin changes a hand-made path: the server returns the whole path. */
export function replaceCustomPath(path) {
  const others = state.customPaths.filter((p) => p.id !== path.id);
  setState({ customPaths: [...others, path].sort((a, b) => a.title.localeCompare(b.title, "vi")) });
}
export function removeCustomPath(id) { setState({ customPaths: state.customPaths.filter((p) => p.id !== id) }); }

export function replaceBook(book) {
  setState({ books: state.books.map((b) => (b.id === book.id ? decorate(book) : b)) });
}

export function bookById(id) { return state.books.find((b) => b.id === id); }

/** Every filter except the field one (the tab and chip counts use this). */
function matchesFilters(b, q) {
  if (q && !b.haystack.includes(q)) return false;
  if (state.format === "pdf" && !b.formats.has("pdf")) return false;
  if (state.format === "epub" && !b.formats.has("epub")) return false;
  if (state.format === "both" && b.formats.size < 2) return false;
  if (state.status !== "all" && b.status !== state.status) return false;
  if (state.quick === "no_summary" && b.summary) return false;
  if (state.quick === "auto_fields" && !b.fields_auto) return false;
  if (state.tag && !b.tags.includes(state.tag)) return false;
  if (state.level === "none" && b.level) return false;
  if (state.level !== "all" && state.level !== "none" && b.level !== state.level) return false;
  const marks = b.marks || [];
  if (state.mark === "none" && marks.length) return false;
  if (state.mark !== "all" && state.mark !== "none" && !marks.includes(state.mark)) return false;
  if (state.edited !== "all" && sourceOf(b) !== state.edited) return false;
  return true;
}

const SORTS = {
  title: (a, b) => a.title.localeCompare(b.title, "vi", { sensitivity: "base" }),
  newest: (a, b) => (b.year || 0) - (a.year || 0) || SORTS.title(a, b),
  oldest: (a, b) => (a.year || 9999) - (b.year || 9999) || SORTS.title(a, b),
  added: (a, b) => b.added_at.localeCompare(a.added_at) || SORTS.title(a, b),
};

export function visibleBooks() {
  const q = fold(state.query.trim());
  return state.books
    .filter((b) => matchesFilters(b, q) && (state.selectedField != null ? b.fieldSet.has(state.selectedField)
      : state.group == null || b.groups.has(state.group)))
    .sort(SORTS[state.sort] || SORTS.title);
}

/** {fieldId: books under it} with the current non-field filters; key "all" for the total. */
export function fieldCounts() {
  const q = fold(state.query.trim());
  const counts = new Map([["all", 0]]);
  for (const b of state.books) {
    if (!matchesFilters(b, q)) continue;
    counts.set("all", counts.get("all") + 1);
    for (const id of b.fieldSet) counts.set(id, (counts.get(id) || 0) + 1);
    for (const g of b.groups) counts.set(`g:${g}`, (counts.get(`g:${g}`) || 0) + 1);
  }
  return counts;
}

/** Numbers for the stats strip. */
export function statsOf(books) {
  const s = { total: books.length, summarized: 0, reading: 0, done: 0, pdf: 0, epub: 0, both: 0,
    levels: { co_ban: 0, trung_cap: 0, nang_cao: 0, none: 0 } };
  for (const b of books) {
    s.levels[b.level || "none"]++;
    if (b.summary) s.summarized++;
    if (b.status === "dang_doc") s.reading++;
    if (b.status === "da_doc") s.done++;
    if (b.formats.has("pdf")) s.pdf++;
    if (b.formats.has("epub")) s.epub++;
    if (b.formats.size > 1) s.both++;
  }
  return s;
}

/** A few covers from a field, newest first, for the overview tiles. */
export function sampleCovers(fieldId, n = 4) {
  return state.books
    .filter((b) => b.cover && b.fieldSet.has(fieldId))
    .sort((a, b) => (b.year || 0) - (a.year || 0))
    .slice(0, n);
}
