// Tab Bản đồ: one field's terms in three views of the same data (/api/terms/graph) —
//   Cây phân tầng  field › cluster › term › sub-term (Index sub-entries), open / close branches; cross links (see also,
//                  same page) only for the hovered / picked term, routed in lanes right of the labels;
//   Tầng học       3 tiers × clusters, arrows "learn first → then" for the picked term;
//   Mạng liên kết  force graph, labels never overlap, "Quanh thuật ngữ" shows one term and two steps around it.
// Clusters in phase A are the field's sub-fields (cụm tạm); tiers come from the API (books, Index depth).
import { fold, h, mount, storage, toast } from "../utils.js";
import { openPage, termApi } from "./api.js";
import { goTab } from "./index.js";
import { COLX, buildTree, clusterAnchors, forceStep, placeLabels, treeLayout } from "./map.js";
import { linkGroups, mentionGroups } from "./status.js";
import { showTerm } from "./terms.js";

const NS = "http://www.w3.org/2000/svg";
const LV = ["Cơ bản", "Cốt lõi", "Nâng cao"];
const VIEWS = [["tree", "Cây phân tầng"], ["layer", "Tầng học"], ["net", "Mạng liên kết"]];
const TYPES = [["see", "Xem thêm"], ["sub", "Mục con"], ["co", "Cùng trang"]];
const NET_MAX = 250;
const HINT = {
  tree: "Bấm cụm hoặc thuật ngữ có +n để mở / đóng nhánh · rê chuột lên thuật ngữ: liên kết chéo (đường đứt)",
  layer: "Rê chuột / bấm một thuật ngữ: mũi tên là “học trước → học sau”, đường đứt là hay đi cùng trang",
  net: "Lăn chuột: phóng to · kéo nền: di chuyển · kéo nút: sắp lại · bấm nút: xem chi tiết",
};

let field = storage.get("termField", "");
let view = storage.get("termMapView", "tree");
let S = null;

function mk(tag, attrs = {}, parent = null) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (parent) parent.appendChild(el);
  return el;
}

const color = (c) => `var(--s${c >= 0 && c < 8 ? c + 1 : 9})`;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export async function renderMap(el) {
  let fields = [];
  try { fields = await termApi.fields(); } catch (err) { toast(err.message, { error: true }); }
  if (!field) {
    const ai = fields.find((f) => f.depth === 1 && f.books > 0);
    field = ai ? String(ai.id) : "";
  }
  const fieldSel = h("select", { "aria-label": "Lĩnh vực" }, fields.filter((f) => f.books > 0).map((f) =>
    h("option", { value: f.id, selected: String(f.id) === String(field) }, `${"  ".repeat(f.depth - 1)}${f.name} (${f.books})`)));
  fieldSel.addEventListener("change", () => { field = fieldSel.value; storage.set("termField", field); renderMap(el); });
  const box = h("div", { class: "tm-mapbox" });
  const side = h("aside", { class: "tm-col tm-mside" });
  const legend = h("div", { class: "tm-legend" });
  const bar = h("div", { class: "tm-mapbar" });
  mount(el, h("div", { class: "tm-mapbar-row" }, bar), legend, h("div", { class: "tm-mapwrap" }, box, side));
  mount(box, h("p", { class: "muted tm-empty" }, "Đang tải bản đồ…"));
  let data;
  try {
    data = await termApi.graph(field || undefined, 1);
  } catch (err) {
    mount(box, h("p", { class: "tm-warn" }, err.message));
    return;
  }
  if (!data.nodes.length) {
    mount(bar, fieldSel);
    mount(box, h("p", { class: "muted tm-empty" }, "Lĩnh vực này chưa có thuật ngữ. Chạy bước 1–2 ở thẻ Xử lý, hoặc ghi vào Sổ tay."));
    mount(side);
    return;
  }
  S = makeState(data, fields.find((f) => String(f.id) === String(field))?.name || "Thư viện");
  S.el = { box, side, legend, bar, fieldSel };
  paintBar();
  paintLegend();
  side0();
  setView(view);
}

