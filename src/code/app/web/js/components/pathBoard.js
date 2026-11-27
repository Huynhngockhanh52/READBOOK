// The path workspace board (admin page, desktop). Each level is a lane with one or more columns ("Cột 1, 2, 3",
// read left to right), a card per book, running arrows over it.
//   - the "Cột" box in a lane's header sets how many columns it has -> onColumns(level, n); empty columns stay
//   - drag a card into a column (or another place in it)          -> onMove(id, level, column, beforeId, false)
//   - drag a card onto "+" at the end of a lane: one more column   -> onMove(id, level, column, null, true)
//   - drag from a card's dot to another card -> onLink(fromId, toId)   ("read A before B")
//     (or click the dot, then click the other card; Esc cancels)
//   - click an arrow, or × in the arrow list -> onEdge(link, { ask })
//   - drag a search result onto a column or "+", or press "+ Thêm" -> onAdd(bookId, level | null, column, beforeId, isNew)
// Cards keep the order they are given and stay where the admin put them: adding an arrow never moves a card.
// Every card has a short code (LBH = Linux Basics for Hackers) used in the arrow list.
import { fieldStyle } from "../fieldStyle.js";
import { LEVEL_LABELS, state } from "../store.js";
import { fold, h, placeholderColour } from "../utils.js";

const COLS = [...Object.keys(LEVEL_LABELS), ""];          // "" = no level yet
const NS = "http://www.w3.org/2000/svg";
const T_BOOK = "application/x-lib-book", T_ADD = "application/x-lib-add";
const RESULTS = 8;
const STOP = new Set(["a", "an", "the", "of", "for", "and", "to", "in", "on", "with", "from", "by", "your", "into", "vs"]);
let seq = 0;

export const MAX_COLS = 6;
const colKey = (level) => level || "none";

