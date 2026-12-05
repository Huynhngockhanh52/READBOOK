// The library's active filters as chips (pure): what each chip says and which state resets it.
import { LEVEL_LABELS, STATUS_LABELS } from "../store.js";

const MARK_LABELS = { yeu_thich: "Yêu thích", quan_trong: "Quan trọng", chu_y: "Chú ý", xem_them: "Xem thêm", chua_day_du: "Chưa đầy đủ", none: "Chưa đánh dấu" };
const FORMAT_LABELS = { pdf: "PDF", epub: "EPUB", both: "Có cả PDF và EPUB" };
const QUICK_LABELS = { no_summary: "Chưa có tóm tắt", auto_fields: "Lĩnh vực chưa duyệt" };

/** s: the store state; fieldName(id) → label. → [{key, label, reset}] in a fixed order. */
export function activeFilters(s, fieldName) {
  const out = [];
  if (s.selectedField != null) out.push({ key: "selectedField", label: fieldName(s.selectedField), reset: { selectedField: null, group: null } });
  else if (s.group) out.push({ key: "group", label: s.group, reset: { group: null } });
  if (s.mark && s.mark !== "all") out.push({ key: "mark", label: MARK_LABELS[s.mark] || s.mark, reset: { mark: "all" } });
  if (s.level && s.level !== "all") out.push({ key: "level", label: s.level === "none" ? "Chưa phân cấp" : LEVEL_LABELS[s.level], reset: { level: "all" } });
  if (s.status && s.status !== "all") out.push({ key: "status", label: STATUS_LABELS[s.status], reset: { status: "all" } });
  if (s.format && s.format !== "all") out.push({ key: "format", label: FORMAT_LABELS[s.format], reset: { format: "all" } });
  if (s.quick) out.push({ key: "quick", label: QUICK_LABELS[s.quick], reset: { quick: null } });
  if (s.tag) out.push({ key: "tag", label: `#${s.tag}`, reset: { tag: null } });
  if (s.query) out.push({ key: "query", label: `“${s.query}”`, reset: { query: "" } });
  return out;
}