function makeState(data, scope) {
  const cidx = new Map(data.clusters.map((c, i) => [c.id, i]));
  const nodes = data.nodes.map((n, i) => ({ ...n, i, c: cidx.has(n.cluster) ? cidx.get(n.cluster) : 8, r: 4 + Math.sqrt(n.books) * 1.9,
    x: 0, y: 0, vx: 0, vy: 0, vis: true, fixed: false }));
  const byKey = new Map(nodes.map((n) => [n.key, n]));
  const edges = data.links.filter((l) => byKey.has(l.a) && byKey.has(l.b))
    .map((l) => ({ s: byKey.get(l.a).i, t: byKey.get(l.b).i, type: l.type, w: l.weight, vis: true }));
  const adj = nodes.map(() => []);
  edges.forEach((e, k) => { adj[e.s].push({ j: e.t, e: k }); adj[e.t].push({ j: e.s, e: k }); });
  const counts = [...nodes.map((n) => n.books)].sort((a, b) => b - a);
  const min = counts.length > NET_MAX ? Math.max(1, counts[NET_MAX]) + 1 : 1;     // net view stays readable
  const tree = buildTree(data.nodes, data.links, data.clusters);
  return { data, scope, nodes, byKey, edges, adj, min, types: new Set(["see", "sub", "co"]), off: new Set(), sel: null, hov: null,
    mode: "all", tree, open: new Set(["root", ...data.clusters.map((c) => `c${c.id}`)]), net: null, maxBooks: counts[0] || 1 };
}

const visN = (n) => n.books >= S.min && !S.off.has(n.c);

function visible() {
  const ego = new Set();
  const sel = S.sel !== null ? S.byKey.get(S.sel) : null;
  if (S.mode === "ego" && sel) {
    ego.add(sel.i);
    for (const { j, e } of S.adj[sel.i]) {
      if (!S.types.has(S.edges[e].type)) continue;
      ego.add(j);
      for (const b of S.adj[j]) if (S.types.has(S.edges[b.e].type) && S.edges[b.e].type !== "co") ego.add(b.j);
    }
  }
  for (const n of S.nodes) n.vis = visN(n) && (S.mode !== "ego" || !sel || ego.has(n.i));
  for (const e of S.edges) e.vis = S.types.has(e.type) && S.nodes[e.s].vis && S.nodes[e.t].vis;
}

function paintBar() {
  const seg = h("div", { class: "seg tm-seg" }, VIEWS.map(([k, label]) =>
    h("button", { type: "button", "aria-pressed": String(k === view), onClick: () => setView(k) }, label)));
  const search = h("input", { type: "search", class: "tm-search", list: "tm-mapnames", placeholder: "Tìm thuật ngữ… (Enter)" });
  const names = h("datalist", { id: "tm-mapnames" }, S.nodes.slice(0, 600).map((n) => h("option", { value: n.name })));
  search.addEventListener("keydown", (ev) => {
    if (ev.key !== "Enter") return;
    const q = fold(search.value.trim());
    const hit = S.nodes.find((n) => fold(n.name) === q) || S.nodes.find((n) => fold(n.name).includes(q));
    if (!hit) { toast("Không thấy thuật ngữ này trên bản đồ"); return; }
    if (!visN(hit)) { S.min = 1; S.off.delete(hit.c); }
    pick(hit.key, true);
  });
  const range = h("input", { type: "range", min: 1, max: Math.max(2, Math.min(40, S.maxBooks)), value: S.min, "aria-label": "Số cuốn tối thiểu" });
  const rv = h("b", {}, String(S.min));
  range.addEventListener("input", () => { S.min = Number(range.value); rv.textContent = String(S.min); refresh(true); });
  const toggles = TYPES.map(([t, label]) => {
    const cb = h("input", { type: "checkbox", checked: S.types.has(t) });
    cb.addEventListener("change", () => { if (cb.checked) S.types.add(t); else S.types.delete(t); refresh(true); });
    return h("label", { class: "tm-tog" }, cb, h("i", { class: `tm-lk ${t}` }), label);
  });
  const extra = view === "net"
    ? [h("div", { class: "seg tm-seg" }, [["all", "Toàn cảnh"], ["ego", "Quanh thuật ngữ"]].map(([m, label]) =>
      h("button", { type: "button", "aria-pressed": String(S.mode === m), onClick: () => {
        S.mode = m;
        if (m === "ego" && S.sel === null) S.sel = S.nodes[0]?.key ?? null;
        paintBar(); refresh(true); setTimeout(() => netFit(true), 600);
      } }, label))),
    h("button", { type: "button", class: "btn small", onClick: () => netFit(true) }, "Vừa màn hình")]
    : view === "tree"
      ? [h("button", { type: "button", class: "btn small", onClick: () => treeAll(true) }, "Mở hết"),
        h("button", { type: "button", class: "btn small", onClick: () => treeAll(false) }, "Thu gọn")]
      : [];
  mount(S.el.bar, seg, S.el.fieldSel, search, names, h("label", { class: "tm-tog" }, "Số cuốn ≥ ", range, rv), toggles, extra);
}

