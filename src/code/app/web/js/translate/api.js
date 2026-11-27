// HTTP calls of the Translate page (src/code/translate/api.py). A book is addressed by its two folder names
// data/<year>/<title>/, each URL-encoded on its own.
import { request } from "../api.js";

const e = encodeURIComponent;
const bookUrl = (year, title) => `/api/translate/books/${e(year)}/${e(title)}`;

export const tapi = {
  books: () => request("GET", "/api/translate/books"),
  create: (stem, format) => request("POST", "/api/translate/books", { stem, format }),
  book: (year, title) => request("GET", bookUrl(year, title)),
  suggest: (year, title) => request("GET", `${bookUrl(year, title)}/suggest`),
  outline: (year, title) => request("GET", `${bookUrl(year, title)}/outline`),
  sourceUrl: (year, title) => `${bookUrl(year, title)}/source`,
  saveChapters: (year, title, chapters) => request("PUT", `${bookUrl(year, title)}/chapters`, { chapters }),
  chapter: (year, title, key) => request("GET", `${bookUrl(year, title)}/chapters/${e(key)}`),
  review: (year, title, key) => request("POST", `${bookUrl(year, title)}/chapters/${e(key)}/review`),
  unreview: (year, title, key) => request("DELETE", `${bookUrl(year, title)}/chapters/${e(key)}/review`),
  open: (year, title, what, key = null) => request("POST", `${bookUrl(year, title)}/open`, { what, key }),
  imageUrl: (year, title, name) => `${bookUrl(year, title)}/img/${e(name)}`,
};                                              // runs: the shared queue, js/queue.js (/api/queue)

export const STEP_NAMES = { part: "Tách", text: "Text", md: "Dịch", docx: "DOCX", done: "Duyệt" };
export const MODELS = ["codex", "claude", "gemini", "non-codex", "non-claude"];
export const READER_LABELS = { done: "Đã duyệt", docx: "DOCX chưa duyệt", md: "Bản dịch thô" };
