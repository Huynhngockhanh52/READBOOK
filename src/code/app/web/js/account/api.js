// HTTP calls of the Account page (src/code/account/api.py), admin only.
import { request } from "../api.js";

const A = "/api/account/accounts";

export const aapi = {
  list: () => request("GET", A),
  create: (username, password) => request("POST", A, { username, password }),
  patch: (id, flags) => request("PATCH", `${A}/${id}`, flags),
  password: (id, password) => request("PUT", `${A}/${id}/password`, { password }),
  remove: (id) => request("DELETE", `${A}/${id}`),
  grants: (id) => request("GET", `${A}/${id}/chapters`),
  setGrants: (id, body) => request("PUT", `${A}/${id}/chapters`, body),
  catalog: () => request("GET", "/api/account/catalog"),
};