/** A short, unique code per book from the initials of its title: "Linux Basics for Hackers" -> LBH. */
export function shortCodes(books) {
  const out = new Map(), used = new Set();
  for (const b of books) {
    const words = b.title.replace(/\(.*?\)/g, " ").split(/[^\p{L}\p{N}+#]+/u).filter((w) => w && !STOP.has(w.toLowerCase()));
    let code = words.slice(0, 4).map((w) => (/^\d+$/.test(w) ? w : w[0].toUpperCase())).join("");
    if (code.length < 2) code = (words[0] || b.title).slice(0, 3).toUpperCase();
    let unique = code;
    for (let n = 2; used.has(unique); n++) unique = `${code}${n}`;
    used.add(unique);
    out.set(b.id, unique);
  }
  return out;
}

export function pathBoard(opts) {
  const { books, links, onLevel, onMove, onLink, onEdge, onRemove, onAdd, onOpen } = opts;
  const uid = `pb${++seq}`;
  const inPath = new Set(books.map((b) => b.id));
  const codes = shortCodes(books);
  const byId = new Map(books.map((b) => [b.id, b]));
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("class", "pb-svg");
  svg.setAttribute("aria-hidden", "true");
  let pick = null;                                        // book id chosen as the start of a new arrow

  const code = (id) => h("span", { class: "pb-code" }, codes.get(id) ?? "?");
  const card = (b) => {
    const level = b.level || "";
    const at = COLS.indexOf(level);
    const style = fieldStyle(b.top);
    return h("div", {
      class: "pb-card", draggable: "true", tabindex: "0", "data-book": b.id, "data-key": `pb-${b.id}`,
      style: `--accent:${style.color}`, "aria-label": `${codes.get(b.id)}: ${b.title}, ${level ? LEVEL_LABELS[level] : "chưa phân cấp"}`,
    },
      h("span", { class: "pb-cover" }, b.cover ? h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy", draggable: "false" })
        : h("span", { class: "pb-ph", style: `background:${placeholderColour(b.title)}` })),
      h("span", { class: "pb-txt" },
        h("span", { class: "pb-title", title: b.title }, b.title),
        h("span", { class: "pb-meta" }, code(b.id), h("span", {}, [style.code, b.year].filter(Boolean).join(" ")))),
      h("span", { class: "pb-acts" },
        h("button", { type: "button", class: "pb-mv", "aria-label": "Hạ một cấp", title: "Hạ một cấp", disabled: at <= 0 || !level,
          onClick: (e) => { e.stopPropagation(); onLevel(b.id, COLS[at - 1]); } }, "‹"),
        h("button", { type: "button", class: "pb-mv", "aria-label": "Lên một cấp", title: "Lên một cấp", disabled: level ? at >= COLS.length - 2 : false,
          onClick: (e) => { e.stopPropagation(); onLevel(b.id, level ? COLS[at + 1] : COLS[0]); } }, "›"),
        onRemove ? h("button", { type: "button", class: "pb-mv pb-rm", "aria-label": "Bỏ khỏi lộ trình", title: "Bỏ khỏi lộ trình",
          onClick: (e) => { e.stopPropagation(); onRemove(b.id); } }, "×") : null),
      h("span", { class: "pb-dot", role: "button", tabindex: "0", "aria-label": `Nối mũi tên từ ${b.title}`,
        title: "Kéo sang cuốn khác để nối mũi tên (hoặc bấm rồi bấm cuốn kia)" }));
  };

  const colOf = (b) => Math.max(0, Number(opts.steps?.[b.id] ?? 0));
  const plus = (level, at) => h("div", { class: "pb-gap end", "data-level": level, "data-insert": at,
    title: "Thả sách vào đây để thêm một cột mới bên phải" }, h("span", { class: "pb-plus", "aria-hidden": "true" }, "+"));
  const lane = (level) => {
    const inLevel = books.filter((b) => (b.level || "") === level);
    const used = inLevel.length ? 1 + Math.max(...inLevel.map(colOf)) : 1;
    const count = Math.min(MAX_COLS, Math.max(used, Number(opts.columns?.[colKey(level)] ?? 1)));
    const columns = Array.from({ length: Math.max(count, used) }, (_, s) => {
      const list = inLevel.filter((b) => colOf(b) === s);
      return h("div", { class: "pb-step", "data-level": level, "data-step": s },
        count > 1 ? h("p", { class: "pb-step-h" }, `Cột ${s + 1}`) : null,
        list.map(card),
        list.length ? null : h("p", { class: "pb-empty" }, "Kéo sách vào đây"));
    });
    const label = level ? LEVEL_LABELS[level] : "Chưa phân cấp";
    return h("section", { class: `pb-lane${level ? "" : " none"}`, "data-level": level, "aria-label": label },
      h("header", { class: "pb-lane-h" },
        h("span", { class: `lvl ${level || "none"}` }, label),
        h("span", { class: "pb-n" }, `${inLevel.length} cuốn`),
        opts.onColumns ? h("label", { class: "pb-cols-in", title: "Số cột của làn này (1–6). Giảm số cột thì sách ở cột bị bỏ dồn về cột cuối." },
          "Cột", h("input", { type: "number", min: 1, max: MAX_COLS, value: count, "data-key": `cols-${colKey(level)}`,
            "aria-label": `Số cột của làn ${label}`,
            onChange: (e) => {
              const n = Math.min(MAX_COLS, Math.max(1, Number.parseInt(e.target.value, 10) || 1));
              if (n !== count) opts.onColumns(level, n);
            } })) : null),
      h("div", { class: "pb-steps" }, columns, count < MAX_COLS ? plus(level, columns.length) : null));
  };

  // "Chưa phân cấp" only when a book has no level yet
  const shownCols = COLS.filter((lvl) => lvl || books.some((b) => !b.level));
  const cols = h("div", { class: "pb-lanes" }, shownCols.map(lane));
  const board = h("div", { class: "pb", id: uid }, cols, svg);
  const status = h("p", { class: "pb-status", "aria-live": "polite" });
  const say = (text) => { status.textContent = text; };
  const titleOf = (id) => byId.get(id)?.title ?? "?";

  // ---------- arrows ----------
  const marker = () => {
    const defs = document.createElementNS(NS, "defs");
    defs.innerHTML = `<marker id="${uid}-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">`
      + `<path d="M0,0 L10,5 L0,10 z" class="pb-tip"/></marker>`;
    return defs;
  };
  const rectOf = (id) => {
    const el = board.querySelector(`.pb-card[data-book="${id}"]`);
    if (!el) return null;
    const r = el.getBoundingClientRect(), o = board.getBoundingClientRect();
    return { l: r.left - o.left, r: r.right - o.left, cy: (r.top + r.bottom) / 2 - o.top };
  };
  const curve = (s, t) => {
    if (t.l >= s.r - 4) {                                      // target to the right
      const c = Math.max(28, (t.l - s.r) / 2);
      return `M${s.r},${s.cy} C${s.r + c},${s.cy} ${t.l - c},${t.cy} ${t.l},${t.cy}`;
    }
    if (t.r <= s.l + 4) {                                      // target to the left
      const c = Math.max(28, (s.l - t.r) / 2);
      return `M${s.l},${s.cy} C${s.l - c},${s.cy} ${t.r + c},${t.cy} ${t.r},${t.cy}`;
    }
    const x = Math.max(s.r, t.r);                               // same column: loop around the right side
    return `M${s.r},${s.cy} C${x + 40},${s.cy} ${x + 40},${t.cy} ${t.r},${t.cy}`;
  };
  const draw = () => {
    if (!board.isConnected) return;
    svg.setAttribute("width", board.scrollWidth);
    svg.setAttribute("height", board.scrollHeight);
    svg.replaceChildren(marker());
    for (const l of links) {
      const s = rectOf(l.from_id), t = rectOf(l.to_id);
      if (!s || !t) continue;
      const d = curve(s, t);
      const g = document.createElementNS(NS, "g");
      g.setAttribute("class", "pb-edge-g");
      g.dataset.link = l.id;
      const hit = document.createElementNS(NS, "path");
      hit.setAttribute("d", d);
      hit.setAttribute("class", "pb-hit");
      const tip = document.createElementNS(NS, "title");
      tip.textContent = `${codes.get(l.from_id)} → ${codes.get(l.to_id)}: ${titleOf(l.from_id)} → ${titleOf(l.to_id)}${l.note ? ` (${l.note})` : ""}. Bấm để xoá.`;
      hit.append(tip);
      hit.addEventListener("click", () => onEdge(l, { ask: true }));
      hit.addEventListener("mouseenter", () => light(l.id, true));
      hit.addEventListener("mouseleave", () => light(l.id, false));
      const line = document.createElementNS(NS, "path");
      line.setAttribute("d", d);
      line.setAttribute("class", "pg-edge flow pb-edge");
      line.setAttribute("marker-end", `url(#${uid}-a)`);
      g.append(hit, line);
      svg.append(g);
    }
  };
  new ResizeObserver(() => requestAnimationFrame(draw)).observe(board);
  requestAnimationFrame(() => requestAnimationFrame(draw));

  // ---------- the arrow list (short codes, × deletes at once) ----------
  const listEl = h("ul", { class: "pb-arrows-list" }, links.map((l) => h("li", {
    "data-link": l.id, title: `${titleOf(l.from_id)} → ${titleOf(l.to_id)}${l.note ? ` (${l.note})` : ""}`,
    onMouseenter: () => light(l.id, true), onMouseleave: () => light(l.id, false),
  },
    code(l.from_id), h("span", { class: "pb-ar-t" }, titleOf(l.from_id)), h("span", { class: "pb-ar-to", "aria-hidden": "true" }, "→"),
    code(l.to_id), h("span", { class: "pb-ar-t" }, titleOf(l.to_id)),
    h("button", { type: "button", class: "pb-ar-x", "aria-label": `Xoá mũi tên ${codes.get(l.from_id)} đến ${codes.get(l.to_id)}`,
      title: "Xoá mũi tên này", onClick: () => onEdge(l, { ask: false }) }, "×"))));
  const arrows = h("section", { class: "pb-arrows", "aria-label": "Danh sách mũi tên" },
    h("h4", {}, `Mũi tên (${links.length})`),
    links.length ? listEl : h("p", { class: "pb-ar-none" }, "Chưa có mũi tên. Kéo từ chấm tròn bên phải một thẻ, thả lên thẻ nên đọc sau nó."));
  function light(id, on) {
    svg.querySelector(`.pb-edge-g[data-link="${id}"]`)?.classList.toggle("hl", on);
    listEl.querySelector(`li[data-link="${id}"]`)?.classList.toggle("hl", on);
  }

  // ---------- drawing a new arrow ----------
  let drag = null;                                             // { from, x, y, temp, moved }
  const setPick = (id) => {
    pick = id;
    board.querySelectorAll(".pb-card.sel").forEach((c) => c.classList.remove("sel"));
    if (id != null) {
      board.querySelector(`.pb-card[data-book="${id}"]`)?.classList.add("sel");
      say(`Đã chọn ${codes.get(id)} “${titleOf(id)}”. Bấm cuốn nên đọc sau nó; Esc để huỷ.`);
    } else say("");
  };
  const finishLink = (from, to) => {
    setPick(null);
    if (from != null && to != null && from !== to) onLink(from, to);
  };
  board.addEventListener("pointerdown", (e) => {
    const dot = e.target.closest(".pb-dot");
    if (!dot || e.button !== 0) return;
    e.preventDefault();
    const from = Number(dot.closest(".pb-card").dataset.book);
    const s = rectOf(from);
    const temp = document.createElementNS(NS, "path");
    temp.setAttribute("class", "pg-edge pb-temp");
    temp.setAttribute("marker-end", `url(#${uid}-a)`);
    svg.append(temp);
    drag = { from, x: s.r, y: s.cy, temp, moved: false };
    board.classList.add("linking");
    board.setPointerCapture(e.pointerId);
  });
  board.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const o = board.getBoundingClientRect();
    const x = e.clientX - o.left, y = e.clientY - o.top;
    if (Math.hypot(x - drag.x, y - drag.y) > 6) drag.moved = true;
    const c = Math.max(24, Math.abs(x - drag.x) / 2);
    drag.temp.setAttribute("d", `M${drag.x},${drag.y} C${drag.x + c},${drag.y} ${x - c},${y} ${x},${y}`);
    const over = document.elementFromPoint(e.clientX, e.clientY)?.closest(".pb-card");
    board.querySelectorAll(".pb-card.target").forEach((c2) => { if (c2 !== over) c2.classList.remove("target"); });
    if (over && Number(over.dataset.book) !== drag.from) over.classList.add("target");
  });
  const endDraw = (e, cancel = false) => {
    if (!drag) return;
    const { from, temp, moved } = drag;
    drag = null;
    temp.remove();
    board.classList.remove("linking");
    board.querySelectorAll(".pb-card.target").forEach((c) => c.classList.remove("target"));
    if (cancel) return;
    if (!moved) { setPick(pick === from ? null : from); return; }     // a click on the dot: choose, then click
    const target = document.elementFromPoint(e.clientX, e.clientY)?.closest(".pb-card");
    if (target && board.contains(target)) finishLink(from, Number(target.dataset.book));
  };
  board.addEventListener("pointerup", (e) => endDraw(e));
  board.addEventListener("pointercancel", (e) => endDraw(e, true));
  board.addEventListener("click", (e) => {
    if (e.target.closest(".pb-dot, button")) return;
    const c = e.target.closest(".pb-card");
    if (!c) return;
    const id = Number(c.dataset.book);
    if (pick != null) finishLink(pick, id);
    else onOpen?.(id);
  });
  board.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { setPick(null); return; }
    if (e.key !== "Enter" && e.key !== " ") return;
    const dot = e.target.closest(".pb-dot");
    const c = e.target.closest(".pb-card");
    if (dot) { e.preventDefault(); const id = Number(c.dataset.book); setPick(pick === id ? null : id); }
    else if (c && e.target === c && pick != null) { e.preventDefault(); finishLink(pick, Number(c.dataset.book)); }
  });

  // ---------- moving cards (to a step, to a new step, to a place in a step), adding books ----------
  let dragged = null;
  const clearMarks = () => board.querySelectorAll(".drop-before, .drop-after, .over")
    .forEach((el) => el.classList.remove("drop-before", "drop-after", "over"));
  /** Where a drop at clientY lands in a step: [card to insert before | null, last card]. */
  const placeIn = (stepEl, y) => {
    const cards = [...stepEl.querySelectorAll(".pb-card")].filter((c) => c.dataset.book !== dragged);
    const before = cards.find((c) => { const r = c.getBoundingClientRect(); return y < r.top + r.height / 2; }) || null;
    return [before, cards.at(-1) || null];
  };
  const targetOf = (e) => e.target.closest?.(".pb-step, .pb-gap");
  board.addEventListener("dragstart", (e) => {
    const c = e.target.closest?.(".pb-card");
    if (!c || drag) { e.preventDefault(); return; }
    dragged = c.dataset.book;
    e.dataTransfer.setData(T_BOOK, dragged);
    e.dataTransfer.effectAllowed = "move";
    requestAnimationFrame(() => { c.classList.add("dragging"); board.classList.add("dragging"); });
  });
  board.addEventListener("dragend", (e) => {
    e.target.closest?.(".pb-card")?.classList.remove("dragging");
    board.classList.remove("dragging");
    dragged = null;
    clearMarks();
  });
  board.addEventListener("dragover", (e) => {
    const types = [...e.dataTransfer.types];
    const target = targetOf(e);
    if (!target || (!types.includes(T_BOOK) && !types.includes(T_ADD))) return;
    e.preventDefault();
    board.classList.add("dragging");
    clearMarks();
    target.classList.add("over");
    if (target.classList.contains("pb-step")) {
      const [before, last] = placeIn(target, e.clientY);
      if (before) before.classList.add("drop-before");
      else last?.classList.add("drop-after");
    }
  });
  board.addEventListener("dragleave", (e) => {
    if (!board.contains(e.relatedTarget)) { clearMarks(); if (!dragged) board.classList.remove("dragging"); }
  });
  board.addEventListener("drop", (e) => {
    const target = targetOf(e);
    if (!target) return;
    e.preventDefault();
    clearMarks();
    board.classList.remove("dragging");
    const level = target.dataset.level;
    const insert = target.classList.contains("pb-gap");
    const at = Number(insert ? target.dataset.insert : target.dataset.step);
    const [before] = insert ? [null] : placeIn(target, e.clientY);
    const beforeId = before ? Number(before.dataset.book) : null;
    const add = e.dataTransfer.getData(T_ADD);
    if (add && onAdd) { onAdd(Number(add), level, at, beforeId, insert); return; }
    const id = Number(e.dataTransfer.getData(T_BOOK));
    const book = byId.get(id);
    if (!book) return;
    if (onMove) onMove(id, level, at, beforeId, insert);
    else if ((book.level || "") !== level) onLevel(id, level);
  });

  const search = onAdd ? searchBox(inPath, opts.query || "", opts.onQuery, onAdd) : null;
  return h("div", { class: "pb-wrap" }, search, status, h("div", { class: "pb-scroll" }, board), arrows);
}

