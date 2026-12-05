// The Terminology area (design guide/terminology/step/18_app_terminology.md). Four areas picked on the ribbon: Sổ tay
// (a notebook per book, data/terminology/notes/<stem>.md), Thuật ngữ (every term from the Index and the notebooks),
// Bản đồ (tree / tiers / network) and Xử lý (steps 1-2 through the shared queue, the change log).
import { renderStudy } from "./study.js";
import { showArea } from "../shell/app.js";
import { hero, statChip } from "../shell/hero.js";
import { h, mount } from "../utils.js";
import { termApi } from "./api.js";
import { renderMap } from "./mapview.js";
import { renderNotes } from "./notes.js";
import { renderProcess } from "./process.js";
import { renderTerms } from "./terms.js";

const RENDER = { notes: renderNotes, terms: renderTerms, study: renderStudy, map: renderMap, process: renderProcess };
const AREA = { notes: "notes", terms: "terms", study: "study", map: "map", process: "proc" };
const HEAD = {
  notes: ["note", "Sổ tay", "Ghi thuật ngữ khi đọc: mỗi cuốn một file, chia theo chương của mục lục (bản đã duyệt nếu có)."],
  terms: ["term", "Thuật ngữ", "Tra một thuật ngữ có trong cuốn nào, chương nào, trang nào; lấy từ Index và sổ tay."],
  study: ["read", "Trang học", "Mỗi thuật ngữ một trang: định nghĩa, giải thích, ví dụ, lưu ý, câu hỏi tự kiểm tra và nơi đọc trong sách (AI viết từ đoạn trích ở đúng trang sách)."],
  map: ["map", "Bản đồ", "Cây, tầng và mạng liên kết giữa các thuật ngữ của một chuyên đề."],
  process: ["play", "Xử lý", "Bước 1 trích Index từ file sách, bước 2 gộp thành kho thuật ngữ; nhật ký mọi lần thêm, gộp, xoá."],
};
let stats = null;

/** `want`: notes | terms | map | process (from the ribbon area). */
export function renderTerminology(el, want = "notes") {
  const tab = RENDER[want] ? want : "notes";
  const head = h("div"), body = h("div", { class: "tm-body" });
  const paintHead = () => {
    const [icon, title, lead] = HEAD[tab];
    mount(head, hero({ icon, title, lead, stats: stats ? [
      statChip(stats.terms.toLocaleString("vi"), "thuật ngữ", "term", tab === "terms" ? null : () => goTab("terms")),
      statChip(stats.pages ?? 0, "trang học", "read", tab === "study" ? null : () => goTab("study")),
      statChip(stats.books, "cuốn có thuật ngữ", "book"), statChip(stats.notes, "sổ tay", "note", tab === "notes" ? null : () => goTab("notes")),
      statChip(stats.mentions.toLocaleString("vi"), "lượt nhắc", "list"), statChip(stats.links.toLocaleString("vi"), "liên kết", "map", tab === "map" ? null : () => goTab("map")),
    ] : [] }));
  };
  mount(el, head, body);
  paintHead();
  termApi.stats().then((s) => { stats = s; if (head.isConnected) paintHead(); }).catch(() => {});
  RENDER[tab](body);
}

/** Switch tab through the ribbon; `then` runs after the tab is drawn, e.g. to open one term. */
export function goTab(key, then) {
  showArea("terms", AREA[key] || "notes");
  if (then) then();
}