function paintLegend() {
  const count = S.data.clusters.map((_, c) => S.nodes.filter((n) => n.c === c && n.books >= S.min).length);
  mount(S.el.legend, S.data.clusters.map((cl, c) => h("button", { type: "button", class: S.off.has(c) ? "off" : "",
    title: "Bấm để ẩn / hiện cụm", onClick: () => { if (S.off.has(c)) S.off.delete(c); else S.off.add(c); paintLegend(); refresh(true); } },
  h("i", { style: `background:${color(c)}` }), cl.name, h("em", {}, ` ${count[c]}`))),
  h("span", { class: "muted tm-legend-note" }, "Cụm tạm = nhánh con của lĩnh vực (giai đoạn B: AI gom cụm)"));
}

function setView(v) {
  view = v;
  storage.set("termMapView", v);
  paintBar();
  S.hov = null;
  refresh(false);
}

function refresh(reheat) {
  visible();
  paintLegend();
  if (view === "net") drawNet(reheat);
  else if (view === "tree") drawTree();
  else drawLayers();
}

function pick(key, center) {
  S.sel = key;
  side(key);
  if (view === "tree" && key) openPath(key);
  refresh(S.mode === "ego");
  if (center && key) {
    if (view === "tree") scrollTree(key);
    else if (view === "net") netCenter(key);
  }
}

/* ---------------- side panel ---------------- */

function side0() {
  const top = [...S.nodes].sort((a, b) => b.books - a.books).slice(0, 10);
  mount(S.el.side, h("div", { class: "muted small" }, `Bản đồ · ${S.scope}`),
    h("h3", { class: "tm-mside-title" }, `${S.nodes.length} thuật ngữ · ${S.edges.length} liên kết`),
    h("p", { class: "tm-mside-text" }, "Ba cách xem cùng một dữ liệu: Cây phân tầng (cái gì nằm dưới cái gì), Tầng học (học gì trước), ",
      "Mạng liên kết (cái gì hay đi cùng cái gì). Thuật ngữ gộp từ Index của các cuốn và từ sổ tay; màu là cụm."),
    h("h4", {}, "Đường nối"), TYPES.map(([t, label]) => h("div", { class: "tm-key-row" }, h("i", { class: `tm-lk ${t}` }),
      { see: "Xem thêm — Index ghi “see also”", sub: "Mục con — mục con trong Index", co: "Cùng trang — cùng một trang ở ≥ 2 cuốn" }[t] || label)),
    h("h4", {}, "Nhiều cuốn nhắc nhất"),
    top.map((n) => nbRow(n.key, `${n.books} cuốn`)));
}

function nbRow(key, note) {
  const n = S.byKey.get(key);
  if (!n) return null;
  return h("button", { type: "button", class: "tm-nb", onClick: () => pick(key, true) },
    h("i", { style: `background:${color(n.c)}` }), n.name, note ? h("small", {}, note) : null);
}

async function side(key) {
  if (!key) { side0(); return; }
  const n = S.byKey.get(key);
  mount(S.el.side, h("p", { class: "muted" }, "Đang tải…"));
  let t;
  try { t = await termApi.item(key); } catch (err) { mount(S.el.side, h("p", { class: "tm-warn" }, err.message)); return; }
  if (S.sel !== key) return;
  const groups = mentionGroups(t.mentions);
  mount(S.el.side,
    h("div", { class: "tm-crumb" }, [S.scope, n ? S.data.clusters[n.c]?.name : null, ...t.path].filter(Boolean).join(" › ")),
    h("h3", { class: "tm-mside-title" }, t.name),
    h("div", { class: "tm-detail-meta" }, h("span", { class: "chip" }, `${groups.length} cuốn`),
      n ? h("span", { class: "chip" }, `Tầng ${n.level} · ${LV[n.level - 1]}`) : null,
      t.category ? h("span", { class: "tm-cat" }, t.category) : null),
    h("div", { class: "tm-acts tm-acts-left" },
      h("button", { type: "button", class: "btn small primary", onClick: () => { showTerm(key); goTab("terms"); } }, "Xem ở thẻ Thuật ngữ")),
    linkGroups(t.links).map(([label, rows]) => [h("h4", {}, label),
      rows.slice(0, 12).map((l) => nbRow(l.key, l.type === "co" ? `${l.weight} cuốn` : ""))]),
    h("h4", {}, "Có trong sách"),
    groups.slice(0, 8).map((g) => h("div", { class: "tm-bookref" },
      h("div", {}, h("strong", {}, g.title), h("div", { class: "muted" }, [g.chapters[0], g.pages ? `tr. ${g.pages}` : ""].filter(Boolean).join(" · "))),
      g.pdf != null || g.label != null ? h("button", { type: "button", class: "btn small",
        onClick: () => openPage(g.book, g.pdf != null ? { pdf: g.pdf } : { label: g.label }) }, "Đọc") : null)),
    groups.length > 8 ? h("p", { class: "muted small" }, `và ${groups.length - 8} cuốn khác`) : null);
}

