// Management › Thống kê › Tổng quan: four number cards, books by field (bar → list → book window), years, levels,
// what to do next, the books added last. Numbers from /api/library (admin/stats.js) and the TOC states (tocApi).
import { fieldStyle } from "../fieldStyle.js";
import { LEVEL_LABELS, setState, shownRoots, state, tree } from "../store.js";
import { columns, hbars, legend, segbar } from "../parts/charts.js";
import { openDrawer } from "../parts/drawer.js";
import { go } from "../shell/app.js";
import { hero, statChip } from "../shell/hero.js";
import { ico } from "../shell/icons.js";
import { h, mount } from "../utils.js";
import { ui } from "./shared.js";
import { libraryStats } from "./stats.js";
import { loadTocStates, tocStates } from "./tocApi.js";

const LEVEL_COLORS = { co_ban: "var(--lv-co_ban)", trung_cap: "var(--lv-trung_cap)", nang_cao: "var(--lv-nang_cao)", none: "var(--gray)" };
let more = false;

const kpi = (label, value, unit, body, todo = false) => h("div", { class: `pt-card ov-kpi${todo ? " todo" : ""}` },
  h("div", { class: "ov-lab" }, label), h("div", { class: "ov-val" }, String(value), unit ? h("small", {}, unit) : null), body);

