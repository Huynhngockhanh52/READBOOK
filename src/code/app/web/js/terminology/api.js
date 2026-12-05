// HTTP calls of the Terminology area (src/code/terminology/api.py, admin only).
import { request } from "../api.js";

const e = encodeURIComponent;
const qs = (params) => {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(params || {})) if (v !== undefined && v !== null && v !== "") s.set(k, v);
  const text = s.toString();
  return text ? `?${text}` : "";
};

export const termApi = {
  fields: () => request("GET", "/api/terms/fields"),
  books: (field) => request("GET", `/api/terms/books${qs({ field })}`),
  notes: (stem) => request("GET", `/api/terms/notes/${e(stem)}`),
  saveNote: (stem, body) => request("PUT", `/api/terms/notes/${e(stem)}`, body),
  dropNote: (stem, name, hash) => request("DELETE", `/api/terms/notes/${e(stem)}${qs({ name, hash })}`),   // CI/CD-safe
  filter: (stem) => request("GET", `/api/terms/filter/${e(stem)}`),                     // the AI filter's proposal (step f)
  acceptFilter: (stem, names) => request("POST", `/api/terms/filter/${e(stem)}/accept`, { names }),
  list: (params) => request("GET", `/api/terms/list${qs(params)}`),
  item: (key) => request("GET", `/api/terms/item/${e(key)}`),
  graph: (field, minBooks) => request("GET", `/api/terms/graph${qs({ field, min_books: minBooks })}`),
  merge: (alias, target) => request("POST", "/api/terms/merge", { alias, target }),
  khongGop: (a, b) => request("POST", "/api/terms/khonggop", { a, b }),
  log: (q) => request("GET", `/api/terms/log${qs({ q })}`),
  stats: () => request("GET", "/api/terms/stats"),
  page: (key) => request("GET", `/api/terms/page/${e(key)}`),
  pages: () => request("GET", "/api/terms/pages"),
  saveMine: (key, body) => request("PUT", `/api/terms/page/${e(key)}/mine`, body),
  figureUrl: (book, label) => `/api/terms/figure${qs({ book, label })}`,
  where: (book, label) => request("GET", `/api/terms/where${qs({ book, label })}`),
  fileUrl: (book) => `/api/terms/open${qs({ book })}`,
};

/** Mở PDF ở trang: `pdf` là chỉ số trang (0 = trang đầu); `label` là trang in (sổ tay) — hỏi server đổi ra chỉ số. */
export async function openPage(book, { pdf = null, label = null } = {}) {
  const win = window.open("about:blank", "_blank");            // opened now, inside the click: not a blocked popup
  let index = pdf;
  if (index == null && label != null) {
    try { index = (await termApi.where(book, label)).pdf; } catch { index = null; }
  }
  const url = termApi.fileUrl(book) + (index != null ? `#page=${index + 1}` : "");
  if (win) win.location.href = url;
  else window.location.href = url;
}
