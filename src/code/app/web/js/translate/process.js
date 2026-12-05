// Thẻ "Xử lý" of one book (admin): chapters × steps, the run form (adds a run to the queue), per-chapter actions
// (open the DOCX in Word, mark reviewed / not reviewed) and the chapter table editor.
import { h, mount, toast } from "../utils.js";
import { MODELS, STEP_NAMES, tapi } from "./api.js";
import { renderChapterEditor } from "./chapterEditor.js";
import { addRun } from "../queue.js";

const STEP_LABELS = { 1: "1 Tách chương", 2: "2 Trích text", 3: "3 Dịch (LLM)", 4: "4 Tạo DOCX" };
const rangeText = (c) => {
  const r = c.pages ?? c.spine;
  if (r == null) return "—";
  return Array.isArray(r) ? (r[0] === r[1] ? `${r[0]}` : `${r[0]}–${r[1]}`) : `${r}`;
};

/** Draw the tab in `el`. Drawn again in the same `el` (the book was read again from its folder), it keeps what the
 * person picked and typed: chapters, steps, options, "Tuỳ chọn thêm" open, the chapter editor with unsaved edits. */
export function renderProcess(el, detail, reload) {
  const opts = detail.options || {};
  const st = el.procState ??= {
    picked: new Set(), steps: new Set(["3", "4"]), more: false, editing: !detail.chapters.length,
    form: { model: opts.model || "codex", columns: opts.columns || 1, ocr: !!opts.ocr, overwrite: false,
      limit: opts.limit || "", timeout: opts.timeout || "" },
    editorBox: h("section", { class: "tr-editor" }),
  };
  const { picked, steps, form } = st;
  for (const k of [...picked]) if (!detail.chapters.some((c) => c.key === k)) picked.delete(k);   // chapter left the table

  async function act(call, okText) {
    try {
      await call();
      if (okText) toast(okText);
      reload();
    } catch (err) {
      toast(err.message, { error: true });
    }
  }

  function chapterRow(c) {
    const box = h("input", { type: "checkbox", checked: picked.has(c.key), "aria-label": `Chọn chương ${c.key}` });
    box.addEventListener("change", () => { if (box.checked) picked.add(c.key); else picked.delete(c.key); paintCount(); });
    const s = c.steps;
    return h("tr", {},
      h("td", {}, box),
      h("td", { class: "tr-key" }, c.key),
      h("td", { class: "tr-ctitle" }, c.title || h("span", { class: "muted" }, "(chưa có tên)")),
      h("td", { class: "tr-range" }, rangeText(c)),
      Object.keys(STEP_NAMES).map((k) => h("td", { class: `tr-mark ${s[k] ? "yes" : ""}`, title: `${STEP_NAMES[k]}: ${s[k] ? "có" : "chưa"}` }, s[k] ? "✓" : "·")),
      h("td", { class: "tr-cact" },
        s.docx || s.done ? h("button", { type: "button", class: "btn ghost small", title: s.done ? "Mở bản đã duyệt trong done/" : "Mở bản trong docx/",
          onClick: () => act(() => tapi.open(detail.year, detail.title, "docx", c.key)) }, "Mở DOCX") : null,
        s.docx && !s.done ? h("button", { type: "button", class: "btn ghost small", title: "Chép docx/ sang done/ (bản bạn đã xem là ổn)",
          onClick: () => act(() => tapi.review(detail.year, detail.title, c.key), `Đã duyệt chương ${c.key}`) }, "Đã duyệt") : null,
        s.done ? h("button", { type: "button", class: "btn ghost small", title: "Chuyển file trong done/ vào _old/done/ (không xoá)",
          onClick: () => confirm(`Bỏ duyệt chương ${c.key}? File trong done/ được chuyển vào _old/done/, không bị xoá.`) &&
            act(() => tapi.unreview(detail.year, detail.title, c.key), `Đã bỏ duyệt chương ${c.key}`) }, "Bỏ duyệt") : null));
  }

  const count = h("span", { class: "muted" });
  const paintCount = () => { count.textContent = picked.size ? `${picked.size} chương đã chọn` : "Không chọn chương nào = cả cuốn"; };

  function runForm() {
    const stepBoxes = Object.entries(STEP_LABELS).map(([n, label]) => {
      const box = h("input", { type: "checkbox", checked: steps.has(n) });
      box.addEventListener("change", () => { if (box.checked) steps.add(n); else steps.delete(n); });
      return h("label", { class: "tr-check" }, box, label);
    });
    const model = h("select", { "aria-label": "Model dịch" }, MODELS.map((m) => h("option", { value: m, selected: m === form.model }, m)));
    model.addEventListener("change", () => { form.model = model.value; });
    const num = (name, label, attrs) => {
      const input = h("input", { type: "number", value: form[name], ...attrs, "aria-label": label });
      input.addEventListener("input", () => { form[name] = input.value; });
      return h("label", { class: "tr-opt" }, label, input);
    };
    const check = (name, label, title) => {
      const box = h("input", { type: "checkbox", checked: form[name] });
      box.addEventListener("change", () => { form[name] = box.checked; });
      return h("label", { class: "tr-check", title }, box, label);
    };
    return h("div", { class: "tr-run", id: "tp-run" },
      h("div", { class: "tr-run-row" }, h("strong", {}, "Chạy"), stepBoxes, h("label", { class: "tr-opt" }, "Model", model), count),
      h("details", { class: "tr-more", open: st.more, onToggle: (e) => { st.more = e.currentTarget.open; } }, h("summary", {}, "Tuỳ chọn thêm"),
        h("div", { class: "tr-run-row" },
          detail.kind === "pdf" ? num("columns", "Số cột chữ (PDF)", { min: 1, max: 4 }) : null,
          detail.kind === "pdf" ? check("ocr", "OCR (PDF scan)", "Trích chữ bằng OCR ở bước 2; cần cài requirements-ocr.txt") : null,
          check("overwrite", "Làm lại chương đã xong", "Chỉ làm lại ở các bước đã chọn"),
          num("limit", "Ký tự tối đa mỗi phần", { min: 1000, placeholder: "120000" }),
          num("timeout", "Giây tối đa mỗi lần gọi model", { min: 60, placeholder: "1800" }))),
      h("div", { class: "tr-run-row" },
        h("button", { type: "button", class: "btn primary", onClick: enqueue }, "Thêm vào hàng đợi"),
        detail.source_ok ? null : h("span", { class: "tr-warn" }, "Không thấy file sách: bước 1 sẽ lỗi.")));
  }

  async function enqueue() {
    if (!steps.size) { toast("Chọn ít nhất một bước.", { error: true }); return; }
    const options = { overwrite: form.overwrite };
    if (detail.kind === "pdf") Object.assign(options, { columns: Number(form.columns) || 1, ocr: form.ocr });
    if (form.limit) options.limit = Number(form.limit);
    if (form.timeout) options.timeout = Number(form.timeout);
    const order = detail.chapters.map((c) => c.key);
    try {
      await addRun({ kind: "translate", year: detail.year, title: detail.title, steps: [...steps].sort().join(""),
        keys: order.filter((k) => picked.has(k)), model: form.model, options });
      toast("Đã thêm vào hàng đợi.");
    } catch (err) {
      toast(err.message, { error: true });
    }
  }

  // The editor is drawn when it opens and then left alone (picking chapters or a refresh must not reset unsaved rows).
  const openEditor = () => renderChapterEditor(st.editorBox, detail, () => { closeEditor(); reload(); });
  const closeEditor = () => { st.editing = false; mount(st.editorBox); st.paint(); };
  const toggleEditor = () => {
    if (st.editing) { closeEditor(); return; }
    st.editing = true;
    openEditor();
    paint();
  };
  function paint() {
    mount(el,
      runForm(),
      h("div", { class: "tr-table-head" },
        h("strong", {}, "Chương"),
        h("button", { type: "button", class: "btn ghost small", onClick: () => { picked.clear(); detail.chapters.forEach((c) => picked.add(c.key)); paint(); } }, "Chọn hết"),
        h("button", { type: "button", class: "btn ghost small", onClick: () => { picked.clear(); paint(); } }, "Bỏ chọn"),
        h("button", { type: "button", class: "btn ghost small", onClick: () => act(() => tapi.open(detail.year, detail.title, "folder")) }, "Mở thư mục"),
        h("button", { type: "button", class: "btn ghost small", id: "tp-split", onClick: toggleEditor }, st.editing ? "Đóng chia chương" : "Chia chương")),
      st.editing ? st.editorBox : null,
      detail.chapters.length ? h("div", { class: "tr-table-wrap" }, h("table", { class: "tr-table" },
        h("thead", {}, h("tr", {}, h("th", {}), h("th", {}, "Khoá"), h("th", {}, "Tên chương"), h("th", {}, detail.kind === "pdf" ? "Trang" : "Spine"),
          Object.values(STEP_NAMES).map((n) => h("th", { class: "tr-mark" }, n)), h("th", {}))),
        h("tbody", {}, detail.chapters.map(chapterRow)))) :
        h("p", { class: "muted" }, "Chưa có chương nào: điền bảng chia chương rồi bấm Lưu."));
    paintCount();
  }
  st.paint = paint;                                   // the editor's "Lưu" closes it with the latest drawing
  if (st.editing && !st.editorBox.firstChild) openEditor();
  paint();
}
