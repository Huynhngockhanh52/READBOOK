// The book window (a native <dialog>): cover and actions on the left, what the book teaches on the right,
// then book facts (year, pages, formats) and the table of contents. Viewers only read; the admin also acts.
import { openToc } from "../admin/toc.js";
import { pubBlock } from "./pubBlock.js";
import { api } from "../api.js";
import { fieldStyle } from "../fieldStyle.js";
import { bookById, fieldTrail, isAdmin, LEVEL_LABELS, replaceBook, setState, state, STATUS_LABELS } from "../store.js";
import { formatSize, h, icon, ICONS, mount, toast } from "../utils.js";
import { MARK_KEYS, MARKS, markIcon } from "../marks.js";
import { fieldPicker } from "./fieldPicker.js";
import { go, showArea } from "../shell/app.js";
import { sourceSelect } from "./bookManager.js";
import { coverEl } from "./results.js";
import { buildTree, tocCounts, tocTree } from "./tocTree.js";
import { tapi } from "../translate/api.js";
import { openTranslateBook } from "../translate/index.js";

let dialog, editing = false, showAllToc = false;
const tocCache = new Map();        // book id -> table of contents (fetched when the window opens)
const tocApproved = new Set();     // books whose table of contents is the approved one (Management › Mục lục)

export function initDetail(dialogEl) {
  dialog = dialogEl;
  // Esc, the close button and a click on the dimmed backdrop all end in the dialog's "close" event
  dialog.addEventListener("close", () => { if (state.openBookId != null) setState({ openBookId: null }); });
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
}

export function forgetToc(bookId) { tocCache.delete(bookId); }

async function loadToc(book) {
  if (tocCache.has(book.id)) return;
  tocCache.set(book.id, null);                       // loading
  try {
    const full = await api.getBook(book.id);
    tocCache.set(book.id, full.toc || []);
    if (full.toc_approved) tocApproved.add(book.id); else tocApproved.delete(book.id);
  } catch {
    tocCache.set(book.id, []);
  }
  if (state.openBookId === book.id) renderDetail(state);
}

export function renderDetail(_, patch = {}) {
  const book = state.openBookId != null ? bookById(state.openBookId) : null;
  if (!book) {
    editing = false;
    if (dialog.open) dialog.close();
    return;
  }
  if ("openBookId" in patch) { editing = false; showAllToc = false; }
  loadToc(book);
  dialog.style.setProperty("--accent", fieldStyle(book.top).color);
  mount(dialog, h("div", { class: "dlg" },
    h("button", { class: "icon-btn dlg-close", "aria-label": "Đóng", onClick: () => dialog.close() }, icon(ICONS.close, 18)),
    editing && isAdmin() ? editView(book) : readView(book)));
  if (!dialog.open) {
    dialog.showModal();
    dialog.scrollTop = 0;
  }
}

// ---------- read view ----------

function readView(book) {
  const admin = isAdmin();
  return h("div", { class: "dlg-grid" },
    h("aside", { class: "dlg-side" },
      coverEl(book, "cover big"),
      admin
        ? h("div", { class: "open-btns" }, book.files.map((f, i) => h("button", {
            class: `btn${i === 0 ? " primary" : ""}`, onClick: () => openFile(book, f.format),
          }, icon(ICONS.open, 15), `Mở ${f.format.toUpperCase()}`)))
        : h("p", { class: "viewer-note" }, "Tài khoản xem chỉ đọc được giới thiệu sách, không mở được file."),
      admin ? sideBlock("Bản dịch", translateBlock(book)) : null,
      admin ? sideBlock("Trạng thái", h("div", { class: "seg status-seg", role: "group", "aria-label": "Trạng thái đọc" },
        Object.entries(STATUS_LABELS).map(([value, label]) => h("button", {
          "data-status": value, "aria-pressed": String(book.status === value),
          onClick: () => save(book, { status: value }, `Đã đánh dấu “${label}”`),
        }, label)))) : null,
      admin ? sideBlock("Đánh dấu", h("div", { class: "mark-toggles", role: "group", "aria-label": "Đánh dấu" },
        MARK_KEYS.map((k) => {
          const on = (book.marks || []).includes(k);
          const next = on ? book.marks.filter((m) => m !== k) : [...(book.marks || []), k];
          return h("button", {
            type: "button", class: "mark-tg", "aria-pressed": String(on), "data-key": `mark-${k}`, style: `--mk:${MARKS[k].color}`,
            onClick: () => save(book, { marks: next }, on ? `Đã bỏ “${MARKS[k].label}”` : `Đã đánh dấu “${MARKS[k].label}”`),
          }, markIcon(k, 15), MARKS[k].label);
        }))) : null,
      admin ? sideBlock("Phát hành", pubBlock(book, (changes, message) => save(book, changes, message))) : null,
      admin ? sideBlock("Nguồn thông tin", sourceSelect(book)) : null,
    ),
    h("div", { class: "dlg-main" },
      h("p", { class: "eyebrow" }, h("span", { class: "dot", "aria-hidden": "true" }), h("span", { class: "code" }, fieldStyle(book.top).code),
        book.level ? h("span", { class: `lvl ${book.level}` }, LEVEL_LABELS[book.level]) : null,
        book.marker ? h("span", { class: "badge mark" }, book.marker) : null),
      h("h2", { id: "book-title" }, book.title),
      fieldsBlock(book),
      book.tags.length ? h("div", { class: "tag-row" }, book.tags.map((t) =>
        h("button", { class: "tag", onClick: () => { setState({ tag: t }); dialog.close(); go("lview"); } }, `#${t}`))) : null,
      section("Sách nói về", book.summary
        ? h("p", { class: "reading" }, book.summary)
        : h("p", { class: "hint" }, admin ? "Chưa có tóm tắt. Chạy python -m app summarize, hoặc bấm “Sửa thông tin” để tự viết."
                                          : "Sách này chưa có tóm tắt.")),
      book.learn ? section("Đọc xong, bạn sẽ học được", learnBlock(book.learn)) : null,
      factsBlock(book),
      tocBlock(book),
      admin ? section("Ghi chú của bạn", noteBlock(book)) : null,
      admin ? h("div", { class: "dlg-foot" },
        h("button", { class: "btn", onClick: () => { editing = true; renderDetail(state); } }, icon(ICONS.edit, 15), "Sửa thông tin")) : null,
    ),
  );
}

