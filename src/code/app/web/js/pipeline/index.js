// The Pipeline area (design guide/pipeline/step/17_app_pipeline.md): take one book from the library to slides in one
// run. Pick a book (a library book without a translate folder gets one, with chapters suggested from its table of
// contents), check the chapter split (edited in Translate), set every option in one place, "Chạy cả cuốn" queues one
// run of kind "pipeline" (pipeline/run.py: translate 1-4 → review or not → slide 1-5). The progress table reads the
// Translate and Slide book details; it is read again every 5 s while this book has a run in the queue.
import { bookHero } from "../parts/bookHero.js";
import { hero, statChip } from "../shell/hero.js";
import { go, showArea } from "../shell/app.js";
import { addRun, qapi, watchQueue } from "../queue.js";
import { setState, state } from "../store.js";
import { sapi } from "../slide/api.js";
import { MODELS, tapi } from "../translate/api.js";
import { openTranslateBook } from "../translate/index.js";
import { fold, h, mount, storage, toast } from "../utils.js";
import { COLUMNS, blockReason, defaultsFrom, pickedKeys, runFor, stageRows, stageSummary, waitingReview } from "./status.js";

const MAX = 40;
let pick = storage.get("pipelineBook", null);          // {year, title} of the book on screen, null = the picker
let query = "";
let timer = null;
let token = 0;                                         // the newest render; an older one still loading draws nothing
const forms = new Map();                               // "year/title" -> the form as last set (kept across redraws)

export function renderPipeline(el) {
  clearInterval(timer);
  token += 1;
  if (pick) renderBook(el);
  else renderPicker(el);
}

function choose(el, next) {
  pick = next;
  storage.set("pipelineBook", next);
  window.scrollTo({ top: 0 });
  renderPipeline(el);
}

const toTranslate = (year, title) => {
  openTranslateBook(year, title, "process");
  showArea("translate", "proc");
};

// ---------- picker ----------

async function renderPicker(el) {
  const mine = token;
  let made = [];
  try {
    made = await tapi.books();
  } catch (err) {
    toast(err.message, { error: true });
  }
  if (mine !== token) return;                          // a book was opened meanwhile
  const byStem = new Map(made.filter((b) => !b.error).map((b) => [b.stem, b]));
  const list = h("div", { class: "pl-list" });
  const search = h("input", { type: "search", class: "gr-search", placeholder: "Tìm sách trong thư viện…", value: query,
    autocomplete: "off", "aria-label": "Tìm sách" });

  const open = async (book, fmt, button) => {
    const have = byStem.get(book.stem);
    if (have) return choose(el, { year: have.year, title: have.title });
    if (button.disabled) return;
    button.disabled = true;                                      // one folder, one toast: no double click
    try {
      const d = await tapi.create(book.stem, fmt);               // translate folder + chapters suggested from the TOC
      toast(`Đã tạo thư mục dịch cho ${d.title} (${d.chapters.length} chương gợi ý).`);
      choose(el, { year: d.year, title: d.title });
    } catch (err) {
      toast(err.message, { error: true });
      button.disabled = false;
    }
  };
  const paint = () => {
    const q = fold(query.trim());
    const books = state.books.filter((b) => !q || fold(`${b.title} ${b.stem}`).includes(q)).slice(0, MAX);
    mount(list, books.length ? books.map((b) => {
      const have = byStem.get(b.stem);
      return h("div", { class: "pl-row" },
        b.cover ? h("img", { src: `/covers/${b.cover}`, alt: "", loading: "lazy" }) : h("span", { class: "pl-nocover" }),
        h("div", { class: "pl-name" }, h("strong", {}, b.title), h("span", { class: "muted" }, b.year || "không rõ năm"),
          have ? h("span", { class: "tr-tag" }, `đã có bản dịch · ${have.counts?.md ?? 0}/${have.chapters} chương đã dịch`) : null),
        h("div", { class: "pl-fmt" }, have
          ? h("button", { type: "button", class: "btn small", onClick: (e) => open(b, have.kind, e.currentTarget) },
            `Mở (${String(have.kind).toUpperCase()})`)
          : ["pdf", "epub"].filter((f) => b.formats.has(f)).map((f) =>
            h("button", { type: "button", class: "btn small", onClick: (e) => open(b, f, e.currentTarget) }, f.toUpperCase()))));
    }) : h("p", { class: "muted" }, state.books.length ? "Không có cuốn nào khớp." : "Thư viện chưa có sách."));
  };
  search.addEventListener("input", () => { query = search.value; paint(); });
  mount(el,
    hero({ icon: "play", title: "Chạy trọn một cuốn", lead: "Chọn một cuốn trong thư viện, xem lại chia chương, đặt tuỳ chọn ở một chỗ rồi bấm một lần: dịch, duyệt (hoặc không), tạo slide và PDF.",
      stats: [statChip(state.books.length, "cuốn trong thư viện", "book")] }),
    h("div", { class: "pl-bar" }, search,
      h("p", { class: "muted pl-new" }, "Sách mới: bỏ file vào ", h("code", {}, "BOOKS/adds"), " rồi chạy “Xử lý sách mới” ở ",
        h("button", { type: "button", class: "btn ghost small", onClick: () => go("aingest") },
          "Management › Sách mới"))),
    list);
  list.id = "r-pbook";
  paint();
  search.focus();
}

