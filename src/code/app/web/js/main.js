// Entry point: log in, load the library, start the shell (top bar, ribbon, pages); theme, search, address bar.
import { api } from "./api.js";
import { setLibrary, setState, state, subscribe } from "./store.js";
import { icon, ICONS, mount, storage } from "./utils.js";
import { initAdmin } from "./admin/index.js";
import { showAuth } from "./components/auth.js";
import { forgetToc, initDetail, renderDetail } from "./components/detail.js";
import { initResults } from "./components/results.js";
import { initRoadmap } from "./components/roadmap.js";
import { hasUnsaved } from "./account/grants.js";
import { registerPages } from "./pages.js";
import { go, refresh, startShell } from "./shell/app.js";
import { initDock } from "./shell/dock.js";
import { initRibbon } from "./shell/ribbon.js";
import { initSearch } from "./shell/search.js";
import { foldButton } from "./shell/topbar.js";

const $ = (id) => document.getElementById(id);
const els = {
  results: $("results"), dialog: $("book"),
  roadmap: $("roadmap-body"), admin: $("admin-page"), auth: $("auth"), search: $("search"), theme: $("theme-btn"),
  brand: $("brand"), userName: $("user-name"), userRole: $("user-role"), logout: $("logout-btn"), modtabs: $("modtabs"),
};

let ready = false;
function render(s, patch = {}) {
  if (!ready) return;
  const onlyDialog = Object.keys(patch).length === 1 && "openBookId" in patch;
  if (!onlyDialog) refresh(s, patch);
  renderDetail(s, patch);
  if ("openBookId" in patch) syncHash(s.openBookId);
}

// ---------- the open book lives in the address bar (#sach-12): Back closes it, a link reopens it ----------
const HASH = /^#sach-(\d+)$/;
function bookFromHash() {
  const m = location.hash.match(HASH);
  return m ? Number(m[1]) : null;
}
function syncHash(id) {
  const want = id == null ? "" : `#sach-${id}`;
  if (location.hash === want) return;
  if (id == null) history.back();
  else history.pushState(null, "", want);
}

// ---------- light / dark ----------
function currentTheme() {
  return document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}
function paintThemeButton() {
  const dark = currentTheme() === "dark";
  mount(els.theme, icon(dark ? ICONS.sun : ICONS.moon, 17));
  els.theme.setAttribute("aria-label", dark ? "Chuyển sang nền sáng" : "Chuyển sang nền tối");
  els.theme.title = els.theme.getAttribute("aria-label");
}

// ---------- account ----------
function showUser(user) {
  els.userName.textContent = user.username;
  els.userRole.textContent = user.kind === "admin" ? "Admin" : user.kind === "class" ? "Lớp" : "Chỉ xem";
  els.userRole.dataset.role = user.kind;
  document.body.classList.toggle("is-admin", user.role === "admin");    // .admin-only elements need this
}

async function signIn() {
  let user;
  try {
    user = await api.me();
  } catch {
    user = await showAuth(els.auth);
  }
  document.body.classList.remove("locked");
  state.user = user;
  showUser(user);
}

async function load() {
  setLibrary(await api.library());
}

function wire() {
  initResults(els.results);
  initRoadmap(els.roadmap);
  initAdmin(els.admin, { onLibraryChanged: async () => { state.books.forEach((b) => forgetToc(b.id)); await load(); } });
  initDetail(els.dialog);
  initRibbon($("ribbon-box"), { onCmd: go });
  foldButton($("fold-btn"));
  registerPages();
  subscribe(render);
  window.addEventListener("popstate", () => setState({ openBookId: bookFromHash() }));
  window.addEventListener("auth-required", () => location.reload());

  els.brand.addEventListener("click", (e) => { e.preventDefault(); setState({ selectedField: null, group: null }); go("lview"); });
  initSearch(els.search);
  document.addEventListener("keydown", (e) => {
    const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName) || document.activeElement.isContentEditable;
    if (e.key === "/" && !typing && !document.body.classList.contains("locked")) {
      e.preventDefault();
      els.search.focus();
    }
  });

  // sticky bars sit right under the header, whose height changes with the ribbon (folded or not) and the window
  const header = $("rb");
  const measure = () => document.documentElement.style.setProperty("--header-h", `${header.offsetHeight}px`);
  new ResizeObserver(measure).observe(header);
  measure();

  paintThemeButton();
  els.theme.addEventListener("click", () => {
    const next = currentTheme() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    storage.set("theme", next);
    paintThemeButton();
  });

  mount(els.logout, icon(["M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4", "M16 17l5-5-5-5", "M21 12H9"], 15));
  els.logout.addEventListener("click", async () => {
    if (hasUnsaved() && !confirm("Còn phần cấp chương chưa lưu. Vẫn đăng xuất?")) return;   // before the session goes
    try { await api.logout(); } finally { location.reload(); }
  });
}

wire();
signIn().then(load).then(() => {
  ready = true;
  if (state.user?.kind === "admin") initDock($("dock"));
  startShell(state.user, els.modtabs);
  const id = bookFromHash();
  if (id != null) {
    history.replaceState(null, "", location.pathname);   // so closing the window does not leave the app
    setState({ openBookId: id });
  }
}).catch((err) => {
  els.results.textContent = `Không tải được thư viện: ${err.message}. Hãy chạy lại KAHs_lib.bat.`;
});