/** "Tìm sách để thêm": results can be dragged into a column or added with "+ Thêm" (keeps the book's own level). */
function searchBox(inPath, query, onQuery, onAdd) {
  const list = h("ul", { class: "pb-results" });
  const input = h("input", { type: "search", class: "pb-search", placeholder: "Tìm sách để thêm vào lộ trình (tên, tag, nội dung)…",
    value: query, "data-key": "pb-search", "aria-label": "Tìm sách để thêm" });
  const fill = () => {
    const q = fold(input.value.trim());
    const hits = q ? state.books.filter((b) => !inPath.has(b.id) && b.haystack.includes(q)).slice(0, RESULTS) : [];
    list.replaceChildren(...hits.map((b) => h("li", { class: "pb-hit-row", draggable: "true", "data-add": b.id, title: "Kéo vào một cột, hoặc bấm + Thêm" },
      h("span", { class: "pb-cover sm" }, b.cover ? h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy", draggable: "false" }) : null),
      h("span", { class: "pb-title" }, b.title),
      h("span", { class: `lvl ${b.level || "none"}` }, b.level ? LEVEL_LABELS[b.level] : "Chưa phân cấp"),
      h("button", { type: "button", class: "btn small", "aria-label": `Thêm ${b.title}`, onClick: () => onAdd(b.id, null, 0, null, false) }, "+ Thêm"))));
    if (q && !hits.length) list.append(h("li", { class: "pb-none" }, "Không có cuốn nào khớp (hoặc đã có trong lộ trình)."));
  };
  input.addEventListener("input", () => { onQuery?.(input.value); fill(); });
  list.addEventListener("dragstart", (e) => {
    const row = e.target.closest?.("[data-add]");
    if (!row) return;
    e.dataTransfer.setData(T_ADD, row.dataset.add);
    e.dataTransfer.effectAllowed = "copy";
  });
  fill();
  return h("div", { class: "pb-find" }, input, list);
}
