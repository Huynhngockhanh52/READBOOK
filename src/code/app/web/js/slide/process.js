// Thẻ "Xử lý" of one book: the run form (steps 1-5, model, template, redo) that adds a slide run to the shared queue,
// and the chapters × steps table — one row tells how far a chapter is. Slides start from the approved DOCX
// (trans/done/); a chapter not approved yet uses its DOCX in trans/docx/ (tagged, never ticked by itself); a chapter
// with neither cannot be picked and links to Translate.
import { showArea } from "../shell/app.js";
import { setState } from "../store.js";
import { addRun } from "../queue.js";
import { MODELS } from "../translate/api.js";
import { openTranslateBook } from "../translate/index.js";
import { h, mount, toast } from "../utils.js";
import { sapi } from "./api.js";
import { RUN_STEPS, STEP_COLS, canSlide, cellOf, defaultPicks, otherTemplate, redoWarning } from "./status.js";

export function renderProcess(el, detail, reload, openView) {
  const approved = detail.chapters.filter((c) => c.steps.done).map((c) => c.key);
  const ready = detail.chapters.filter(canSlide).map((c) => c.key);         // approved, or with a DOCX in docx/
  const picked = new Set(defaultPicks(detail.chapters));
  const steps = new Set(RUN_STEPS.map(([n]) => n));
  const form = { model: detail.model, template: detail.template, overwrite: false, limit: "", timeout: "" };

  async function act(call, okText) {
    try {
      await call();
      if (okText) toast(okText);
    } catch (err) {
      toast(err.message, { error: true });
    }
  }

  const count = h("span", { class: "muted" });
  const paintCount = () => {
    count.textContent = picked.size ? `${picked.size} chương đã chọn` :
      approved.length ? `Không chọn chương nào = mọi chương đã duyệt (${approved.length})` :
        ready.length ? "Tick chương cần tạo slide" : "Chưa có chương nào có DOCX";
  };

  function chapterRow(c) {
    const ok = canSlide(c);
    const box = h("input", { type: "checkbox", checked: ok && picked.has(c.key), disabled: !ok,
      "aria-label": `Chọn chương ${c.key}`, title: ok ? null : "Chưa có DOCX: dịch và tạo DOCX (bước 3–4) ở Translate trước" });
    box.addEventListener("change", () => { if (box.checked) picked.add(c.key); else picked.delete(c.key); paintCount(); });
    const other = otherTemplate(c, form.template);
    return h("tr", { class: ok ? null : "sl-off" },
      h("td", {}, box),
      h("td", { class: "tr-key" }, c.key),
      h("td", { class: "tr-ctitle" }, c.title || h("span", { class: "muted" }, "(chưa có tên)"),
        c.source === "docx" ? h("span", { class: "tr-tag", title: "Slide làm từ trans/docx/. Duyệt ở Translate rồi chạy lại từ bước 1 với Làm lại nếu bản duyệt có sửa" },
          "chưa duyệt, dùng docx/") : null,
        other ? h("span", { class: "tr-tag sl-other", title: `PPTX dựng bằng ${c.template}; chạy lại bước 3–5 với Làm lại để theo ${form.template}` },
          `khác template (${c.template})`) : null),
      STEP_COLS.map(([s]) => {
        const cell = cellOf(c, s);
        return h("td", { class: `tr-mark ${cell.cls}`, title: cell.title }, cell.mark);
      }),
      h("td", { class: "tr-cact" },
        c.steps.done ? null : h("button", { type: "button", class: "btn ghost small",
          title: ok ? "Mở cuốn này ở Translate, thẻ Xử lý, để duyệt chương" : "Mở cuốn này ở Translate, thẻ Xử lý, để dịch và tạo DOCX",
          onClick: () => { openTranslateBook(detail.year, detail.title, "process"); showArea("translate", "proc"); } },
          ok ? "Duyệt ở Translate" : "Dịch ở Translate"),
        c.steps.pptx ? h("button", { type: "button", class: "btn ghost small", onClick: () => openView(c.key) }, "Xem") : null,
        c.steps.section ? h("button", { type: "button", class: "btn ghost small", title: "Mở slide/section/<chương>.md bằng app mặc định (sửa nội dung slide)",
          onClick: () => act(() => sapi.open(detail.year, detail.title, "section", c.key)) }, "Mở nội dung") : null,
        c.steps.pptx ? h("button", { type: "button", class: "btn ghost small", title: "Mở file PPTX bằng PowerPoint trên máy chạy thư viện",
          onClick: () => act(() => sapi.open(detail.year, detail.title, "pptx", c.key)) }, "Mở PPTX") : null));
  }

  const tbody = h("tbody");
  const paintRows = () => mount(tbody, detail.chapters.map(chapterRow));
  const hint = h("p", { class: "muted sl-hint" });
  const paintHint = () => {
    hint.textContent = form.template !== detail.template
      ? `Đổi sang ${form.template}: chương đã có slide giữ template cũ; chạy lại bước 3–5 với Làm lại để dựng theo template mới.` : "";
  };

  function runForm() {
    const stepBoxes = RUN_STEPS.map(([n, label]) => {
      const box = h("input", { type: "checkbox", checked: steps.has(n) });
      box.addEventListener("change", () => { if (box.checked) steps.add(n); else steps.delete(n); });
      return h("label", { class: "tr-check" }, box, label);
    });
    const select = (name, label, values) => {
      const sel = h("select", { "aria-label": label }, values.map((v) => h("option", { value: v, selected: v === form[name] }, v)));
      sel.addEventListener("change", () => {
        form[name] = sel.value;
        if (name === "template") { paintRows(); paintHint(); }
      });
      return h("label", { class: "tr-opt" }, label, sel);
    };
    const num = (name, label, attrs) => {
      const input = h("input", { type: "number", value: form[name], ...attrs, "aria-label": label });
      input.addEventListener("input", () => { form[name] = input.value; });
      return h("label", { class: "tr-opt" }, label, input);
    };
    const redo = h("input", { type: "checkbox", checked: form.overwrite });
    redo.addEventListener("change", () => { form.overwrite = redo.checked; });
    return h("div", { class: "tr-run", id: "sp-run" },
      h("div", { class: "tr-run-row" }, h("strong", {}, "Chạy"), stepBoxes),
      h("div", { class: "tr-run-row" },
        select("model", "Model (bước 2, 3)", MODELS), select("template", "Template", detail.templates),
        h("label", { class: "tr-check", title: "Làm lại chương đã xong ở các bước đã chọn; bản cũ (tóm tắt, nội dung, PPTX) được chép vào slide/_old/" },
          redo, "Làm lại"),
        count),
      hint,
      h("details", { class: "tr-more" }, h("summary", {}, "Tuỳ chọn thêm"),
        h("div", { class: "tr-run-row" },
          num("limit", "Ký tự tối đa mỗi phần", { min: 1000, placeholder: "120000" }),
          num("timeout", "Giây tối đa mỗi lần gọi model", { min: 60, placeholder: "1800" }))),
      h("div", { class: "tr-run-row" },
        h("button", { type: "button", class: "btn primary", onClick: enqueue }, "Thêm vào hàng đợi"),
        h("span", { class: "muted" }, "Phần đã xong được bỏ qua, nên chạy đủ 1–5 không tốn thêm AI.")));
  }

  async function enqueue() {
    if (!steps.size) { toast("Chọn ít nhất một bước.", { error: true }); return; }
    const chosen = ready.filter((k) => picked.has(k));
    if (!chosen.length && !approved.length) {
      toast(ready.length ? "Tick chương cần tạo slide (chưa có chương nào được duyệt)." : "Chưa có chương nào có DOCX. Dịch ở Translate trước.", { error: true });
      return;
    }
    const stepText = [...steps].sort().join("");
    if (form.overwrite) {
      const question = redoWarning(chosen, stepText);
      if (question && !confirm(question)) return;
    }
    const options = { template: form.template, overwrite: form.overwrite };
    if (form.limit) options.limit = Number(form.limit);
    if (form.timeout) options.timeout = Number(form.timeout);
    try {
      await addRun({ kind: "slide", year: detail.year, title: detail.title, steps: stepText,
        keys: chosen.length ? chosen : approved, model: form.model, options });
      toast("Đã thêm vào hàng đợi.");
    } catch (err) {
      toast(err.message, { error: true });
    }
  }

  mount(el,
    runForm(),
    h("div", { class: "tr-table-head" },
      h("strong", {}, "Chương"),
      h("button", { type: "button", class: "btn ghost small", title: "Mọi chương có DOCX, kể cả chương chưa duyệt",
        onClick: () => { picked.clear(); ready.forEach((k) => picked.add(k)); paintRows(); paintCount(); } }, "Chọn hết"),
      h("button", { type: "button", class: "btn ghost small", onClick: () => { picked.clear(); paintRows(); paintCount(); } }, "Bỏ chọn"),
      h("button", { type: "button", class: "btn ghost small", onClick: () => act(() => sapi.open(detail.year, detail.title, "folder")) }, "Mở thư mục slide"),
      h("button", { type: "button", class: "btn ghost small", onClick: reload }, "Làm mới")),
    detail.chapters.length ? h("div", { class: "tr-table-wrap", id: "sp-table" }, h("table", { class: "tr-table sl-table" },
      h("thead", {}, h("tr", {}, h("th", {}), h("th", {}, "Khoá"), h("th", {}, "Tên chương"),
        STEP_COLS.map(([, n]) => h("th", { class: "tr-mark" }, n)), h("th", {}))),
      tbody)) :
      h("p", { class: "muted" }, "Cuốn này chưa có chương nào. Chia chương ở Translate trước."));
  paintRows();
  paintCount();
}