/* ---------------- Cây phân tầng ---------------- */

const T_PAD_X = 130;
const T_PAD_Y = 24;

function visId(id) {
  if (id === "root") return true;
  if (id[0] === "c") return !S.off.has(S.data.clusters.findIndex((c) => `c${c.id}` === id));
  const n = S.byKey.get(id.slice(1));
  return Boolean(n) && visN(n);
}

function openPath(key) {
  const n = S.byKey.get(key);
  if (!n) return;
  S.open.add("root");
  S.open.add(`c${n.cluster}`);
  for (let p = S.tree.par[key]; p; p = S.tree.par[p]) S.open.add(`t${p}`);
}

function treeAll(on) {
  S.open = new Set(["root", ...S.data.clusters.map((c) => `c${c.id}`)]);
  if (on) for (const n of S.nodes) if ((S.tree.kids[`t${n.key}`] || []).length) S.open.add(`t${n.key}`);
  drawTree();
}

function parentId(id) {
  if (id[0] === "c") return "root";
  const key = id.slice(1);
  const p = S.tree.par[key];
  return p ? `t${p}` : `c${S.byKey.get(key).cluster}`;
}

function drawTree() {
  const { box } = S.el;
  let tbox = box.querySelector(".tm-tbox");
  if (!tbox) {
    mount(box, tbox = h("div", { class: "tm-tbox" }), h("div", { class: "tm-hint-bar muted small" }, HINT.tree));
  } else box.querySelector(".tm-hint-bar").textContent = HINT.tree;
  const { pos, leaves } = treeLayout(S.tree.kids, S.open, visId);
  const ids = Object.keys(pos);
  const maxX = Math.max(...ids.map((id) => pos[id].x));
  const W = maxX + T_PAD_X + 320;
  const H = Math.max(leaves * 24 + T_PAD_Y * 2, 200);
  const svg = mk("svg", { width: W, height: H, viewBox: `${-T_PAD_X} ${-T_PAD_Y} ${W} ${H}`, role: "img", "aria-label": "Cây phân tầng thuật ngữ" });
  const gl = mk("g", {}, svg);
  mk("g", { class: "tm-cross" }, svg);
  const gn = mk("g", {}, svg);
  S.tpos = pos;
  S.tels = {};
  for (const id of ids) {
    if (id === "root") continue;
    const p = pos[id];
    const q = pos[parentId(id)];
    if (!q) continue;
    const c = id[0] === "c" ? S.data.clusters.findIndex((cl) => `c${cl.id}` === id) : S.byKey.get(id.slice(1)).c;
    const mx = (p.x + q.x) / 2;
    mk("path", { class: "tm-tlink", d: `M${q.x},${q.y} C${mx},${q.y} ${mx},${p.y} ${p.x},${p.y}`, stroke: color(c) }, gl);
  }
  for (const id of ids) {
    const p = pos[id];
    const kind = id === "root" ? "r" : id[0];
    const n = kind === "t" ? S.byKey.get(id.slice(1)) : null;
    const c = kind === "c" ? S.data.clusters.findIndex((cl) => `c${cl.id}` === id) : n ? n.c : -1;
    const hidden = S.open.has(id) ? 0 : (S.tree.kids[id] || []).filter(visId).length;
    const g = mk("g", { class: `tm-tn ${kind}${hidden ? " shut" : ""}${n && n.key === S.sel ? " sel" : ""}`, transform: `translate(${p.x},${p.y})` }, gn);
    if (c >= 0) g.style.setProperty("--tc", color(c));
    const r = kind === "r" ? 8 : kind === "c" ? 7 : 3.5 + Math.sqrt(n.books) * 0.9;
    mk("circle", { r, fill: kind === "r" ? "var(--ink)" : color(c) }, g);
    const left = p.open;
    const t = mk("text", { x: left ? -(r + 6) : r + 6, y: 4.5, "text-anchor": left ? "end" : "start" }, g);
    t.textContent = kind === "r" ? S.scope : kind === "c" ? S.data.clusters[c].name : n.name;
    if (kind === "c") mk("tspan", { class: "more" }, t).textContent = `  ${S.nodes.filter((m) => m.c === c && visN(m)).length}`;
    if (hidden && kind === "t") mk("tspan", { class: "more" }, t).textContent = `  +${hidden}`;
    S.tels[id] = g;
    g.addEventListener("click", () => {
      if ((S.tree.kids[id] || []).some(visId)) { if (S.open.has(id)) S.open.delete(id); else S.open.add(id); }
      if (n) pick(n.key, false); else drawTree();
    });
    if (n) {
      g.addEventListener("mouseenter", () => { S.hov = n.key; drawCross(); });
      g.addEventListener("mouseleave", () => { S.hov = null; drawCross(); });
    }
  }
  tbox.replaceChildren(svg);
  drawCross();
}

