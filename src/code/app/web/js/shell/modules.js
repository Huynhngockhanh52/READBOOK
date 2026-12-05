// The modules of the top bar, their ribbon groups and commands (pure data, no DOM).
// A group is a functional area (one page); a command either opens its area, or focuses a region of it (`focus`),
// or does something on the page (`act`: dock | mode | view | pop | toggle | roadMode).
// `admin: true` hides a group or command from class accounts and viewers.
import { areasFor } from "./areas.js";

const cmd = (key, label, icon, opts = {}) => ({ key, label, icon, ...opts });
const group = (name, area, cmds, opts = {}) => ({ name, area, cmds, ...opts });
const watch = (prefix, opts = {}) => group("Theo dõi", "monitor", [
  cmd(`${prefix}q`, "Hàng đợi", "queue", { act: { type: "dock", value: "queue" }, live: true }),
  cmd(`${prefix}log`, opts.logLabel || "Nhật ký", "log", { act: { type: "dock", value: "log" } }),
  cmd(`${prefix}mon`, "Mở rộng", "ext"),
], { admin: true });

export const MODULES = [
  { key: "library", label: "Library", color: "--m-library", home: "lib", groups: [
    group("Xem", "lib", [
      cmd("lview", "Xem sách", "book"),
      cmd("lgrid", "Lưới bìa", "grid", { small: true, act: { type: "view", value: "grid" } }),
      cmd("llist", "Danh sách", "list", { small: true, act: { type: "view", value: "list" } }),
      cmd("lfilter", "Lọc lĩnh vực, đánh dấu", "filter", { small: true, act: { type: "pop", value: "filter" } }),
    ]),
    group("Lộ trình đọc", "road", [
      cmd("lroad", "Lộ trình đọc", "road"),
      cmd("rpath", "Theo nhánh", "tree", { small: true, act: { type: "roadMode", value: "path" } }),
      cmd("rmap", "Bản đồ lĩnh vực", "map", { small: true, act: { type: "roadMode", value: "map" } }),
      cmd("rcustom", "Lộ trình riêng", "list", { small: true, act: { type: "roadMode", value: "custom" } }),
      cmd("lmarked", "Chỉ sách đã đánh dấu", "tag", { small: true, act: { type: "toggle", value: "onlyMarked" }, admin: true }),
    ]),
  ] },
  { key: "admin", label: "Management", color: "--m-admin", home: "over", admin: true, groups: [
    group("Thống kê", "over", [cmd("aover", "Tổng quan", "chart")]),
    group("Sách", "books", [
      cmd("abooks", "Quản lý sách", "book"),
      cmd("ascan", "Quét lại", "scan", { focus: "#tool-scan" }),
      cmd("aingest", "Sách mới", "inbox", { focus: "#tool-ingest" }),
      cmd("asum", "Tóm tắt", "sum", { focus: "#tool-sum" }),
    ]),
    group("Phân loại", "fields", [cmd("afields", "Cây lĩnh vực", "fields", { nw: true })]),
    group("Nội dung", "toc", [cmd("atoc", "Mục lục", "toc", { nw: true })]),
    group("Lộ trình", "paths", [
      cmd("aws", "Không gian lộ trình", "tree"),
      cmd("apath", "Tạo lộ trình học", "spark", { focus: "#tool-path" }),
      cmd("acustom", "Lộ trình riêng", "list", { focus: "#r-ws" }),
    ]),
    watch("a", { logLabel: "Nhật ký chạy" }),
  ] },
  { key: "translate", label: "Translate", color: "--m-translate", home: "list", groups: [
    group("Sách", "list", [cmd("tbooks", "Danh sách sách", "book"), cmd("tadd", "Thêm sách", "plus", { focus: "#tl-add", admin: true })]),
    group("Đọc", "read", [
      cmd("tread", "Đọc bản dịch", "read"),
      cmd("tvi", "Tiếng Việt", "page", { act: { type: "mode", value: "vi" } }),
      cmd("tbi", "Song ngữ", "cols", { act: { type: "mode", value: "bi" } }),
    ]),
    group("Xử lý", "proc", [cmd("trun", "Chạy bước 1–4", "play", { focus: "#tp-run" }), cmd("tsplit", "Chia chương", "split", { focus: "#tp-split" })], { admin: true }),
    watch("t"),
  ] },
  { key: "slide", label: "Slide", color: "--m-slide", home: "list", groups: [
    group("Sách", "list", [cmd("sbooks", "Danh sách sách", "book")]),
    group("Xem", "view", [cmd("sview", "Xem slide", "slide"), cmd("schap", "Chọn chương", "list", { focus: "#sv-toc" }), cmd("sdl", "Tải PPTX / PDF", "down", { focus: "#sv-files" })]),
    group("Xử lý", "proc", [cmd("srun", "Chạy bước 1–5", "play", { focus: "#sp-run" }), cmd("stable", "Bảng chương", "grid", { focus: "#sp-table" })], { admin: true }),
    watch("s"),
  ] },
  { key: "pipeline", label: "Pipeline", color: "--m-pipeline", home: "main", admin: true, groups: [
    group("Chạy", "main", [cmd("pbook", "Chọn sách", "book", { focus: "#r-pbook" }), cmd("prun", "Chạy cả cuốn", "play", { focus: "#r-prun" }), cmd("pprog", "Tiến độ", "chart", { focus: "#r-pprog" })]),
    watch("p"),
  ] },
  { key: "terms", label: "Terminology", color: "--m-terms", home: "notes", admin: true, groups: [
    group("Ghi chép", "notes", [cmd("mnotes", "Sổ tay", "note")]),
    group("Tra cứu", "terms", [cmd("mterms", "Thuật ngữ", "term"), cmd("mstudy", "Trang học", "read", { area: "study", nw: true }), cmd("mmap", "Bản đồ", "map", { area: "map" })]),
    group("Xử lý", "proc", [cmd("mrun", "Chạy bước 1–2", "play", { focus: "#r-mrun" }), cmd("mchg", "Nhật ký thay đổi", "log", { focus: "#r-mchg" })]),
    watch("m", { logLabel: "Nhật ký chạy" }),
  ] },
  { key: "account", label: "Account", color: "--m-account", home: "acc", admin: true, groups: [
    group("Lớp học", "acc", [cmd("uacc", "Tài khoản lớp", "user"), cmd("ugrant", "Cấp chương", "key", { area: "grant" })]),
  ] },
];

