// Tab Thuật ngữ: look up every term (from the Index of the books and from the notebooks). Filters: field, source
// (Bạn ghi / Index), status, accent-insensitive search. A row opens its detail: where it sits in the Index (parents),
// its other names ("Tách" one), the books (chapters, pages, "Mở trang"), the links, and "Gộp vào…".
import { go } from "../shell/app.js";
import { showStudy } from "./study.js";
import { h, mount, storage, toast } from "../utils.js";
import { openPage, termApi } from "./api.js";
import { STATUS, linkGroups, mentionGroups } from "./status.js";

let field = storage.get("termField", "");
let source = "";
let status = "";
let query = "";
let rows = [];
let open = null;                                       // key of the term in the detail panel
let timer = null;
let listSeq = 0;                                       // newest list / detail asked for; older answers draw nothing
let itemSeq = 0;

/** Open one term in the detail panel next time the tab is drawn (from the map, the notebook…). */
export function showTerm(key) {
  open = key;
}

export async function renderTerms(el) {
  const list = h("section", { class: "tm-col tm-list" });
  const side = h("aside", { class: "tm-col tm-detail" });
  let fields = [];
  try { fields = await termApi.fields(); } catch (err) { toast(err.message, { error: true }); }
  const fieldSel = h("select", { "aria-label": "Lĩnh vực" }, h("option", { value: "" }, "Mọi lĩnh vực"),
    fields.filter((f) => f.books > 0).map((f) => h("option", { value: f.id, selected: String(f.id) === String(field) },
      `${"  ".repeat(f.depth - 1)}${f.name} (${f.books})`)));
  const srcSel = h("select", { "aria-label": "Nguồn" }, [["", "Mọi nguồn"], ["note", "Bạn ghi"], ["index", "Index"]]
    .map(([v, label]) => h("option", { value: v, selected: v === source }, label)));
  const stSel = h("select", { "aria-label": "Trạng thái" }, h("option", { value: "" }, "Mọi trạng thái"),
    Object.entries(STATUS).map(([k, label]) => h("option", { value: k, selected: k === status }, label)));
  const search = h("input", { type: "search", class: "tm-search", placeholder: "Tìm thuật ngữ (không dấu cũng được)…", value: query });
  const count = h("span", { class: "muted tm-count" });
  const load = async () => {
    const mine = ++listSeq;
    let got = [];
    try {
      got = await termApi.list({ field: field || undefined, source, status, q: query, limit: 1000 });
    } catch (err) {
      toast(err.message, { error: true });
    }
    if (mine !== listSeq) return;                      // a newer search or filter answered first
    rows = got;
    count.textContent = `${rows.length}${rows.length >= 1000 ? "+" : ""} thuật ngữ`;
    paintList(list, side);
  };
  fieldSel.addEventListener("change", () => { field = fieldSel.value; storage.set("termField", field); load(); });
  srcSel.addEventListener("change", () => { source = srcSel.value; load(); });
  stSel.addEventListener("change", () => { status = stSel.value; load(); });
  search.addEventListener("input", () => { query = search.value; clearTimeout(timer); timer = setTimeout(load, 250); });
  mount(el, h("div", { class: "tm-filters" }, search, fieldSel, srcSel, stSel, count), h("div", { class: "tm-terms" }, list, side));
  await load();
  if (open) paintDetail(side, list);
  else mount(side, h("p", { class: "muted tm-empty" }, "Bấm một thuật ngữ để xem nó có trong những cuốn nào, chương nào, trang nào."));
}

function paintList(list, side) {
  if (!rows.length) {
    mount(list, h("p", { class: "muted tm-empty" }, "Chưa có thuật ngữ nào. Ghi vào Sổ tay, hoặc chạy bước 1–2 ở thẻ Xử lý."));
    return;
  }
  mount(list, h("table", { class: "tm-table" },
    h("thead", {}, h("tr", {}, h("th", {}, "Thuật ngữ"), h("th", {}, "Sách"), h("th", {}, "Nguồn"), h("th", {}, "Trạng thái"), h("th", {}, "Nhóm"))),
    h("tbody", {}, rows.map((r) => h("tr", { class: r.key === open ? "on" : "", onClick: () => { open = r.key; paintList(list, side); paintDetail(side, list); } },
      h("td", {}, h("strong", {}, r.name), r.page ? h("span", { class: "tm-haspage", title: "Có trang học" }, "Trang học") : null), h("td", { class: "num" }, String(r.books)),
      h("td", {}, r.sources.map((s) => h("span", { class: `tm-src ${s}` }, s === "note" ? "Bạn ghi" : "Index"))),
      h("td", {}, r.status ? h("span", { class: `tm-status s-${r.status}` }, STATUS[r.status]) : ""),
      h("td", {}, r.category || ""))))));
}