function tail(id) {
  const p = S.tpos[id];
  const t = S.tels[id].querySelector("text");
  return p.open ? { x: p.x + 10, y: p.y } : { x: p.x + Number(t.getAttribute("x")) + t.getComputedTextLength() + 6, y: p.y };
}

function drawCross() {
  const g = S.el.box.querySelector(".tm-cross");
  if (!g || !S.tels) return;
  g.replaceChildren();
  Object.values(S.tels).forEach((el) => el.classList.remove("hl"));
  const f = S.hov ?? S.sel;
  const n = f ? S.byKey.get(f) : null;
  if (!n || !S.tpos[`t${f}`]) return;
  let lane = 0;
  for (const { j, e } of S.adj[n.i]) {
    const ed = S.edges[e];
    const m = S.nodes[j];
    const id = `t${m.key}`;
    if (!S.tpos[id] || !S.types.has(ed.type) || (ed.type === "sub" && (S.tree.par[m.key] === n.key || S.tree.par[n.key] === m.key))) continue;
    const A = tail(`t${f}`);
    const B = tail(id);
    const lo = Math.min(A.y, B.y);
    const hi = Math.max(A.y, B.y);
    let gx = Math.max(A.x, B.x);
    for (const k of Object.keys(S.tpos)) if (k[0] === "t" && S.tpos[k].y >= lo - 1 && S.tpos[k].y <= hi + 1) gx = Math.max(gx, tail(k).x);
    const X = gx + 16 + lane * 7;
    const sg = B.y > A.y ? 1 : -1;
    const r = Math.min(8, Math.abs(B.y - A.y) / 2);
    lane += 1;
    mk("path", { class: `tm-tcross ${ed.type}`, d: `M${A.x},${A.y} H${X - r} Q${X},${A.y} ${X},${A.y + sg * r} V${B.y - sg * r} Q${X},${B.y} ${X - r},${B.y} H${B.x}` }, g);
    S.tels[id].classList.add("hl");
  }
}

function scrollTree(key) {
  const p = S.tpos?.[`t${key}`];
  const tbox = S.el.box.querySelector(".tm-tbox");
  if (p && tbox) tbox.scrollTo({ top: p.y + T_PAD_Y - tbox.clientHeight / 2, left: Math.max(0, p.x - 200), behavior: "smooth" });
}

/* ---------------- Tầng học ---------------- */

function drawLayers() {
  const cols = S.data.clusters.map((_, c) => c).filter((c) => !S.off.has(c));
  const grid = h("div", { class: "tm-lgrid", style: `grid-template-columns:118px repeat(${cols.length}, minmax(130px, 1fr))` },
    h("div", { class: "tm-lhead" }), cols.map((c) => h("div", { class: "tm-lhead" }, h("i", { style: `background:${color(c)}` }), S.data.clusters[c].name)));
  [1, 2, 3].forEach((L) => {
    const total = S.nodes.filter((n) => n.level === L && visN(n)).length;
    grid.append(h("div", { class: "tm-lrow" }, h("b", {}, `Tầng ${L}`), h("span", {}, LV[L - 1]), h("em", {}, `${total} thuật ngữ`)));
    for (const c of cols) {
      const ns = S.nodes.filter((n) => n.c === c && n.level === L && visN(n)).sort((a, b) => b.books - a.books);
      grid.append(h("div", { class: `tm-lcell t${L}` }, ns.map((n) => {
        const pill = h("button", { type: "button", class: `tm-pill${n.key === S.sel ? " sel" : ""}`, dataset: { key: n.key },
          style: `--pc:${color(c)}`, onClick: () => pick(n.key, false) }, h("i"), h("span", {}, n.name), h("small", {}, String(n.books)));
        pill.addEventListener("mouseenter", () => { S.hov = n.key; layerLinks(); });
        pill.addEventListener("mouseleave", () => { S.hov = null; layerLinks(); });
        return pill;
      })));
    }
  });
  const over = mk("svg", { class: "tm-lover" });
  over.innerHTML = '<defs><marker id="tm-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z"/></marker></defs><g></g>';
  const lbox = h("div", { class: "tm-lbox" }, grid, over);
  mount(S.el.box, lbox);
  layerLinks();
}

