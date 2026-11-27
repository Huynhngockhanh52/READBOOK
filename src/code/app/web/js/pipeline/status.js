// Pipeline, the pure part (tests/web/pipeline.test.mjs): the progress table joins a book's Translate chapters and its
// Slide chapters by key; the summary line; chapters waiting for review; the queued or running run of this book; the
// form's defaults from the options remembered in book.toml.
import { MODELS } from "../translate/api.js";

export const COLUMNS = [["part", "Tách"], ["text", "Text"], ["md", "Dịch"], ["docx", "DOCX"], ["done", "Duyệt"],
  ["smd", "MD"], ["sum", "Tóm tắt"], ["section", "Nội dung"], ["pptx", "PPTX"], ["pdf", "PDF"]];

/** [{key, title, cells}] in the book's order; slide cells are false until the chapter has slide files. */
export function stageRows(tChapters, sChapters) {
  const slides = new Map(sChapters.map((c) => [c.key, c.steps]));
  return tChapters.map((c) => {
    const s = slides.get(c.key) || {};
    return { key: c.key, title: c.title, cells: {
      part: Boolean(c.steps.part), text: Boolean(c.steps.text), md: Boolean(c.steps.md), docx: Boolean(c.steps.docx),
      done: Boolean(c.steps.done), smd: Boolean(s.md), sum: Boolean(s.sum), section: Boolean(s.section),
      pptx: Boolean(s.pptx), pdf: Boolean(s.pdf) } };
  });
}

export function stageSummary(rows) {
  if (!rows.length) return "Chưa có chương nào";
  const n = rows.length;
  const count = (k) => rows.filter((r) => r.cells[k]).length;
  return `Dịch ${count("md")}/${n} · Duyệt ${count("done")}/${n} · Slide ${count("pptx")}/${n} · PDF ${count("pdf")}/${n}`;
}

/** Picked chapters (none picked = all) that have a DOCX but no approved copy yet. */
export function waitingReview(rows, keys) {
  const picked = keys.length ? new Set(keys) : null;
  return rows.filter((r) => (!picked || picked.has(r.key)) && r.cells.docx && !r.cells.done).map((r) => r.key);
}

/** The run of this book waiting or running in the shared queue (any kind: one book runs one at a time), or null. */
export function runFor(snap, year, title) {
  if (!snap) return null;
  for (const lane of Object.values(snap.lanes)) {
    for (const r of [lane.current, ...lane.waiting]) if (r && r.year === year && r.title === title) return r;
  }
  return null;
}

/** The chapters a run would send: none (= the whole book) for "Tất cả", else the ticked ones still in the book (a
 * re-split may have removed some). */
export function pickedKeys(form, chapters) {
  return form.all ? [] : chapters.map((c) => c.key).filter((k) => form.keys.includes(k));
}

/** Why "Chạy cả cuốn" cannot run now ("" = it can). `ready`: the queue was read at least once. A "Chọn chương" form
 * left with no chapter still in the book never turns into a run of the whole book. */
export function blockReason(form, chapters, live, ready) {
  if (!ready) return "Đang đọc hàng đợi…";
  if (!chapters.length) return "Cuốn này chưa có chương nào.";
  if (live) return `Cuốn này đang có lượt ${live.kind === "pipeline" ? "Pipeline" : live.kind} trong hàng đợi.`;
  if (!form.all && !pickedKeys(form, chapters).length) return "Chọn ít nhất một chương.";
  return "";
}

export function defaultsFrom(options, templates, fallbackTpl) {
  const model = MODELS.includes(options.model) ? options.model : "codex";
  return {
    model,
    columns: Number.isInteger(options.columns) && options.columns >= 1 && options.columns <= 4 ? options.columns : 1,
    ocr: options.ocr === true,
    review: options.pipeline_review === "wait" ? "wait" : "skip",
    slide_model: MODELS.includes(options.slide_model) ? options.slide_model : "codex",
    template: templates.includes(options.slide_template) ? options.slide_template : fallbackTpl,
    pdf: options.pipeline_pdf !== false,
  };
}
