// Entry point: log in, load the library, wire components to the store; theme, search, sync, pages, address bar.
import { api } from "./api.js";
import { isAdmin, setLibrary, setState, state, subscribe } from "./store.js";
import { icon, ICONS, mount, storage, toast } from "./utils.js";
import { initAdmin, renderAdmin } from "./components/admin.js";
import { showAuth } from "./components/auth.js";
import { forgetToc, initDetail, renderDetail } from "./components/detail.js";
import { initHero, renderHero } from "./components/hero.js";
import { initResults, renderResults } from "./components/results.js";
import { initRoadmap, renderRoadmap } from "./components/roadmap.js";
import { hasUnsaved } from "./account/grants.js";
import { renderAccount } from "./account/index.js";
import { renderPipeline } from "./pipeline/index.js";
import { renderTerminology } from "./terminology/index.js";
import { areasFor, startArea } from "./shell/areas.js";
import { renderSoon } from "./shell/soon.js";
import { renderSlide } from "./slide/index.js";
import { renderTranslate } from "./translate/index.js";
import { initTabs, renderTabs } from "./components/tabs.js";
import { initToolbar, renderToolbar } from "./components/toolbar.js";

const $ = (id) => document.getElementById(id);
const els = {
  tabs: $("tabs"), hero: $("hero"), toolbar: $("toolbar"), results: $("results"), dialog: $("book"),
  library: $("library-page"), roadmap: $("roadmap-page"), admin: $("admin-page"), auth: $("auth"),
  translate: $("translate-page"), slide: $("slide-page"), account: $("account-page"), pipeline: $("pipeline-page"),
  terminology: $("terminology-page"),
  soon: $("soon-page"), pageSwitch: $("page-switch"), searchBox: $("search-box"),
  search: $("search"), sync: $("sync-btn"), theme: $("theme-btn"), brand: $("brand"), total: $("total-badge"),
  userName: $("user-name"), userRole: $("user-role"), logout: $("logout-btn"), areas: $("areas"),
};

// The big functions (shell/areas.js: the admin all, a class account Translate / Slide read-only, a viewer only
// Management). Only Management re-renders on every state change;
// Translate and Slide keep their own state and are drawn when you switch to them.
let shownArea = null;

