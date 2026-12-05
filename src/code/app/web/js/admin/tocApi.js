// Client of the editable table of contents (management/api_toc.py) and the cached state of every book.
import { request } from "../api.js";

const BASE = "/api/admin/toc";
let states = null;   // Map(book id → approved | draft | bad | new), null until loaded

export const tocApi = {
  list: () => request("GET", BASE),
  get: (id) => request("GET", `${BASE}/${id}`),
  save: (id, body) => request("PUT", `${BASE}/${id}`, body),
  autofix: (id) => request("POST", `${BASE}/${id}/autofix`),
  approve: (id, hash) => request("POST", `${BASE}/${id}/approve`, { hash }),
  unapprove: (id, hash) => request("POST", `${BASE}/${id}/unapprove`, { hash }),
};

export const tocStates = () => states;
export async function loadTocStates() {
  try { states = new Map((await tocApi.list()).map((r) => [r.book_id, r.state])); } catch { states = new Map(); }
  return states;
}
export function setTocState(id, value) { if (states) states.set(id, value); }