// ---------- "Dịch cuốn này" / "Mở bản dịch": jump to the Translate area ----------
let translated = null;          // Promise<Map<stem, {year, title}>> of the books that have a translate folder

function translatedBooks() {
  translated ??= tapi.books()
    .then((list) => new Map(list.filter((b) => b.stem).map((b) => [b.stem, b])))
    .catch(() => { translated = null; return new Map(); });
  return translated;
}

function goTranslate(year, title, tab) {
  openTranslateBook(year, title, tab);
  setState({ openBookId: null });
  showArea("translate", tab === "process" ? "proc" : "read");
}

function translateBlock(book) {
  const box = h("div", { class: "open-btns" });
  const create = async (format) => {
    try {
      const d = await tapi.create(book.stem, format);
      translated = null;
      goTranslate(d.year, d.title, "process");
    } catch (err) {
      toast(err.message, { error: true });
    }
  };
  const formats = ["pdf", "epub"].filter((f) => book.files.some((x) => x.format === f));
  mount(box, formats.map((f) => h("button", { type: "button", class: "btn small", onClick: () => create(f) },
    formats.length > 1 ? `Dịch cuốn này (${f.toUpperCase()})` : "Dịch cuốn này")));
  translatedBooks().then((map) => {
    const t = map.get(book.stem);
    if (t) mount(box, h("button", { type: "button", class: "btn small primary", onClick: () => goTranslate(t.year, t.title, "read") },
      `Mở bản dịch (${t.counts?.md ?? 0}/${t.chapters} chương)`));
  });
  return box;
}

function sideBlock(title, body) {
  return h("div", { class: "side-block" }, h("h3", {}, title), body);
}

function section(title, body) {
  return h("section", { class: "dlg-section" }, h("h3", {}, title), body);
}

/** "- a\n- b" becomes a bullet list; older free text stays a paragraph. */
function learnBlock(text) {
  const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
  if (!lines.every((l) => l.startsWith("- "))) return h("p", { class: "reading" }, text);
  return h("ul", { class: "learn" }, lines.map((l) => {
    const body = l.slice(2);
    const pre = body.startsWith("Nên biết trước:");
    return h("li", { class: pre ? "prereq" : null }, body);
  }));
}

function factsBlock(book) {
  const pdf = book.files.find((f) => f.format === "pdf");
  const epub = book.files.find((f) => f.format === "epub");
  const pages = pdf?.pages ? `${pdf.pages} trang` : epub?.pages ? `≈ ${epub.pages} trang (EPUB)` : "Không rõ";
  const size = book.files.map((f) => `${f.format.toUpperCase()} ${formatSize(f.size)}`).join(" · ");
  const scanned = book.files.some((f) => f.has_text === 0);
  const facts = [
    ["Năm xuất bản", book.year || "Không rõ"],
    ["Số trang", pages],
    ["Định dạng", size],
    ["Cấp độ", book.level ? LEVEL_LABELS[book.level] : "Chưa phân cấp"],
  ];
  if (scanned) facts.push(["Ghi chú", "Bản scan, không tìm được chữ trong file"]);
  return section("Thông tin sách", h("dl", { class: "facts" },
    facts.map(([k, v]) => h("div", {}, h("dt", {}, k), h("dd", {}, v)))));
}

