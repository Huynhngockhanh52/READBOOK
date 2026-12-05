// The bar under "Quản lý sách" when books are ticked: add a tag, add a field, set the level or the publication of
// every ticked book, or clear the ticks. Each book is saved through PATCH /api/books/{id} (bulkOps.js says what).
import { api } from "../api.js";
import { LEVEL_LABELS, fieldTrail, replaceBook, state } from "../store.js";
import { h, toast } from "../utils.js";
import { bulkChanges } from "./bulkOps.js";
import { PUB_LABELS } from "./pubBlock.js";

const NAMES = { tag: "Gắn tag", field: "Thêm lĩnh vực", level: "Đặt cấp độ", pub: "Đặt phát hành" };

/** picked: Set of book ids (the caller clears it on done); onDone() redraws the table. */
export function bulkBar(picked, onDone) {
  if (!picked.size) return null;
  const fields = state.fields.map((f) => [f.id, fieldTrail(f.id).map((x) => x.name).join(" › ")]).sort((a, b) => a[1].localeCompare(b[1]));
  const tag = h("input", { type: "text", class: "bk-in", placeholder: "Tên tag…", "aria-label": "Tag" });
  const pick = (action, options, label) => h("select", { class: "bk-sel", "aria-label": label, onChange: (e) => {
    const v = e.target.value;
    e.target.value = "";
    if (v !== "") run(action, action === "field" ? Number(v) : v);
  } }, h("option", { value: "" }, label), options.map(([v, t]) => h("option", { value: v }, t)));

  async function run(action, value) {
    const books = state.books.filter((b) => picked.has(b.id));
    if (!confirm(`${NAMES[action]} cho ${books.length} cuốn?${action === "pub" ? "" : " Các cuốn được sửa sẽ thành “sửa tay”."}`)) return;
    let done = 0;
    const skipped = [];
    for (const b of books) {
      const changes = bulkChanges(b, action, value, state.maxFields || 5);
      if (!changes) continue;
      if (changes.skip) { skipped.push(`${b.title} (${changes.skip})`); continue; }
      try { replaceBook(await api.updateBook(b.id, changes)); done += 1; }
      catch (err) { skipped.push(`${b.title} (${err.message})`); }
    }
    toast(`${NAMES[action]}: đã sửa ${done} cuốn${skipped.length ? `, bỏ qua ${skipped.length}: ${skipped.slice(0, 2).join("; ")}${skipped.length > 2 ? "…" : ""}` : ""}`,
      { error: skipped.length > 0 && !done });
    onDone();
  }

  return h("div", { class: "bk-bar", role: "region", "aria-label": "Sửa nhiều cuốn" },
    h("b", {}, `${picked.size} cuốn đã chọn`),
    h("span", { class: "bk-grp" }, tag, h("button", { type: "button", class: "btn small", onClick: () => tag.value.trim() && run("tag", tag.value.trim()) }, "Gắn tag")),
    pick("field", fields, "Thêm lĩnh vực…"),
    pick("level", Object.entries(LEVEL_LABELS), "Cấp độ…"),
    pick("pub", Object.entries(PUB_LABELS), "Phát hành…"),
    h("span", { class: "rb-grow" }),
    h("button", { type: "button", class: "btn small ghost", onClick: () => { picked.clear(); onDone(); } }, "Bỏ chọn"));
}
