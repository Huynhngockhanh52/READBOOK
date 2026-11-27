// HTTP calls of the Slide page (src/code/slide/api.py). A book is addressed by its two folder names
// data/<year>/<title>/ (the same books as Translate), each URL-encoded on its own. Runs go through js/queue.js.
import { request } from "../api.js";

const e = encodeURIComponent;
const bookUrl = (year, title) => `/api/slide/books/${e(year)}/${e(title)}`;
const chapterUrl = (year, title, key) => `${bookUrl(year, title)}/chapters/${e(key)}`;

export const sapi = {
  books: () => request("GET", "/api/slide/books"),
  book: (year, title) => request("GET", bookUrl(year, title)),
  slides: (year, title, key) => request("GET", `${chapterUrl(year, title, key)}/slides`),
  pdfUrl: (year, title, key) => `${chapterUrl(year, title, key)}/pdf`,
  pptxUrl: (year, title, key) => `${chapterUrl(year, title, key)}/pptx`,
  open: (year, title, what, key = null) => request("POST", `${bookUrl(year, title)}/open`, { what, key }),
};
