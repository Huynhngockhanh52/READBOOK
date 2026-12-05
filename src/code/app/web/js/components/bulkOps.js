// The change one bulk action makes to one book (pure; the bar in bulkBar.js sends it through PATCH /api/books/{id}).
// → the PATCH body, null when the book already has it, or {skip: reason} when it cannot take it.

/** action: tag | field | level | pub; maxFields: the library's limit of fields per book. */
export function bulkChanges(book, action, value, maxFields = 5) {
  if (action === "tag") {
    const tag = String(value).trim();
    if (!tag || book.tags.some((t) => t.toLowerCase() === tag.toLowerCase())) return null;
    return { tags: [...book.tags, tag] };
  }
  if (action === "field") {
    if (book.field_ids.includes(value)) return null;
    if (book.field_ids.length >= maxFields) return { skip: `đủ ${maxFields} lĩnh vực` };
    return { field_ids: [...book.field_ids, value] };
  }
  if (action === "level") return book.level === value ? null : { level: value };
  if (action === "pub") return book.pub === value ? null : { pub: value };
  throw new Error(`Thao tác không rõ: ${action}`);
}