function layerLinks() {
  const lbox = S.el.box.querySelector(".tm-lbox");
  if (!lbox) return;
  const grid = lbox.querySelector(".tm-lgrid");
  const over = lbox.querySelector(".tm-lover");
  const g = over.querySelector("g");
  g.replaceChildren();
  const pills = [...grid.querySelectorAll(".tm-pill")];
  pills.forEach((p) => p.classList.remove("rel", "dim", "focus"));
  const f = S.hov ?? S.sel;
  const pf = f ? grid.querySelector(`.tm-pill[data-key="${CSS.escape(f)}"]`) : null;
  const n = f ? S.byKey.get(f) : null;
  if (!pf || !n) return;
  const rel = new Map();
  for (const { j, e } of S.adj[n.i]) if (S.types.has(S.edges[e].type)) rel.set(S.nodes[j].key, S.edges[e]);
  pills.forEach((p) => {
    const k = p.dataset.key;
    p.classList.toggle("focus", k === f);
    p.classList.toggle("rel", rel.has(k));
    p.classList.toggle("dim", k !== f && !rel.has(k));
  });
  over.setAttribute("width", grid.scrollWidth);
  over.setAttribute("height", grid.scrollHeight);
  const br = grid.getBoundingClientRect();
  const rect = (el) => { const r = el.getBoundingClientRect(); return { l: r.left - br.left, t: r.top - br.top, w: r.width, h: r.height }; };
  for (const [k, ed] of rel) {
    const pj = grid.querySelector(`.tm-pill[data-key="${CSS.escape(k)}"]`);
    if (!pj) continue;
    let A = rect(pf);
    let B = rect(pj);
    const m = S.byKey.get(k);
    const arrow = ed.type === "sub" || m.level !== n.level;
    if (arrow && m.level < n.level) [A, B] = [B, A];
    let d;
    if (Math.abs(A.t - B.t) > A.h) {
      const down = B.t > A.t;
      const y1 = down ? A.t + A.h : A.t;
      const y2 = down ? B.t : B.t + B.h;
      const x1 = A.l + A.w / 2;
      const x2 = B.l + B.w / 2;
      const my = (y1 + y2) / 2;
      d = `M${x1},${y1} C${x1},${my} ${x2},${my} ${x2},${y2}`;
    } else {
      const right = B.l > A.l;
      const x1 = right ? A.l + A.w : A.l;
      const x2 = right ? B.l : B.l + B.w;
      const y1 = A.t + A.h / 2;
      const y2 = B.t + B.h / 2;
      const mx = (x1 + x2) / 2;
      d = `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`;
    }
    const path = mk("path", { class: `tm-lline ${ed.type}`, d }, g);
    if (arrow) path.setAttribute("marker-end", "url(#tm-arrow)");
  }
}

/* ---------------- Mạng liên kết ---------------- */

function drawNet(reheat) {
  const { box } = S.el;
  if (!S.net || !box.contains(S.net.svg)) buildNet();
  else if (reheat) { S.net.alpha = Math.max(S.net.alpha, 0.3); run(); }
  paintNet();
}

function buildNet() {
  const { box } = S.el;
  const svg = mk("svg", { class: "tm-net", role: "img", "aria-label": "Mạng liên kết thuật ngữ" });
  const tip = h("div", { class: "tm-tip", hidden: true });
  mount(box, svg, tip, h("div", { class: "tm-hint-bar muted small" }, HINT.net));
  const W = box.clientWidth || 900;
  const H = box.clientHeight || 600;
  const shown = S.nodes.filter(visN).length;
  const anchors = clusterAnchors(S.data.clusters.length + 1, W, H, clamp(Math.sqrt(shown / 120), 0.35, 1));
  let seed = 11;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (const n of S.nodes) { const a = anchors[n.c] || anchors[0]; n.x = a.x + (rnd() - 0.5) * 120; n.y = a.y + (rnd() - 0.5) * 120; n.vx = 0; n.vy = 0; }
  const vg = mk("g", {}, svg);
  const gl = mk("g", {}, vg);
  const ge = mk("g", {}, vg);
  const gn = mk("g", {}, vg);
  const labels = S.data.clusters.map((c) => { const t = mk("text", { class: "tm-clabel" }, gl); t.textContent = c.name; return t; });
  for (const e of S.edges) {
    e.el = mk("line", { class: `tm-edge ${e.type}` }, ge);
    e.el.style.strokeWidth = e.type === "see" ? 1.8 : e.type === "sub" ? 1.3 : 0.8 + Math.min(e.w || 0, 12) * 0.12;
    e.el.style.opacity = e.type === "co" ? 0.45 : 0.75;
  }
  for (const n of S.nodes) {
    n.el = mk("g", { class: `tm-node${n.books >= 14 ? " big" : ""}`, "data-i": n.i }, gn);
    mk("circle", { r: n.r, fill: color(n.c) }, n.el);
    n.label = mk("text", {}, n.el);
    n.label.textContent = n.name;
  }
  S.net = { svg, vg, tip, W, H, anchors, labels, view: { k: 1, x: 0, y: 0 }, alpha: 1, running: false };
  visible();
  const state = { nodes: S.nodes, edges: S.edges, anchors, alpha: 1 };
  for (let i = 0; i < 300; i += 1) { state.alpha = S.net.alpha; forceStep(state); S.net.alpha *= 0.985; }
  wireNet();
  netFit(false);
}

