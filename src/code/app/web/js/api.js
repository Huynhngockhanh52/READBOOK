// Thin wrapper around the HTTP API (library/api/routes.py). The session lives in an HttpOnly cookie.

export async function request(method, url, body) {
  const res = await fetch(url, {
    method,
    credentials: "same-origin",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401 && !url.startsWith("/api/auth/")) {
    window.dispatchEvent(new CustomEvent("auth-required"));   // session expired: back to the login screen
  }
  if (!res.ok) {
    let detail = `Lỗi ${res.status}`;
    try {
      const data = await res.json();
      detail = typeof data.detail === "string" ? data.detail : (data.detail?.[0]?.msg || detail);
    } catch { /* not JSON */ }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export const api = {
  me: () => request("GET", "/api/auth/me"),
  login: (username, password) => request("POST", "/api/auth/login", { username, password }),
  register: (username, password) => request("POST", "/api/auth/register", { username, password }),
  logout: () => request("POST", "/api/auth/logout"),
  library: () => request("GET", "/api/library"),
  getBook: (id) => request("GET", `/api/books/${id}`),
  updateBook: (id, changes) => request("PATCH", `/api/books/${id}`, changes),
  openBook: (id, format) => request("POST", `/api/books/${id}/open`, { format }),
  sync: () => request("POST", "/api/sync"),
  // admin page
  overview: () => request("GET", "/api/admin/overview"),
  job: () => request("GET", "/api/admin/jobs"),
  startJob: (body) => request("POST", "/api/admin/jobs", body),
  stopJob: () => request("POST", "/api/admin/jobs/stop"),
  addLink: (body) => request("POST", "/api/admin/links", body),
  dropLink: (id) => request("DELETE", `/api/admin/links/${id}`),
  // path workspace: learning paths built by hand
  createPath: (body) => request("POST", "/api/admin/custom-paths", body),
  patchPath: (id, body) => request("PATCH", `/api/admin/custom-paths/${id}`, body),
  deletePath: (id) => request("DELETE", `/api/admin/custom-paths/${id}`),
  addPathBook: (id, body) => request("POST", `/api/admin/custom-paths/${id}/books`, body),
  dropPathBook: (id, bookId) => request("DELETE", `/api/admin/custom-paths/${id}/books/${bookId}`),
  orderPath: (id, bookIds, steps, columns) => request("PUT", `/api/admin/custom-paths/${id}/order`, { book_ids: bookIds, steps, columns }),
  branchLayout: (fieldId, bookIds, steps, columns) => request("PUT", `/api/admin/branches/${fieldId}/layout`, { book_ids: bookIds, steps, columns }),
  addPathLink: (id, body) => request("POST", `/api/admin/custom-paths/${id}/links`, body),
  dropPathLink: (id, linkId) => request("DELETE", `/api/admin/custom-paths/${id}/links/${linkId}`),
};
