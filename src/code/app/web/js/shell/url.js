// The address of every page (pure): /<module>/<area>, e.g. /management/books, /terminology/study.
// Module and area keys of the shell ↔ the words shown in the address bar. Nothing below the area (no book, chapter
// or term in the address): the page remembers what was open, as before.

const MODS = { library: "library", admin: "management", translate: "translate", slide: "slide", pipeline: "pipeline",
  terms: "terminology", account: "account" };
const AREAS = {
  library: { lib: "", road: "road" },
  admin: { over: "overview", books: "books", fields: "fields", toc: "toc", paths: "paths" },
  translate: { list: "books", read: "read", proc: "process" },
  slide: { list: "books", view: "view", proc: "process" },
  pipeline: { main: "run" },
  terms: { notes: "notes", terms: "terms", study: "study", map: "map", proc: "process" },
  account: { acc: "classes", grant: "grants" },
};
const MONITOR = "monitor";                          // every module has it
const modOf = Object.fromEntries(Object.entries(MODS).map(([k, v]) => [v, k]));

/** {mod, area} → "/management/books". */
export function toPath({ mod, area }) {
  const slug = area === MONITOR ? MONITOR : AREAS[mod]?.[area] ?? "";
  return "/" + [MODS[mod], slug].filter(Boolean).join("/");
}

/** "/management/books" → {mod, area}; null when the path is not a page of the app. */
export function fromPath(pathname) {
  const parts = String(pathname || "").split("/").filter(Boolean);
  const mod = modOf[parts[0]];
  if (!mod || parts.length > 2) return null;
  const slug = parts[1] ?? "";
  if (slug === MONITOR) return { mod, area: MONITOR };
  const area = Object.keys(AREAS[mod]).find((k) => AREAS[mod][k] === slug);
  return area === undefined ? null : { mod, area };
}