function renderArea(s) {
  const allowed = areasFor(s.user);                  // shell/areas.js: admin all, a class account Translate / Slide
  const area = allowed.includes(s.area) ? s.area : "management";
  els.areas.hidden = allowed.length < 2;
  els.areas.querySelectorAll("[data-area]").forEach((b) => { b.hidden = !allowed.includes(b.dataset.area); });
  const mgmt = area === "management";
  document.body.dataset.area = area;                 // header layout per function (css/translate.css)
  for (const el of [els.tabs, els.pageSwitch, els.searchBox, els.sync]) el.hidden = !mgmt;
  els.translate.hidden = area !== "translate";
  els.slide.hidden = area !== "slide";
  els.account.hidden = area !== "account";
  els.pipeline.hidden = area !== "pipeline";
  els.terminology.hidden = area !== "terminology";
  els.soon.hidden = mgmt || ["translate", "slide", "account", "pipeline", "terminology"].includes(area);
  document.querySelectorAll("#areas [data-area]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.area === area)));
  if (area !== shownArea) {
    shownArea = area;
    if (area === "translate") renderTranslate(els.translate);
    else if (area === "slide") renderSlide(els.slide);
    else if (area === "account") renderAccount(els.account);
    else if (area === "pipeline") renderPipeline(els.pipeline);
    else if (area === "terminology") renderTerminology(els.terminology);
    else if (!mgmt) renderSoon(els.soon, area);
    window.scrollTo({ top: 0 });
  }
  return mgmt;
}

function render(s, patch = {}) {
  const onlyDialog = Object.keys(patch).length === 1 && "openBookId" in patch;
  if (!onlyDialog) {
    const mgmt = renderArea(s);
    if (s.page === "admin" && !isAdmin()) s.page = "library";      // remembered from an admin session
    els.library.hidden = !mgmt || s.page !== "library";
    els.roadmap.hidden = !mgmt || s.page !== "roadmap";
    els.admin.hidden = !mgmt || s.page !== "admin";
    document.querySelectorAll("[data-page]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.page === s.page)));
    els.total.textContent = s.books.length;
    if (!mgmt) { renderDetail(s, patch); return; }
    renderTabs(els.tabs, patch);
    if (s.page === "roadmap") renderRoadmap(els.roadmap);
    else if (s.page === "admin") renderAdmin(els.admin);
    else {
      renderHero(els.hero);
      renderToolbar(els.toolbar);
      renderResults(els.results);
    }
    els.total.textContent = s.books.length;
    if ("selectedField" in patch || "group" in patch || "page" in patch) window.scrollTo({ top: 0 });
  }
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
  return document.documentElement.dataset.theme
    || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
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
  state.area = startArea(user, storage.get("area", null));   // a class account goes straight to Đọc / Xem
  showUser(user);
}

async function load() {
  setLibrary(await api.library());
}

function wire() {
  initTabs(els.tabs);
  initHero(els.hero);
  initToolbar(els.toolbar);
  initResults(els.results);
  initRoadmap(els.roadmap);
  initAdmin(els.admin, { onLibraryChanged: async () => { state.books.forEach((b) => forgetToc(b.id)); await load(); } });
  initDetail(els.dialog);
  subscribe(render);
  window.addEventListener("popstate", () => setState({ openBookId: bookFromHash() }));
  window.addEventListener("auth-required", () => location.reload());

  els.brand.addEventListener("click", (e) => { e.preventDefault(); setState({ selectedField: null, group: null, page: "library", area: "management" }); });
  let timer = null;
  const applySearch = (toLibrary) => {
    clearTimeout(timer);
    timer = null;
    if (els.search.value !== state.query) setState({ query: els.search.value, ...(toLibrary ? { page: "library" } : {}) });
  };
  document.querySelectorAll("#areas [data-area]").forEach((b) => b.addEventListener("click", () => setState({ area: b.dataset.area })));
  document.querySelectorAll("[data-page]").forEach((b) => b.addEventListener("click", () => {
    if (timer) applySearch(false);  // a search typed just before still applies, but must not pull the page back
    setState({ page: b.dataset.page });
  }));
  els.search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => applySearch(true), 120);
  });
  document.addEventListener("keydown", (e) => {
    const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName);
    if (e.key === "/" && !typing && !document.body.classList.contains("locked")) {
      e.preventDefault();
      els.search.focus();
    }
  });

  // the sticky filter bar sits right under the header, whose height changes with the window width
  const header = document.querySelector(".topbar");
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

  mount(els.sync, icon(ICONS.refresh, 17));
  els.sync.addEventListener("click", async () => {
    if (!isAdmin()) return;
    els.sync.disabled = true;
    els.sync.classList.add("spinning");
    try {
      const r = await api.sync();
      state.books.forEach((b) => forgetToc(b.id));
      await load();
      if (r.warning) toast(r.warning, { error: true });
      else toast(r.added || r.removed || r.summaries
        ? `Quét xong: thêm ${r.added} file, bớt ${r.removed} file, ${r.covers} bìa mới, ${r.summaries} tóm tắt mới`
        : "Quét xong, thư mục sách không có gì thay đổi");
    } catch (err) {
      toast(`Quét không được: ${err.message}`, { error: true });
    } finally {
      els.sync.disabled = false;
      els.sync.classList.remove("spinning");
    }
  });
}

wire();
signIn().then(load).then(() => {
  const id = bookFromHash();
  if (id != null) {
    history.replaceState(null, "", location.pathname);   // so closing the window does not leave the app
    setState({ openBookId: id });
  }
}).catch((err) => {
  els.results.textContent = `Không tải được thư viện: ${err.message}. Hãy chạy lại KAHs_lib.bat.`;
});
