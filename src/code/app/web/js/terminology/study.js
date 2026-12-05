// Terminology › Tra cứu › Trang học (design 18c § 5, mock-up terminology-preview-20): left, the terms that have a
// page (scope, search, learning state); middle, the page — title, Vietnamese name, chips, the cards on a progress
// rail (studyCards.js), Đã hiểu / Học sau / Tiếp theo; right, Mục lục and Tuỳ biến thẻ (studyPanel.js).
import { go } from "../shell/app.js";
import { fold, h, mount, storage, toast } from "../utils.js";
import { termApi } from "./api.js";
import { buildCards, cardEl } from "./studyCards.js";
import { cardOrder, studyPanel } from "./studyPanel.js";
import { showTerm } from "./terms.js";

const LEARN = { HIEU: "Đã hiểu", SAU: "Học sau" };
let key = storage.get("studyKey", null);
let query = "";
let scope = storage.get("studyScope", "");
let all = null;                                     // every term (name → key, books, page), for related links
let pages = [];
let pageBox = null, panelBox = null, paintList = () => {};

/** Open the study page of `k` next time the area is drawn. */
export function showStudy(k) { key = k; storage.set("studyKey", k); }

const inScope = () => pages.filter((t) => !scope || t.scope === scope);

export async function renderStudy(el) {
  if (!all) {
    try { all = await termApi.list({ limit: 5000 }); } catch (err) { toast(err.message, { error: true }); all = []; }
  }
  try { pages = await termApi.pages(); } catch (err) {
    mount(el, h("section", { class: "pt-card adm-pad" }, h("p", {}, `Không đọc được danh sách trang học (${err.message}).`),
      h("p", { class: "muted" }, "Nếu vừa cập nhật app: tắt rồi mở lại server (KAHs_lib.bat) để server có các API mới của trang học.")));
    return;
  }
  const books = new Map(all.map((t) => [t.key, t.books]));
  const scopes = [...new Set(pages.map((t) => t.scope).filter(Boolean))].sort();
  if (scope && !scopes.includes(scope)) scope = "";
  if (!key || !inScope().some((t) => t.key === key)) key = inScope()[0]?.key ?? null;
  const listBox = h("div", { class: "st-list" });
  paintList = () => {
    const want = fold(query.trim());
    mount(listBox, inScope().filter((t) => !want || fold(t.name).includes(want)).map((t) =>
      h("button", { type: "button", class: `st-item${t.key === key ? " on" : ""}`, title: t.category, onClick: () => open(t.key) },
        h("span", { class: `st-dot ${t.learn || ""}` }), h("span", {}, t.name), h("small", {}, books.has(t.key) ? `${books.get(t.key)} cuốn` : ""))));
  };
  const scopeSel = scopes.length > 1 ? h("select", { class: "pt-in", "aria-label": "Phạm vi", onChange: (e) => {
    scope = e.target.value; storage.set("studyScope", scope); key = inScope()[0]?.key ?? null; paintList(); paintPage();
  } }, h("option", { value: "" }, `Mọi phạm vi (${pages.length})`),
    scopes.map((s) => h("option", { value: s, selected: s === scope }, `${s} (${pages.filter((t) => t.scope === s).length})`))) : null;
  pageBox = h("article", { class: "st-page" });
  panelBox = h("div", { class: "st-right" });
  mount(el, h("div", { class: "st" },
    h("aside", { class: "pt-card st-side" }, scopeSel,
      h("input", { type: "search", class: "pt-in", placeholder: "Tìm trang học…", value: query, onInput: (e) => { query = e.target.value; paintList(); } }), listBox),
    pageBox, panelBox));
  paintList();
  if (!pages.length) { mount(pageBox, h("p", { class: "muted" }, "Chưa có trang học nào. Bước 4 (AI viết trang học) tạo trang cho từng thuật ngữ.")); return; }
  await paintPage();
}

function open(k) { showStudy(k); paintList(); paintPage(); window.scrollTo({ top: 0, behavior: "smooth" }); }

function onTerm(name) {
  const t = all.find((x) => x.name.toLowerCase() === name.toLowerCase());
  if (!t) return;
  if (t.page) open(t.key); else { showTerm(t.key); go("mterms"); }
}

async function paintPage() {
  if (!pageBox || !key) return;
  const want = key;
  let page;
  try { page = await termApi.page(want); } catch (err) { toast(err.message, { error: true }); return; }
  if (want !== key || !page.exists) return;
  const m = page.meta, t = all.find((x) => x.key === want), list = inScope();
  const next = list[list.findIndex((x) => x.key === want) + 1];
  const cards = buildCards(page, onTerm);
  const byKey = new Map(cards.map((c) => [c.key, c]));
  const shown = cardOrder().map((k) => byKey.get(k)).filter(Boolean);
  const stalk = h("div", { class: "st-stalk" }, shown.map((c, i) => cardEl(c, i + 1)));
  const learnBtn = (v) => h("button", { type: "button", class: `btn ${m.learn === v ? "primary" : ""}`, "aria-pressed": String(m.learn === v), onClick: async () => {
    const learn = m.learn === v ? "" : v;
    try { await termApi.saveMine(want, { learn }); m.learn = learn; const p = pages.find((x) => x.key === want); if (p) p.learn = learn; paintList(); paintPage(); }
    catch (err) { toast(err.message, { error: true }); } } }, v === "HIEU" ? (m.learn === v ? "Đã hiểu ✓" : "Đã hiểu") : "Học sau");
  mount(pageBox,
    h("header", { class: "pt-card st-head" },
      h("div", { class: "st-crumb" }, [m.scope, m.category].filter(Boolean).join(" › ")),
      h("h1", {}, m.name), m.vi ? h("div", { class: "st-vi" }, m.vi) : null,
      h("div", { class: "st-chips" }, m.minutes ? h("span", { class: "chip" }, `${m.minutes} phút đọc`) : null,
        t ? h("span", { class: "chip" }, `${t.books} cuốn nhắc tới`) : null,
        m.learn ? h("span", { class: `chip st-learn ${m.learn}` }, LEARN[m.learn]) : null,
        h("button", { type: "button", class: "btn small ghost", onClick: () => { showTerm(want); go("mterms"); } }, "Xem nơi xuất hiện"))),
    stalk,
    h("div", { class: "pt-card st-end" }, learnBtn("HIEU"), learnBtn("SAU"),
      next ? h("button", { type: "button", class: "st-next", onClick: () => open(next.key) }, h("small", {}, "Tiếp theo"), h("b", {}, next.name)) : null));
  mount(panelBox, studyPanel(stalk, paintPage));
}