function run() {
  if (S.net.running) return;
  S.net.running = true;
  const state = { nodes: S.nodes, edges: S.edges, anchors: S.net.anchors, alpha: S.net.alpha };
  const step = () => {
    if (!S.net || !S.net.svg.isConnected) { if (S.net) S.net.running = false; return; }
    state.alpha = S.net.alpha;
    forceStep(state); forceStep(state);
    S.net.alpha *= 0.97;
    paintNet();
    if (S.net.alpha > 0.03) requestAnimationFrame(step);
    else S.net.running = false;
  };
  requestAnimationFrame(step);
}

function focusSet() {
  const f = S.hov ?? S.sel;
  const n = f ? S.byKey.get(f) : null;
  if (!n) return null;
  const s = new Set([n.i]);
  for (const { j, e } of S.adj[n.i]) if (S.edges[e].vis) s.add(j);
  return { s, i: n.i };
}

function paintNet() {
  if (!S.net) return;
  const fs = focusSet();
  for (const e of S.edges) {
    const A = S.nodes[e.s];
    const B = S.nodes[e.t];
    e.el.style.display = e.vis ? "" : "none";
    e.el.setAttribute("x1", A.x); e.el.setAttribute("y1", A.y); e.el.setAttribute("x2", B.x); e.el.setAttribute("y2", B.y);
    e.el.classList.toggle("dim", Boolean(fs) && e.s !== fs.i && e.t !== fs.i);
  }
  for (const n of S.nodes) {
    n.el.style.display = n.vis ? "" : "none";
    n.el.setAttribute("transform", `translate(${n.x.toFixed(1)},${n.y.toFixed(1)})`);
    n.el.classList.toggle("dim", Boolean(fs) && !fs.s.has(n.i));
    n.el.classList.toggle("sel", n.key === S.sel);
  }
  const boxes = [];
  S.net.labels.forEach((t, c) => {
    const ns = S.nodes.filter((n) => n.vis && n.c === c);
    if (!ns.length || fs) { t.style.display = "none"; return; }
    const cx = ns.reduce((a, n) => a + n.x, 0) / ns.length;
    const top = Math.min(...ns.map((n) => n.y - n.r));
    t.style.display = "";
    t.setAttribute("x", cx); t.setAttribute("y", top - 14);
    boxes.push({ x: cx - t.textContent.length * 4.4, y: top - 30, w: t.textContent.length * 8.8, h: 20 });
  });
  const k = Math.max(S.net.view.k, 0.6);
  const s = 1 / k;
  const prio = (n) => (n.key === S.sel || n.key === S.hov ? 1e4 : 0) + (fs && fs.s.has(n.i) ? 1e3 : 0) + n.books;
  const items = S.nodes.filter((n) => n.vis && (!fs || fs.s.has(n.i))).sort((a, b) => prio(b) - prio(a))
    .map((n) => ({ id: n.i, x: n.x, y: n.y, r: n.r, s, w: n.name.length * (n.books >= 14 ? 7.1 : 6.5) * s, h: 13 * s }));
  const spots = placeLabels(items, boxes);
  for (const n of S.nodes) {
    const sp = spots.get(n.i);
    n.label.style.display = sp ? "" : "none";
    if (!sp) continue;
    n.label.style.fontSize = `${(n.books >= 14 ? 12.5 : 11.5) * s}px`;
    n.label.style.strokeWidth = `${3.5 * s}px`;
    n.label.setAttribute("text-anchor", sp.anchor);
    n.label.setAttribute("x", sp.dx);
    n.label.setAttribute("y", sp.dy);
  }
}

function applyView() {
  const v = S.net.view;
  S.net.vg.setAttribute("transform", `translate(${v.x},${v.y}) scale(${v.k})`);
}