export const DESC = {
  lview: "Toàn bộ sách, lưới bìa hoặc danh sách.", lgrid: "Xem sách dạng lưới bìa.", llist: "Xem dạng danh sách, có tóm tắt.",
  lfilter: "Một bộ lọc gộp lĩnh vực, đánh dấu, cấp độ, trạng thái.", lroad: "Lộ trình đọc của từng nhánh, mũi tên đọc trước.",
  rpath: "Mỗi nhánh một lộ trình.", rmap: "Cây lĩnh vực và bìa sách.", rcustom: "Lộ trình tự chọn sách từ nhiều lĩnh vực.", lmarked: "Làm nổi cuốn đã đánh dấu, mờ cuốn khác.",
  aover: "Thống kê thư viện và việc nên làm.", abooks: "Lọc theo chuyên đề, tag; sửa nhanh từng cuốn hoặc nhiều cuốn.", ascan: "Quét lại thư mục sách.",
  aingest: "Đưa file mới trong BOOKS\\adds vào thư viện.", asum: "Viết tóm tắt cho cuốn chưa có.", afields: "Thêm, đổi tên, xoá, sắp xếp lĩnh vực (tối đa 3 cấp).",
  atoc: "Sửa mục lục có phân cấp rồi duyệt.", aws: "Kéo thả sách, tạo cột, nối mũi tên cho lộ trình.", apath: "Nhờ AI dựng lộ trình cho một nhánh.", acustom: "Lộ trình tự chọn sách.",
  tbooks: "Các cuốn đang dịch.", tadd: "Thêm một cuốn để dịch.", tread: "Đọc bản dịch.", tvi: "Chỉ bản tiếng Việt.", tbi: "Bản gốc và bản dịch cạnh nhau.",
  trun: "Dịch theo bước.", tsplit: "Chia sách thành chương.", sbooks: "Các cuốn đã làm slide.", sview: "Xem slide từng chương.", schap: "Chọn chương.",
  sdl: "Tải PowerPoint hoặc PDF.", srun: "Làm slide theo chương.", stable: "Chương nào đã xong bước nào.", pbook: "Chọn cuốn và chương.", prun: "Dịch rồi làm slide cả cuốn.",
  pprog: "Tiến độ từng chương.", mnotes: "Ghi thuật ngữ khi đọc.", mterms: "Tra thuật ngữ có trong cuốn nào.", mstudy: "Trang học của từng thuật ngữ (AI viết).", mmap: "Bản đồ thuật ngữ.", mrun: "Trích Index và gộp.",
  mchg: "Thêm, xoá, sửa thuật ngữ.", uacc: "Tài khoản lớp.", ugrant: "Cấp chương cho tài khoản.",
};
for (const p of "atspm") { DESC[`${p}q`] = "Mở hàng đợi ở đáy màn hình."; DESC[`${p}log`] = "Mở nhật ký chạy ở đáy màn hình."; DESC[`${p}mon`] = "Hàng đợi và nhật ký trên một trang riêng."; }

const OLD = { management: "library", translate: "translate", slide: "slide", pipeline: "pipeline", terminology: "terms", account: "account" };

/** The modules a user sees: the admin all; a class account Library + Translate / Slide (read only); a viewer Library. */
export function modulesFor(user) {
  const admin = user?.kind === "admin";
  const allowed = new Set(areasFor(user).map((a) => OLD[a]).concat("library", admin ? ["admin"] : []));
  return MODULES.filter((m) => allowed.has(m.key) && (admin || !m.admin)).map((m) => admin ? m : {
    ...m, groups: m.groups.filter((g) => !g.admin).map((g) => ({ ...g, cmds: g.cmds.filter((c) => !c.admin) })),
  });
}
