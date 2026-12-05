// Tab Xử lý: pick a field (or some of its books), queue steps 1-2 (trích Index + gộp, no AI) on the shared queue as
// one run of kind "term" — only one Terminology run at a time —, follow it in the queue panel, read the change log.
import { addRun, qapi, watchQueue } from "../queue.js";
import { runFor } from "../pipeline/status.js";
import { h, mount, storage, toast } from "../utils.js";
import { termApi } from "./api.js";
import { runPayload } from "./status.js";

let field = storage.get("termField", "");
let picked = new Set();
let logQuery = "";

export async function renderProcess(el) {
  const left = h("section", { class: "tm-col tm-proc", id: "r-mrun" });
  const right = h("aside", { class: "tm-col tm-proc-side" });
  mount(el, h("div", { class: "tm-process" }, left, right));
  const queue = h("div", { class: "tm-queue" });
  const log = h("div", { class: "tm-log", id: "r-mchg" });
  mount(right, h("h3", {}, "Hàng đợi"), queue, h("h3", {}, "Nhật ký thay đổi"), log);
  watchQueue(queue, () => { paintLeft(left); paintLog(log); });
  paintLog(log);
  await paintLeft(left);
}

async function paintLeft(box) {
  let fields = [];
  let books = [];
  try {
    [fields, books] = await Promise.all([termApi.fields(), termApi.books(field || undefined)]);
  } catch (err) {
    toast(err.message, { error: true });
  }
  const name = fields.find((f) => String(f.id) === String(field))?.name || "";
  picked = new Set([...picked].filter((s) => books.some((b) => b.stem === s)));
  const sel = h("select", { "aria-label": "Lĩnh vực" }, h("option", { value: "" }, "Cả thư viện"),
    fields.filter((f) => f.books > 0).map((f) => h("option", { value: f.id, selected: String(f.id) === String(field) },
      `${"  ".repeat(f.depth - 1)}${f.name} (${f.books})`)));
  sel.addEventListener("change", () => { field = sel.value; storage.set("termField", field); picked = new Set(); paintLeft(box); });
  const run = h("button", { type: "button", class: "btn primary", disabled: true }, "Chạy bước 1–2");
  const note = h("span", { class: "muted" });
  const paintRun = async () => {
    let live = null;
    try { live = runFor(await qapi.snapshot(), "terms", "Thuật ngữ"); } catch { /* queue unreadable: keep the button */ }
    run.disabled = Boolean(live) || !books.length;
    note.textContent = live ? "Đang có một lượt Thuật ngữ trong hàng đợi." : picked.size
      ? `${picked.size} cuốn được chọn` : `${books.length} cuốn của ${name || "cả thư viện"}`;
  };
  run.addEventListener("click", async () => {
    const stems = picked.size ? [...picked] : [];
    const what = stems.length ? `${stems.length} cuốn` : `${books.length} cuốn của ${name || "cả thư viện"}`;
    if (!confirm(`Trích Index và gộp thuật ngữ cho ${what}? Không gọi AI.`)) return;
    try {
      await addRun(runPayload(field ? Number(field) : null, name, stems));
      toast("Đã xếp lượt Thuật ngữ vào hàng đợi");
    } catch (err) {
      toast(err.message, { error: true });
    }
    paintRun();
  });
  const rows = books.map((b) => {
    const tick = h("input", { type: "checkbox", checked: picked.has(b.stem), "aria-label": b.title });
    tick.addEventListener("change", () => { if (tick.checked) picked.add(b.stem); else picked.delete(b.stem); paintRun(); });
    return h("label", { class: "tm-pickrow" }, tick, h("span", { class: "tm-book-title" }, b.title),
      h("span", { class: `tm-idx ${b.index ? "ok" : b.txt ? "txt" : "none"}` },
        b.index ? `Index ${b.index} · ${b.entries} mục` : b.txt ? "có index .txt (chưa trích)" : "chưa trích"),
      b.notes ? h("span", { class: "muted" }, `sổ ${b.notes}`) : "");
  });
  mount(box,
    h("div", { class: "tm-proc-bar" }, sel, run, note),
    h("p", { class: "muted tm-hint" }, "Bước 1 đọc mục Index của từng cuốn (cuốn không có Index: dán chữ của mục Index vào ",
      h("code", {}, "data/terminology/index/<tên cuốn>.txt"), "). Bước 2 gộp với mọi sổ tay vào terminology.db. ",
      "Không chọn cuốn nào = chạy cả lĩnh vực."),
    h("div", { class: "tm-proc-tools" },
      h("button", { type: "button", class: "btn small", onClick: () => { picked = new Set(books.map((b) => b.stem)); paintLeft(box); } }, "Chọn hết"),
      h("button", { type: "button", class: "btn small", onClick: () => { picked = new Set(); paintLeft(box); } }, "Bỏ chọn")),
    h("div", { class: "tm-picks" }, rows));
  paintRun();
}

async function paintLog(box) {
  const search = h("input", { type: "search", class: "tm-search", placeholder: "Lọc nhật ký (sách, thuật ngữ, GỘP, XOÁ…)", value: logQuery });
  const lines = h("pre", { class: "tm-loglines" });
  let timer = null;
  const load = async () => {
    try {
      const got = await termApi.log(logQuery);
      lines.textContent = got.length ? got.join("\n") : "Chưa có thay đổi nào.";
    } catch (err) {
      lines.textContent = err.message;
    }
  };
  search.addEventListener("input", () => { logQuery = search.value; clearTimeout(timer); timer = setTimeout(load, 250); });
  mount(box, search, lines);
  await load();
}
