// The cards of a study page (Terminology › Trang học), as in the approved mock-up (terminology-preview-20):
// Định nghĩa · Sơ đồ động · Giải thích · Ví dụ minh hoạ · Hình trong sách · Lưu ý · Tự kiểm tra (flip cards) ·
// Liên quan · Đọc trong sách (cover, chapter, pages, open the page) · Ghi chú của tôi. Each card: {key, title, icon,
// tag (where it comes from), body}. A card whose section the file does not have is left out.
import { state } from "../store.js";
import { ico } from "../shell/icons.js";
import { h } from "../utils.js";
import { blocks } from "../translate/markdown.js";
import { openPage, termApi } from "./api.js";
import { diagramPlayer } from "./diagram/player.js";
import { mentionGroups } from "./status.js";

export const CARDS = [["def", "Định nghĩa", "book"], ["anim", "Sơ đồ động", "play"], ["why", "Giải thích", "info"],
  ["demo", "Ví dụ minh hoạ", "spark"], ["fig", "Hình trong sách", "page"], ["warn", "Lưu ý", "warn"],
  ["check", "Tự kiểm tra", "check"], ["rel", "Liên quan", "map"], ["ref", "Đọc trong sách", "read"], ["mine", "Ghi chú của tôi", "pen"]];
const DIAGRAM = /```diagram\s*\n([\s\S]*?)\n```/g;

const md = (text) => { const el = h("div", { class: "st-md" }); el.innerHTML = blocks(text).join("\n"); return el; };   // blocks() escapes

function diagramsOf(text) {
  const out = [];
  for (const m of String(text || "").matchAll(DIAGRAM)) { try { out.push(JSON.parse(m[1])); } catch { /* left out */ } }
  return out;
}

function quiz(text) {
  const items = [...String(text).matchAll(/^\s*\d+[.)]\s+(.+?)\s*\n\s*>\s*(.+?)\s*$/gm)].map((m) => ({ q: m[1], a: m[2] }));
  return h("div", { class: "st-flash" }, items.map((it) => h("button", { type: "button", class: "st-flip", onClick: (e) => e.currentTarget.classList.toggle("on") },
    h("span", { class: "st-flip-in" }, h("span", { class: "st-face" }, h("b", {}, it.q), h("small", {}, "Bấm để xem đáp án")),
      h("span", { class: "st-face back" }, it.a)))));
}

function figures(text) {
  const rows = String(text).split("\n").map((l) => l.match(/^\s*-\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+)$/)).filter(Boolean);
  return rows.map(([, book, label, cap]) => {
    const lib = state.books.find((b) => b.stem === book);
    return h("div", { class: "st-fig" },
      h("img", { src: termApi.figureUrl(book, label), alt: `${label}, ${lib?.title || book}`, loading: "lazy", onError: (e) => e.target.closest(".st-fig")?.remove() }),
      h("div", {}, h("div", { class: "st-cap" }, cap), h("div", { class: "st-src" }, `${lib?.title || book} · ${label}`)));
  });
}

function related(text, onTerm) {
  const names = String(text).split("\n").map((l) => l.replace(/^\s*[-*]\s*/, "").trim()).filter(Boolean);
  return h("div", { class: "st-rel" }, names.map((n) => h("button", { type: "button", onClick: () => onTerm(n) }, n)));
}

async function reading(key, box) {
  let item;
  try { item = await termApi.item(key); } catch { box.textContent = "Không đọc được vị trí trong sách."; return; }
  const groups = mentionGroups(item.mentions);
  box.replaceChildren(...groups.slice(0, 6).map((g) => {
    const lib = state.books.find((b) => b.stem === g.book);
    return h("div", { class: "st-ref" },
      lib?.cover ? h("img", { class: "st-cover", src: `/covers/${lib.cover}`, alt: "" }) : h("span", { class: "st-cover none" }),
      h("div", {}, h("b", {}, g.title), h("div", { class: "muted" }, [g.chapters.slice(0, 2).join(" · "), g.pages ? `tr. ${g.pages}` : ""].filter(Boolean).join(" · "))),
      g.pdf != null || g.label != null ? h("button", { type: "button", class: "btn small", onClick: () => openPage(g.book, g.pdf != null ? { pdf: g.pdf } : { label: g.label }) },
        `Mở trang ${g.label ?? ""}`.trim()) : null);
  }), ...(groups.length > 6 ? [h("p", { class: "muted" }, `và ${groups.length - 6} cuốn khác (xem ở tab Thuật ngữ)`)] : []));
}