export function renderOverview(el) {
  if (!el) return;
  const states = tocStates();
  if (!states) loadTocStates().then(() => { if (ui.area === "over") renderOverview(el); });
  const s = libraryStats(state.books, states);
  const roots = shownRoots().map((r) => ({ f: r, n: tree.total.get(r.id) || 0 })).sort((a, b) => b.n - a.n);
  const open = (f) => openDrawer({ title: f.name, sub: `${tree.total.get(f.id) || 0} cuốn`, color: fieldStyle(f).color,
    books: state.books.filter((b) => b.fieldSet.has(f.id)).slice(0, 200),
    footer: [h("button", { type: "button", class: "btn primary", onClick: () => { setState({ selectedField: f.id, group: null }); go("lview"); } }, "Mở trong Thư viện")] });
  const bars = (list) => hbars(list.map(({ f, n }) => ({ label: f.name, n, color: fieldStyle(f).color, onClick: () => open(f) })), roots[0]?.n || 1);
  const fmt = [{ label: "Chỉ PDF", n: s.formats.pdf, color: "var(--s1)" }, { label: "Chỉ EPUB", n: s.formats.epub, color: "var(--s2)" }, { label: "Có cả PDF và EPUB", n: s.formats.both, color: "var(--s3)" }];
  const pub = [{ label: "Đã xuất bản", n: s.pub.pub, color: "var(--gray)", dark: true }, { label: "Bản nháp", n: s.pub.draft, color: "var(--reading)" }, { label: "Bài báo", n: s.pub.paper, color: "var(--s1)" }];
  const lv = ["co_ban", "trung_cap", "nang_cao", "none"].filter((k) => s.levels[k]).map((k) => ({ label: k === "none" ? "Chưa phân cấp" : LEVEL_LABELS[k], n: s.levels[k], color: LEVEL_COLORS[k], dark: k === "none" }));
  const toc = s.toc ? [{ label: "Đã duyệt", n: s.toc.approved, color: "var(--done)" }, { label: "Nháp", n: s.toc.draft, color: "var(--warn)" }, { label: "Chưa xem", n: s.toc.new, color: "var(--gray)", dark: true }, { label: "Nghi lỗi", n: s.toc.bad, color: "var(--reading)" }] : null;
  const adds = ui.overview?.adds || [];
  const recent = [...state.books].sort((a, b) => String(b.added_at).localeCompare(String(a.added_at))).slice(0, 5);
  const todo = [
    s.toc?.bad ? [ico("toc", 20), `Duyệt mục lục: ${s.toc.bad} cuốn nghi lỗi`, "Sổ tay thuật ngữ và bước trích Index lấy chương từ mục lục đã duyệt.", "Mở Mục lục", () => go("atoc"), "var(--reading)"] : null,
    adds.length ? [ico("inbox", 20), `${adds.length} file mới trong BOOKS\\adds`, "Xử lý để đưa vào thư viện.", "Xử lý", () => go("aingest"), "var(--m-admin)"] : null,
    s.total - s.summarized ? [ico("sum", 20), `${s.total - s.summarized} cuốn chưa có tóm tắt`, "Chạy Viết tóm tắt ở Management › Sách.", "Mở", () => go("asum"), "var(--s1)"] : null,
    s.pub.draft ? [ico("tag", 20), `${s.pub.draft} bản nháp (chưa xuất bản)`, "Kiểm tra tình trạng phát hành ở cửa sổ chi tiết sách.", "Quản lý sách", () => go("abooks"), "var(--warn)"] : null,
  ].filter(Boolean);
  mount(el,
    hero({ icon: "chart", title: "Tổng quan thư viện", lead: "Số sách, định dạng, tình trạng phát hành, mục lục và cấp độ. Bấm một thanh để xem đúng nhóm sách đó, bấm một cuốn để mở cửa sổ chi tiết.",
      stats: [statChip(s.total, "cuốn sách", "book", () => go("abooks")), statChip(roots.length, "lĩnh vực", "fields", () => go("afields")), statChip(state.fields.length - roots.length, "nhánh con", "tree", () => go("afields")),
        statChip(s.pub.draft, "bản nháp", "pen", () => go("abooks")), s.toc ? statChip(s.toc.bad, "mục lục nghi lỗi", "warn", () => go("atoc")) : null].filter(Boolean),
      actions: [h("button", { type: "button", class: "btn", onClick: () => go("ascan") }, ico("scan", 16), " Quét lại")] }),
    h("div", { class: "ov-kpis" },
      kpi("Sách trong thư viện", s.total, "cuốn", [segbar(fmt, { thin: true }), legend(fmt)]),
      kpi("Tóm tắt và cấp độ", Math.round((s.summarized / (s.total || 1)) * 100), "%", [h("div", { class: "ov-meter" }, h("span", { style: `width:${(s.summarized / (s.total || 1)) * 100}%` })),
        h("p", { class: "muted" }, h("b", {}, `${s.summarized} / ${s.total}`), " cuốn có tóm tắt, ", h("b", {}, String(s.leveled)), " có cấp độ, ", h("b", {}, String(s.edited)), " bạn đã sửa tay.")]),
      kpi("Mục lục", s.toc ? s.toc.approved : "—", s.toc ? `/ ${s.total} đã duyệt` : "", toc ? [segbar(toc), h("button", { type: "button", class: "btn small primary", onClick: () => go("atoc") }, ico("toc", 15), " Sửa mục lục")] : h("p", { class: "muted" }, "Đang đọc trạng thái mục lục…"), !!s.toc?.bad),
      kpi("Phát hành", s.pub.draft, "bản nháp", [segbar(pub), legend(pub)])),
    h("div", { class: "ov-charts" },
      h("section", { class: "pt-card" }, h("div", { class: "pt-card-h" }, h("b", {}, "Sách theo lĩnh vực"), h("span", { class: "muted" }, "Một cuốn có thể thuộc nhiều lĩnh vực"), h("span", { class: "rb-grow" }),
        h("button", { type: "button", class: "btn ghost small", onClick: () => go("afields") }, "Sửa cây lĩnh vực")),
        h("div", { class: "ov-hbars" }, bars(roots.slice(0, 12)), roots.length > 12 ? h("div", { class: `ov-more${more ? " op" : ""}` }, h("div", {}, bars(roots.slice(12)))) : null,
          roots.length > 12 ? h("button", { type: "button", class: "btn ghost small", onClick: (e) => { more = !more; e.target.closest(".ov-hbars").querySelector(".ov-more").classList.toggle("op", more); e.target.textContent = more ? "Thu gọn" : `Xem thêm ${roots.length - 12} lĩnh vực`; } }, more ? "Thu gọn" : `Xem thêm ${roots.length - 12} lĩnh vực`) : null)),
      h("div", { class: "ov-stack" },
        h("section", { class: "pt-card" }, h("div", { class: "pt-card-h" }, h("b", {}, "Năm xuất bản"), h("span", { class: "muted" }, "Năm in trong tên sách")), h("div", { class: "ov-cols" }, columns(s.years))),
        h("section", { class: "pt-card" }, h("div", { class: "pt-card-h" }, h("b", {}, "Cấp độ"), h("span", { class: "muted" }, "Do AI xếp, bạn sửa được")), h("div", { class: "ov-pad" }, segbar(lv), legend(lv))))),
    h("div", { class: "ov-charts" },
      h("section", { class: "pt-card" }, h("div", { class: "pt-card-h" }, h("b", {}, "Việc nên làm")),
        h("div", { class: "ov-pad" }, todo.length ? todo.map(([icon, title, sub, btn, fn, color]) => h("div", { class: "ov-todo", style: `--c:${color}` }, h("span", { class: "ov-ti" }, icon), h("span", {}, h("b", {}, title), h("small", {}, sub)), h("button", { type: "button", class: "btn small", onClick: fn }, btn)))
          : h("p", { class: "muted" }, "Không còn việc gì: mọi cuốn đã có tóm tắt, mục lục đã duyệt."))),
      h("section", { class: "pt-card" }, h("div", { class: "pt-card-h" }, h("b", {}, "Mới thêm vào"), h("span", { class: "muted" }, "Bấm để mở cửa sổ sách")),
        h("div", { class: "ov-pad" }, recent.map((b) => h("button", { type: "button", class: "pt-bl", onClick: () => setState({ openBookId: b.id }) },
          b.cover ? h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy" }) : h("span", { class: "pt-bl-ph" }), h("span", {}, h("b", {}, b.title), h("small", {}, `${b.year || ""} · thêm ${String(b.added_at).slice(0, 10)}`))))))));
}