async function paintDetail(side, list) {
  mount(side, h("p", { class: "muted tm-empty" }, "Đang tải…"));
  const mine = ++itemSeq;
  let t;
  try {
    t = await termApi.item(open);
  } catch (err) {
    if (mine === itemSeq) mount(side, h("p", { class: "tm-warn" }, err.message));
    return;
  }
  if (mine !== itemSeq) return;                        // another term was clicked meanwhile
  const groups = mentionGroups(t.mentions);
  const pickTarget = h("input", { type: "search", list: "tm-targets", placeholder: "Gộp vào thuật ngữ…", "aria-label": "Gộp vào" });
  const targets = h("datalist", { id: "tm-targets" }, rows.filter((r) => r.key !== t.key).slice(0, 400).map((r) => h("option", { value: r.name })));
  const doMerge = async () => {
    const target = pickTarget.value.trim();
    if (!target) return;
    if (!confirm(`Gộp "${t.name}" vào "${target}"? Hai tên sẽ là một thuật ngữ.`)) return;
    try { await termApi.merge(t.name, target); toast("Đã gộp"); open = null; redraw(side); }
    catch (err) { toast(err.message, { error: true }); }
  };
  const split = async (alias) => {
    if (!confirm(`Không gộp "${alias}" vào "${t.name}" nữa? Từ giờ hai tên là hai thuật ngữ.`)) return;
    try { await termApi.khongGop(alias, t.name); toast("Đã bỏ gộp"); redraw(side); }
    catch (err) { toast(err.message, { error: true }); }
  };
  mount(side,
    t.path.length ? h("div", { class: "tm-crumb" }, [...t.path, t.name].join(" › ")) : null,
    h("h2", {}, t.name),
    t.page ? h("button", { type: "button", class: "btn small primary tm-study", onClick: () => { showStudy(t.key); go("mstudy"); } }, "Mở trang học") : null,
    h("div", { class: "tm-detail-meta" }, h("span", { class: "chip" }, `${groups.length} cuốn`),
      t.category ? h("span", { class: "tm-cat" }, t.category) : null, h("code", { class: "tm-key" }, t.key)),
    t.aliases.length ? h("div", { class: "tm-aliases" }, h("span", { class: "muted" }, "Tên khác: "),
      t.aliases.map((a) => h("span", { class: "tm-alias" }, a,
        h("button", { type: "button", class: "linkish", title: "Hai tên này là hai thuật ngữ khác nhau", onClick: () => split(a) }, "Không gộp")))) : null,
    h("h3", {}, "Có trong sách"),
    groups.map((g) => h("div", { class: "tm-bookref" },
      h("div", {}, h("strong", {}, g.title),
        h("div", { class: "muted" }, [g.chapters.join(" · "), g.pages ? `tr. ${g.pages}` : ""].filter(Boolean).join(" · ")),
        g.sources.map((s) => h("span", { class: `tm-src ${s}` }, s === "note" ? "Bạn ghi" : "Index"))),
      g.pdf != null || g.label != null ? h("button", { type: "button", class: "btn small",
        onClick: () => openPage(g.book, g.pdf != null ? { pdf: g.pdf } : { label: g.label }) }, "Mở trang") : null)),
    linkGroups(t.links).map(([label, links]) => [h("h3", {}, label), h("div", { class: "tm-links" },
      links.slice(0, 24).map((l) => h("button", { type: "button", class: "tm-link", onClick: () => { open = l.key; paintDetail(side, list); } },
        l.name, l.type === "co" ? h("small", {}, ` ${l.weight} cuốn`) : null)))]),
    h("h3", {}, "Gộp"),
    h("div", { class: "tm-merge" }, pickTarget, targets, h("button", { type: "button", class: "btn small", onClick: doMerge }, "Gộp vào")),
    h("p", { class: "muted tm-hint" }, "Gộp khi hai tên là một khái niệm (RAG = retrieval-augmented generation); “Không gộp” khi app gộp nhầm. ",
      "Ghi vào merges.json, giữ qua mọi lần chạy lại."));
}

function redraw(side) {
  const body = side.closest(".tm-body");
  if (body) renderTerms(body);
}