function mine(key, text) {
  let timer = null;
  const area = h("textarea", { class: "st-note", placeholder: "Viết lại bằng lời của bạn: hiểu được rồi thì nhớ lâu hơn." });
  area.value = text || "";
  const save = () => termApi.saveMine(key, { note: area.value }).catch(() => {});
  area.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(save, 900); });
  area.addEventListener("blur", () => { clearTimeout(timer); save(); });
  return area;
}

/** page: GET /api/terms/page/{key}; onTerm(name) opens a related term. → [{key, title, icon, tag, body}] */
export function buildCards(page, onTerm) {
  const sec = Object.fromEntries(page.sections.map((s) => [s.key, s.text]));
  const meta = page.meta, ai = meta.model ? `AI · ${meta.model}` : "AI";
  const def = (sec.definition || "").replace(/\s*\((AI viết|AI chỉnh câu)\)\s*$/, "");
  const fromNote = /\(AI chỉnh câu\)\s*$/.test(sec.definition || "");
  const by = meta.by || {}, hand = (k) => (by[k] === "ban" ? "đã sửa tay · giữ khi chạy lại" : null);
  const demoText = (sec.example || "").replace(DIAGRAM, "").trim();
  const out = [];
  const add = (key, tag, body) => { const [, title, icon] = CARDS.find((c) => c[0] === key); if (body) out.push({ key, title, icon, tag, body }); };
  add("def", hand("definition") || (fromNote ? "từ sổ tay của bạn · AI chỉnh câu" : `${ai} · từ ${meta.sources ?? 0} đoạn trích`), def ? h("div", { class: "st-define" }, md(def)) : null);
  const main = diagramsOf(sec.diagram)[0];
  add("anim", "AI soạn kịch bản · app tự vẽ", main ? diagramPlayer(main, `${meta.name} - so do`) : null);
  add("why", hand("explain") || ai, sec.explain ? md(sec.explain) : null);
  const demoDia = diagramsOf(sec.example)[0];
  add("demo", hand("example") || ai, demoText || demoDia ? h("div", {}, demoText ? md(demoText) : null, demoDia ? diagramPlayer(demoDia, `${meta.name} - vi du`) : null) : null);
  const figs = sec.figures ? figures(sec.figures) : [];
  add("fig", "lấy thẳng từ trang sách · chú thích AI dịch", figs.length ? h("div", {}, figs) : null);
  add("warn", hand("notes") || ai, sec.notes ? md(sec.notes) : null);
  add("check", "bấm thẻ để lật", sec.quiz ? quiz(sec.quiz) : null);
  add("rel", "trong thư viện", sec.related ? related(sec.related, onTerm) : null);
  const refBox = h("div", { class: "st-refs" }, h("p", { class: "muted" }, "Đang tải…"));
  reading(page.key, refBox);
  add("ref", "vị trí lấy từ Index · không cần dịch", refBox);
  add("mine", "chỉ bạn thấy · tự lưu", mine(page.key, sec.mine));
  return out;
}

/** The card element (header with icon, title, tag; body). */
export function cardEl(c, n) {
  return h("section", { class: `st-sec t-${c.key}`, id: `st-${c.key}`, "data-sec": c.key },
    h("span", { class: "st-knot" }, String(n)),
    h("div", { class: "st-lc" }, h("header", {}, h("span", { class: "st-ic" }, ico(c.icon, 18)), h("h2", {}, c.title), c.tag ? h("span", { class: `st-tag${/sửa tay/.test(c.tag) ? " hand" : ""}` }, c.tag) : null),
      h("div", { class: "st-body" }, c.body)));
}
