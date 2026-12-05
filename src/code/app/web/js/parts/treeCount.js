// How many books sit on each field of the tree, counting a book once on its fields and every ancestor (pure).

/** bookFields: one array of field ids per book; parentOf: Map(fieldId → parentId | null). → Map(fieldId → books). */
export function countTree(bookFields, parentOf) {
  const counts = new Map();
  for (const ids of bookFields) {
    const seen = new Set();
    for (let id of ids) {
      while (id != null && parentOf.has(id) && !seen.has(id)) { seen.add(id); id = parentOf.get(id); }
    }
    for (const id of seen) counts.set(id, (counts.get(id) || 0) + 1);
  }
  return counts;
}
