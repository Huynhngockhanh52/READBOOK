// Where a book of the Translate / Slide lists stands (pure), for their "Tình trạng" filter.
// A list item is {chapters, counts: {step: chapters done}} as /api/translate/books and /api/slide/books send it.

export const STAGES = {
  translate: { new: "Chưa dịch", doing: "Đang dịch", made: "Dịch xong, chờ duyệt", done: "Đã duyệt hết" },
  slide: { new: "Chưa có slide", doing: "Đang làm slide", done: "Đủ slide" },
};

/** kind: translate | slide → a key of STAGES[kind], or null for a broken folder. */
export function stageOf(kind, b) {
  if (b.error || !b.counts) return null;
  const n = b.chapters || 0, c = b.counts;
  if (kind === "slide") return !c.pdf ? "new" : c.pdf >= n ? "done" : "doing";
  if (n && c.done >= n) return "done";
  if (n && c.md >= n) return "made";
  return c.md ? "doing" : "new";
}
