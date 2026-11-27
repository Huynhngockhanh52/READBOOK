// Trang Slide: the pure rules behind the chapter table (no DOM, tested with Node): the step cells, the chapters
// picked by default, the question asked before redoing steps that may hold hand edits, the template mismatch flag.

export const STEP_COLS = [["done", "Duyệt"], ["md", "MD"], ["sum", "Tóm tắt"], ["section", "Nội dung"],
  ["pptx", "PPTX"], ["pdf", "PDF"]];
export const RUN_STEPS = [["1", "1 DOCX → MD"], ["2", "2 Tóm tắt (AI)"], ["3", "3 Nội dung slide (AI)"],
  ["4", "4 PowerPoint"], ["5", "5 PDF"]];
const LABEL = Object.fromEntries(STEP_COLS);

/** The mark of one step of one chapter: ✓ done, ⟳ PDF older than its PPTX (export again), – not yet. */
export function cellOf(ch, step) {
  if (step === "pdf" && ch.steps.pdf && ch.pdf_stale) {
    return { mark: "⟳", cls: "stale", title: "PDF cũ hơn PPTX: cần xuất lại (bước 5)" };
  }
  return ch.steps[step]
    ? { mark: "✓", cls: "yes", title: `${LABEL[step]}: có` }
    : { mark: "–", cls: "", title: `${LABEL[step]}: chưa có` };
}

/** Slides can be made: from the approved DOCX (done/) or, not approved yet, from the one in docx/. */
export function canSlide(ch) {
  return Boolean(ch.source);
}

/** Chapters ticked when the page opens: approved, and their PDF is missing or out of date. A chapter not approved yet
 * is never ticked by itself: its slides cost AI, so it is a deliberate tick. */
export function defaultPicks(chapters) {
  return chapters.filter((c) => c.steps.done && (!c.steps.pdf || c.pdf_stale)).map((c) => c.key);
}

/** The question before "Làm lại" overwrites steps 2-4 (summary, slide text, PPTX may be edited by hand); null when the
 * chosen steps overwrite nothing of that kind. `keys` empty = every approved chapter. */
export function redoWarning(keys, steps) {
  const redo = ["2", "3", "4"].filter((s) => steps.includes(s));
  if (!redo.length) return null;
  const which = keys.length ? `chương ${keys.join(", ")}` : "mọi chương đã duyệt";
  return `Làm lại bước ${redo.join(", ")} cho ${which}? Bản cũ được chép vào slide/_old/ trước khi ghi đè.`;
}

/** The chapter's PPTX was built with another template than the one chosen for the book (unknown = not flagged). */
export function otherTemplate(ch, template) {
  return Boolean(ch.steps.pptx && ch.template && ch.template !== template);
}

/** Why a run of one chapter failed: its own "[key] lỗi…" line in the run's output, else the last line. The queue
 * puts the clock first on every line ("19:15:51    [01] lỗi: …"): the marker is looked for anywhere in the line. */
export function failReason(lines, key) {
  const mark = `[${key}] lỗi`;
  const own = lines.filter((l) => l.includes(mark)).at(-1);
  if (own) return own.slice(own.indexOf(mark) + key.length + 3).trim();
  return (lines.at(-1) || "").replace(/^\d\d:\d\d:\d\d\s+/, "").trim();
}

/** How run `id` ended, from a queue snapshot: null while it is still queued or running — a run stopped then resumed
 * ("Chạy tiếp") is back in its lane with the same id, after a "stopped" record — else its latest record. */
export function runOutcome(snap, id) {
  const live = Object.values(snap.lanes).some((l) => l.current?.id === id || l.waiting.some((r) => r.id === id));
  return live ? null : snap.done.find((d) => d.id === id) ?? null;
}

/** "16/11 09:05" from seconds since 1970; "" when there is no time. */
export function when(seconds) {
  if (!seconds) return "";
  const d = new Date(seconds * 1000);
  const two = (n) => String(n).padStart(2, "0");
  return `${two(d.getDate())}/${two(d.getMonth() + 1)} ${two(d.getHours())}:${two(d.getMinutes())}`;
}