function tocBlock(book) {
  const toc = tocCache.get(book.id);
  if (toc === null || toc === undefined) return section("Mục lục", h("p", { class: "hint" }, "Đang tải mục lục…"));
  if (!toc.length) return section("Mục lục", h("p", { class: "hint" }, "Sách không có mục lục điện tử."));
  const { parts, chapters } = tocCounts(buildTree(toc));
  const label = [parts ? `${parts} phần` : null, chapters ? `${chapters} chương` : null].filter(Boolean).join(" · ");
  const deep = toc.some(([lvl]) => lvl >= 2);
  return h("section", { class: "dlg-section" },
    h("div", { class: "sec-head" }, h("h3", {}, `Mục lục${label ? ` (${label})` : ""}`),
      h("span", { class: `toc-src${tocApproved.has(book.id) ? " ok" : ""}` }, tocApproved.has(book.id) ? "Đã duyệt" : "Bookmark gốc"),
      isAdmin() ? h("button", { class: "btn ghost small", onClick: () => { openToc(book.id); dialog.close(); go("atoc"); } }, "Sửa mục lục") : null,
      deep ? h("button", {
        class: "btn ghost small", onClick: () => { showAllToc = !showAllToc; renderDetail(state); },
      }, showAllToc ? "Thu gọn tất cả" : "Mở tất cả") : null),
    tocTree(toc, showAllToc));
}

function fieldsBlock(book) {
  if (!book.field_ids.length) return h("p", { class: "hint" }, "Chưa gán lĩnh vực.");
  return h("div", { class: "field-paths" },
    book.field_ids.map((id) => {
      const trail = fieldTrail(id);
      return h("div", { class: "field-path", style: `--accent:${fieldStyle(trail[0]).color}` },
        h("span", { class: "dot", "aria-hidden": "true" }),
        trail.map((f, i) => [i ? h("span", { class: "sep", "aria-hidden": "true" }, "›") : null,
          h("button", { class: "crumb", onClick: () => { setState({ selectedField: f.id, group: null }); dialog.close(); go("lview"); } }, f.name)]));
    }),
    book.fields_auto ? h("p", { class: "auto-note" }, "Lĩnh vực đang là gợi ý tự động từ tên sách, chưa duyệt.") : null);
}

function noteBlock(book) {
  const area = h("textarea", { rows: 3, placeholder: "Viết vài dòng cho riêng bạn…", "aria-label": "Ghi chú" }, book.note || "");
  return h("div", { class: "note" }, area,
    h("button", { class: "btn small", onClick: () => save(book, { note: area.value }, "Đã lưu ghi chú") }, "Lưu ghi chú"));
}

// ---------- edit view (admin) ----------

function editView(book) {
  const picker = fieldPicker(book.field_ids, state.maxFields);
  const tags = h("input", { type: "text", value: book.tags.join(", "), "aria-label": "Tag" });
  const level = h("select", { "aria-label": "Cấp độ" },
    h("option", { value: "" }, "Chưa phân cấp"),
    Object.entries(LEVEL_LABELS).map(([v, label]) => h("option", { value: v }, label)));
  level.value = book.level || "";
  const summary = h("textarea", { class: "reading", rows: 6, "aria-label": "Sách nói về" }, book.summary || "");
  const learn = h("textarea", { class: "reading", rows: 6, "aria-label": "Học được gì" }, book.learn || "");
  const cancel = () => { editing = false; renderDetail(state); };
  return h("div", { class: "dlg-grid" },
    h("aside", { class: "dlg-side" }, coverEl(book, "cover big")),
    h("div", { class: "dlg-main edit" },
      h("p", { class: "eyebrow" }, h("span", { class: "dot", "aria-hidden": "true" }), "Sửa thông tin"),
      h("h2", { id: "book-title" }, book.title),
      section(`Lĩnh vực (tối đa ${state.maxFields})`, picker.el),
      section("Cấp độ", level),
      section("Tag, cách nhau bằng dấu phẩy", tags),
      section("Sách nói về", summary),
      section("Đọc xong, bạn sẽ học được (mỗi ý một dòng, bắt đầu bằng “- ”)", learn),
      h("div", { class: "dlg-foot" },
        h("button", { class: "btn ghost", onClick: cancel }, "Huỷ"),
        h("button", {
          class: "btn primary",
          onClick: async () => {
            const ok = await save(book, {
              field_ids: picker.value(),
              level: level.value,
              tags: tags.value.split(",").map((t) => t.trim()).filter(Boolean),
              summary: summary.value,
              learn: learn.value,
            }, "Đã lưu thông tin sách");
            if (ok) { editing = false; renderDetail(state); }
          },
        }, "Lưu thay đổi")),
    ),
  );
}

// ---------- actions ----------

async function save(book, changes, message) {
  try {
    replaceBook(await api.updateBook(book.id, changes));
    toast(message);
    return true;
  } catch (err) {
    toast(`Chưa lưu được: ${err.message}`, { error: true });
    return false;
  }
}

async function openFile(book, format) {
  try {
    const { opened } = await api.openBook(book.id, format);
    toast(`Đang mở ${opened}`);
  } catch (err) {
    toast(`Không mở được: ${err.message}`, { error: true });
  }
}