function animateView(to) {
  const from = { ...S.net.view };
  const t0 = performance.now();
  const step = (t) => {
    if (!S.net) return;
    const p = Math.min(1, (t - t0) / 320);
    const e = 1 - (1 - p) ** 3;
    S.net.view = { k: from.k + (to.k - from.k) * e, x: from.x + (to.x - from.x) * e, y: from.y + (to.y - from.y) * e };
    applyView(); paintNet();
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

function netFit(anim) {
  if (!S.net) return;
  const ns = S.nodes.filter((n) => n.vis);
  if (!ns.length) return;
  const x0 = Math.min(...ns.map((n) => n.x - n.r)) - 30;
  const x1 = Math.max(...ns.map((n) => n.x + n.r)) + 110;
  const y0 = Math.min(...ns.map((n) => n.y - n.r)) - 40;
  const y1 = Math.max(...ns.map((n) => n.y + n.r)) + 30;
  const W = S.net.svg.clientWidth || S.net.W;
  const H = S.net.svg.clientHeight || S.net.H;
  const k = clamp(Math.min(W / (x1 - x0), H / (y1 - y0)), 0.3, 1.8);
  const to = { k, x: W / 2 - ((x0 + x1) / 2) * k, y: H / 2 - ((y0 + y1) / 2) * k };
  if (anim) animateView(to);
  else { S.net.view = to; applyView(); paintNet(); }
}

function netCenter(key) {
  const n = S.byKey.get(key);
  if (!n || !S.net) return;
  const k = Math.max(S.net.view.k, 1.25);
  const W = S.net.svg.clientWidth || S.net.W;
  const H = S.net.svg.clientHeight || S.net.H;
  animateView({ k, x: W / 2 - 70 - n.x * k, y: H / 2 - n.y * k });
}

function wireNet() {
  const { svg, tip } = S.net;
  let drag = null;
  const world = (ev) => { const r = svg.getBoundingClientRect(); return { x: (ev.clientX - r.left - S.net.view.x) / S.net.view.k, y: (ev.clientY - r.top - S.net.view.y) / S.net.view.k }; };
  svg.addEventListener("pointerdown", (ev) => {
    const g = ev.target.closest(".tm-node");
    svg.setPointerCapture(ev.pointerId);
    if (g) { const n = S.nodes[Number(g.dataset.i)]; n.fixed = true; drag = { kind: "node", n, sx: ev.clientX, sy: ev.clientY, moved: false }; }
    else { drag = { kind: "pan", sx: ev.clientX, sy: ev.clientY, ox: S.net.view.x, oy: S.net.view.y, moved: false }; svg.classList.add("panning"); }
  });
  svg.addEventListener("pointermove", (ev) => {
    if (drag) {
      const dx = ev.clientX - drag.sx;
      const dy = ev.clientY - drag.sy;
      if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
      if (drag.kind === "pan") { S.net.view.x = drag.ox + dx; S.net.view.y = drag.oy + dy; applyView(); }
      else if (drag.moved) { const p = world(ev); drag.n.x = p.x; drag.n.y = p.y; S.net.alpha = Math.max(S.net.alpha, 0.2); run(); paintNet(); }
      tip.hidden = true;
      return;
    }
    const g = ev.target.closest(".tm-node");
    const key = g ? S.nodes[Number(g.dataset.i)].key : null;
    if (key !== S.hov) { S.hov = key; paintNet(); }
    if (!key) { tip.hidden = true; return; }
    const n = S.byKey.get(key);
    const r = S.el.box.getBoundingClientRect();
    mount(tip, h("b", {}, n.name), h("span", {}, `${n.books} cuốn · ${S.data.clusters[n.c]?.name || "Khác"} · tầng ${n.level}`));
    tip.style.left = `${Math.min(ev.clientX - r.left + 14, r.width - 290)}px`;
    tip.style.top = `${ev.clientY - r.top + 14}px`;
    tip.hidden = false;
  });
  svg.addEventListener("pointerleave", () => { if (!drag) { S.hov = null; tip.hidden = true; paintNet(); } });
  svg.addEventListener("pointerup", () => {
    if (drag) {
      if (drag.kind === "node") { drag.n.fixed = false; if (!drag.moved) pick(drag.n.key, false); }
      else if (!drag.moved) { S.sel = null; side0(); refresh(S.mode === "ego"); }
    }
    drag = null;
    svg.classList.remove("panning");
  });
  svg.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    const r = svg.getBoundingClientRect();
    const px = ev.clientX - r.left;
    const py = ev.clientY - r.top;
    const v = S.net.view;
    const k2 = clamp(v.k * Math.exp(-ev.deltaY * 0.0015), 0.3, 3.5);
    S.net.view = { k: k2, x: px - ((px - v.x) * k2) / v.k, y: py - ((py - v.y) * k2) / v.k };
    applyView(); paintNet();
  }, { passive: false });
}

export const TREE_COLUMNS = COLX;