// ---------- one book ----------

async function renderBook(el) {
  const { year, title } = pick;
  const mine = token;
  const stale = () => mine !== token;                  // "Chọn sách khác" or another book was asked for meanwhile
  mount(el, h("p", { class: "muted" }, "Đang tải…"));
  let tdet, sdet;
  try {
    [tdet, sdet] = await Promise.all([tapi.book(year, title), sapi.book(year, title)]);
  } catch (err) {
    if (stale()) return;
    toast(err.message, { error: true });
    return choose(el, null);
  }
  if (stale()) return;
  const id = `${year}/${title}`;
  if (!forms.has(id)) forms.set(id, { ...defaultsFrom(tdet.options || {}, sdet.templates, sdet.template), all: true, keys: [] });
  const form = forms.get(id);
  form.keys = pickedKeys({ all: false, keys: form.keys }, tdet.chapters);   // ticks on chapters split away are dropped
  const pdfBook = tdet.kind === "pdf";

  // --- 1. chapters ---
  const chapters = h("details", { class: "pl-chapters" },
    h("summary", {}, `${tdet.chapters.length} chương`),
    h("ol", {}, tdet.chapters.map((c) => h("li", {}, h("span", { class: "acc-chap-key" }, c.key), " ",
      c.title || h("span", { class: "muted" }, "(không có tên)"),
      h("span", { class: "muted" }, c.pages ? `  trang ${c.pages[0]}–${c.pages[1]}` : c.spine != null ? `  spine ${[].concat(c.spine).join("–")}` : "")))));

  // --- 2. which chapters ---
  const picks = h("div", { class: "pl-picks", hidden: form.all });
  for (const c of tdet.chapters) {
    const box = h("input", { type: "checkbox", checked: form.keys.includes(c.key) });
    box.addEventListener("change", () => {
      form.keys = box.checked ? [...new Set([...form.keys, c.key])] : form.keys.filter((k) => k !== c.key);
      paintRun();
      paintProgress();
    });
    picks.append(h("label", { class: "pl-pick", title: c.title || c.key }, box, h("span", { class: "acc-chap-key" }, c.key),
      h("span", { class: "pl-pick-title" }, c.title || "")));
  }
  const radio = (name, value, label, on, onPick) => {
    const r = h("input", { type: "radio", name, value, checked: on });
    r.addEventListener("change", () => { if (r.checked) onPick(value); });
    return h("label", { class: "pl-radio" }, r, label);
  };
  const scope = h("div", { class: "pl-line" },
    radio(`pl-all-${id}`, "all", "Tất cả", form.all, () => { form.all = true; picks.hidden = true; paintRun(); paintProgress(); }),
    radio(`pl-all-${id}`, "pick", "Chọn chương…", !form.all, () => { form.all = false; picks.hidden = false; paintRun(); paintProgress(); }));

  // --- 3. options ---
  const select = (key, items, label, aria = label) => {
    const s = h("select", { "aria-label": aria }, items.map((v) => h("option", { value: v, selected: String(v) === String(form[key]) }, v)));
    s.addEventListener("change", () => { form[key] = key === "columns" ? Number(s.value) : s.value; });
    return h("label", { class: "pl-field" }, h("span", {}, label), s);
  };
  const check = (key, label) => {
    const c = h("input", { type: "checkbox", checked: form[key] });
    c.addEventListener("change", () => { form[key] = c.checked; });
    return h("label", { class: "pl-check" }, c, label);
  };
  const options = h("div", { class: "pl-options" },
    h("div", { class: "pl-opt" }, h("strong", {}, "Dịch"), select("model", MODELS, "Model", "Model dịch"),
      pdfBook ? select("columns", [1, 2, 3, 4], "Số cột") : null, pdfBook ? check("ocr", "OCR (PDF ảnh)") : null),
    h("div", { class: "pl-opt" }, h("strong", {}, "Duyệt"),
      radio(`pl-review-${id}`, "skip", "Không chờ: làm slide từ DOCX", form.review === "skip", (v) => { form.review = v; paintProgress(); }),
      radio(`pl-review-${id}`, "wait", "Chờ tôi duyệt rồi mới làm slide", form.review === "wait", (v) => { form.review = v; paintProgress(); })),
    h("div", { class: "pl-opt" }, h("strong", {}, "Slide"), select("slide_model", MODELS, "Model", "Model slide"),
      select("template", sdet.templates, "Template"), check("pdf", "Xuất PDF")));

  // --- run ---
  const runBtn = h("button", { type: "button", class: "btn primary", disabled: true }, "Chạy cả cuốn");
  const runNote = h("span", { class: "muted pl-runnote" });
  let snap = null;
  let ready = false;                                   // the queue was read at least once
  const keysNow = () => pickedKeys(form, tdet.chapters);
  const why = () => blockReason(form, tdet.chapters, runFor(snap, year, title), ready);
  function paintRun() {
    const reason = why();
    runBtn.disabled = Boolean(reason);
    runNote.textContent = reason;
  }
  runBtn.addEventListener("click", async () => {
    if (why()) return paintRun();                      // never "the whole book" from an empty pick
    const keys = keysNow();
    const what = keys.length ? `${keys.length} chương` : `cả ${tdet.chapters.length} chương`;
    const ok = confirm(`Chạy Pipeline cho ${title} (${what})?\n\nDịch bằng ${form.model}, slide bằng ${form.slide_model}` +
      `${form.pdf ? ", xuất PDF" : ""}; ${form.review === "wait" ? "dừng chờ bạn duyệt trước khi làm slide" : "không chờ duyệt"}.\n` +
      "Bước dịch và soạn slide gọi AI, có thể mất nhiều giờ. Phần đã có được bỏ qua, không làm lại.");
    if (!ok) return;
    const opts = { review: form.review, slide_model: form.slide_model, template: form.template, pdf: form.pdf };
    if (pdfBook) Object.assign(opts, { columns: form.columns, ocr: form.ocr });
    runBtn.disabled = true;
    try {
      snap = await addRun({ kind: "pipeline", year, title, steps: "all", keys, model: form.model, options: opts });
      toast("Đã xếp lượt Pipeline (làn AI). Tiến độ cập nhật trên trang này.");
    } catch (err) {
      toast(err.message, { error: true });
    }
    paintRun();
  });

  // --- progress ---
  const summary = h("p", { class: "pl-summary" });
  const wait = h("div", { class: "pl-wait", hidden: true });
  const table = h("div", { class: "tr-table-wrap" });
  let rows = stageRows(tdet.chapters, sdet.chapters);
  function paintProgress() {
    summary.textContent = stageSummary(rows);
    const waiting = form.review === "wait" ? waitingReview(rows, keysNow()) : [];
    wait.hidden = !waiting.length;
    mount(wait, h("span", {}, `Chờ duyệt: ${waiting.length} chương (${waiting.slice(0, 8).join(", ")}${waiting.length > 8 ? "…" : ""}). Duyệt xong bấm Chạy cả cuốn lại: phần đã xong được bỏ qua.`),
      h("button", { type: "button", class: "btn small", onClick: () => toTranslate(year, title) }, "Duyệt ở Translate"));
    mount(table, h("table", { class: "tr-table pl-table" },
      h("thead", {}, h("tr", {}, h("th", {}, "Chương"), COLUMNS.map(([, label]) => h("th", { class: "pl-c" }, label)))),
      h("tbody", {}, rows.map((r) => h("tr", {},
        h("td", { class: "pl-ch" }, h("span", { class: "acc-chap-key" }, r.key), " ", r.title || ""),
        COLUMNS.map(([k]) => h("td", { class: `pl-c${r.cells[k] ? " on" : ""}` }, r.cells[k] ? "✓" : "–")))))));
  }
  /** Read the queue; the book's files too when `books` (a run of it is live, or one just ended). */
  async function refresh(books = true) {
    try {
      snap = await qapi.snapshot();
      ready = true;
      if (books) {
        const [t2, s2] = await Promise.all([tapi.book(year, title), sapi.book(year, title)]);
        tdet = t2;
        rows = stageRows(t2.chapters, s2.chapters);
      }
    } catch { /* keep what is on screen */ }
    if (stale()) return;
    paintProgress();
    paintRun();
  }

  const queue = h("section", { class: "tr-queue", "aria-label": "Hàng đợi" });
  mount(el,
    h("div", { class: "tr-book-head" }, bookHero({ stem: tdet.stem, title, lead: `${year}, ${tdet.kind.toUpperCase()}`,
      stats: [statChip(tdet.chapters.length, "chương", "list"), statChip(tdet.chapters.filter((c) => c.steps?.md).length, "đã dịch", "lang"),
        statChip(tdet.chapters.filter((c) => c.steps?.done).length, "đã duyệt", "check")],
      back: ["Chọn sách khác", () => choose(el, null)] }),
      tdet.source_ok ? null : h("p", { class: "tr-warn" }, "Không thấy file sách gốc. Chương nào chưa tách (bước 1) sẽ báo lỗi; " +
        "phần đã tách vẫn dịch và làm slide được. Sửa source trong book.toml nếu file đã chuyển chỗ.")),
    h("ol", { class: "pl-steps" },
      h("li", {}, h("h2", {}, "Chia chương"), h("div", { class: "pl-line" }, chapters,
        h("button", { type: "button", class: "btn ghost small", title: "Mở thẻ Xử lý của cuốn này, bấm Chia chương để sửa",
          onClick: () => toTranslate(year, title) }, "Sửa ở Translate"))),
      h("li", { id: "r-pbook" }, h("h2", {}, "Chương chạy"), scope, picks),
      h("li", {}, h("h2", {}, "Tuỳ chọn"), options),
      h("li", { id: "r-prun" }, h("h2", {}, "Chạy"), h("div", { class: "pl-line" }, runBtn, runNote))),
    h("section", { class: "pl-progress", id: "r-pprog", "aria-label": "Tiến độ" }, h("h2", {}, "Tiến độ"), summary, wait, table),
    queue);
  paintProgress();
  paintRun();
  watchQueue(queue, () => refresh());
  await refresh();
  if (stale()) return;                                 // a newer render owns the timer
  timer = setInterval(() => {
    if (!el.isConnected || el.closest("[hidden]") || document.hidden || stale()) return;
    refresh(Boolean(runFor(snap, year, title)));       // the queue every tick (runs added elsewhere), files while live
  }, 5000);
}
