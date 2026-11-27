// The admin's own marks on a book (migrate_007): a label, a colour and an icon each.
// Used by the book dialog (toggle them), the result cards (small icons) and the toolbar filter.
import { isAdmin } from "./store.js";
import { h, icon } from "./utils.js";

export const MARKS = {
  yeu_thich: { label: "Yêu thích", color: "#c2850c",
    icon: "M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8-6.2-3.2-6.2 3.2L7 14.2 2 9.3l6.9-1z" },
  quan_trong: { label: "Quan trọng", color: "#e5484d",
    icon: ["M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z", "M4 22v-7"] },
  chu_y: { label: "Chú ý", color: "#f76b15",
    icon: ["M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z", "M12 9v4", "M12 17h.01"] },
  xem_them: { label: "Xem thêm", color: "#0090ff",
    icon: "M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z" },
  chua_day_du: { label: "Chưa đầy đủ", color: "#8b8d98",
    icon: ["M5 22h14", "M5 2h14", "M17 22v-4.2a2 2 0 0 0-.6-1.4L12 12l-4.4 4.4a2 2 0 0 0-.6 1.4V22",
           "M7 2v4.2a2 2 0 0 0 .6 1.4L12 12l4.4-4.4a2 2 0 0 0 .6-1.4V2"] },
};
export const MARK_KEYS = Object.keys(MARKS);

export function markIcon(key, size = 14) {
  return h("span", { class: "mk", style: `--mk:${MARKS[key].color}`, title: MARKS[key].label }, icon(MARKS[key].icon, size));
}

/** Small icons of a book's marks, for the admin only (viewers never get marks). */
export function markBadges(book) {
  const marks = isAdmin() ? (book.marks || []).filter((k) => MARKS[k]) : [];
  return marks.length ? h("span", { class: "marks", "aria-label": `Đánh dấu: ${marks.map((k) => MARKS[k].label).join(", ")}` },
    MARK_KEYS.filter((k) => marks.includes(k)).map((k) => markIcon(k, 13))) : null;
}
