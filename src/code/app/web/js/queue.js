// The shared run queue (Translate + Slide, /api/queue): two lanes side by side — "Làn AI" (translate, summary, slide
// text: long, may run out of quota) and "Làn nhanh" (DOCX, PPTX, PDF…: never waits for the AI lane) — each with its
// running run and live log, its waiting runs and Stop / Resume; then the last finished runs of both.
// Polls every 2 s while something runs, every 10 s otherwise; stops when the panel leaves the page.
import { request } from "./api.js";
import { h, mount, toast } from "./utils.js";

export const qapi = {
  snapshot: () => request("GET", "/api/queue"),
  add: (run) => request("POST", "/api/queue", run),
  drop: (id) => request("DELETE", `/api/queue/${id}`),
  stop: (lane) => request("POST", "/api/queue/stop", { lane }),
  resume: (lane) => request("POST", "/api/queue/resume", { lane }),
};

const KINDS = { translate: "Dịch", slide: "Slide", pipeline: "Pipeline", term: "Thuật ngữ" };
const AI_STEPS = { translate: "3", slide: "23" };
const LANES = [
  ["ai", "Làn AI", "dịch, tóm tắt, soạn slide"],
  ["quick", "Làn nhanh", "tách, DOCX, PPTX, PDF…"],
];
const STATE = { idle: "Rảnh", running: "Đang chạy", paused: "Đang dừng chờ" };
const RESULT = { done: "Xong", failed: "Lỗi", quota: "Hết quota", stopped: "Đã dừng" };
let timer = null;
let lastDone = null;
let lastSnap = null;            // the snapshot drawn last, as JSON: an unchanged one is not drawn again
let onChange = null;            // set by renderQueue: refresh the page when a run ends
let panel = null;               // the panel drawn last (Translate and Slide each keep one in the page, one is hidden)
// What the person opened survives a repaint (every 2 s while a run goes): the "Đã xong gần đây" list and the log of
// each finished run (by run id; a run that did not end well opens its log by itself).
let doneOpen = false;
const logOpen = new Map();

/** What a run does, without its page: "X · bước 34 · chương 01, 02 · codex". */
function runText(r) {
  if (r.kind === "term") {                            // a field (or the library), the steps, how many books
    return [r.options?.scope_name || "cả thư viện", `bước ${r.steps}`, r.keys?.length ? `${r.keys.length} cuốn` : null]
      .filter(Boolean).join(" · ");
  }
  if (r.kind === "pipeline") {                        // the whole book: no step list; both models, the template
    return [r.title, r.keys?.length ? `chương ${r.keys.join(", ")}` : "cả cuốn", `dịch ${r.model}`,
      `slide ${r.options?.slide_model || "codex"}`, r.options?.template].filter(Boolean).join(" · ");
  }
  const kind = r.kind === "slide" ? "slide" : "translate";
  const has = (steps) => [...(r.steps || "")].some((s) => steps.includes(s));
  return [r.title, `bước ${r.steps}`, r.keys?.length ? `chương ${r.keys.join(", ")}` : "cả cuốn",
    has(AI_STEPS[kind]) ? r.model : null, kind === "slide" && has("34") ? r.options?.template : null]   // template: steps 3, 4
    .filter(Boolean).join(" · ");
}

/** One line for a run: "Dịch · X · bước 34 · chương 01, 02 · codex" / "Slide · X · bước 45 · chương 03 · base_red". */
export function runName(r) {
  return `${KINDS[r.kind] || KINDS.translate} · ${runText(r)}`;
}

const runLabel = (r) => [h("span", { class: `q-kind ${KINDS[r.kind] ? r.kind : "translate"}` }, KINDS[r.kind] || KINDS.translate),
  " ", runText(r)];

async function act(call, el) {
  try {
    paint(el, await call());
  } catch (err) {
    toast(err.message, { error: true });
  }
}

function laneBox(el, snap, [name, title, sub]) {
  const lane = snap.lanes[name];
  const cur = lane.current;
  const quota = lane.state === "paused" && snap.done.find((d) => d.lane === name)?.result === "quota";
  return h("div", { class: `q-lane ${lane.state}` },
    h("div", { class: "tr-q-head" },
      h("strong", {}, title), h("span", { class: "muted q-sub" }, sub),
      h("span", { class: `tr-q-state ${lane.state}` }, STATE[lane.state]),
      lane.state === "paused" ? h("button", { type: "button", class: "btn small primary",
        onClick: () => act(() => qapi.resume(name), el) }, "Chạy tiếp") : null,
      cur ? h("button", { type: "button", class: "btn small", title: "Tắt lượt đang chạy (cả process con) và dừng làn này",
        onClick: () => act(() => qapi.stop(name), el) }, "Dừng") : null),
    quota ? h("p", { class: "tr-q-note" }, "Hết quota. Bấm Chạy tiếp khi quota hồi; chương đang dở sẽ được làm lại.") : null,
    lane.held ? h("p", { class: "tr-q-note" }, "Đang chờ: cuốn này đang chạy ở làn kia.") : null,
    cur ? h("div", { class: "tr-q-cur" },
      h("div", { class: "tr-q-run" }, runLabel(cur), h("span", { class: "muted" }, ` · bắt đầu ${cur.started}, ${cur.elapsed} giây`)),
      h("pre", { class: "tr-log", dataset: { lane: name } }, cur.lines.length ? cur.lines.join("\n") : "…")) : null,
    lane.waiting.length ? h("ol", { class: "tr-q-list" }, lane.waiting.map((r) => h("li", {},
      h("span", {}, runLabel(r)),
      h("button", { type: "button", class: "btn ghost small", onClick: () => act(() => qapi.drop(r.id), el) }, "Bỏ")))) : null,
    !cur && !lane.waiting.length ? h("p", { class: "muted q-empty" }, "Không có lượt nào.") : null);
}

/** How a finished run ended. A pipeline run that stopped to wait for review exits 0 ("done") by contract: it reads
 * "Chờ duyệt". */
export function resultText(d) {
  if (d.result === "done" && (d.lines || []).some((l) => l.includes("[CHỜ DUYỆT]"))) return "Chờ duyệt";
  return RESULT[d.result] || d.result;
}

/** The log of a finished run, folded; open by itself when the run did not end well, then as the person left it. */
function doneLog(d) {
  if (!d.lines?.length) return null;
  const pre = h("pre", { class: "tr-log small", dataset: { run: d.id } }, d.lines.join("\n"));
  const box = h("details", { class: "q-runlog", open: logOpen.get(d.id) ?? d.result !== "done" },
    h("summary", {}, `Log (${d.lines.length} dòng cuối)`), pre);
  // "toggle" also fires for a box drawn open; only a real opening jumps to the last lines (a repaint keeps the scroll)
  box.addEventListener("toggle", () => {
    if (box.open && logOpen.get(d.id) !== true) pre.scrollTop = pre.scrollHeight;
    logOpen.set(d.id, box.open);
  });
  return box;
}

function paint(el, snap) {
  const finished = snap.done[0] ? `${snap.done[0].id}:${snap.done[0].result}` : "";
  if (lastDone !== null && finished !== lastDone) onChange?.(snap);        // a run ended: chapter marks changed
  lastDone = finished;
  const busy = Object.values(snap.lanes).some((l) => l.state === "running");
  const json = JSON.stringify(snap);
  if (json === lastSnap && el.firstChild) { schedule(el, busy ? 2000 : 10000); return; }   // nothing new: leave the panel as it is
  lastSnap = json;
  const atEnd = {}, scrolled = {};
  for (const log of el.querySelectorAll(".tr-log[data-lane]")) {
    atEnd[log.dataset.lane] = log.scrollTop + log.clientHeight >= log.scrollHeight - 8;
  }
  for (const log of el.querySelectorAll(".tr-log[data-run]")) scrolled[log.dataset.run] = log.scrollTop;
  for (const id of logOpen.keys()) if (!snap.done.some((d) => d.id === id)) logOpen.delete(id);
  const done = snap.done.length ? h("details", { class: "tr-q-done", open: doneOpen },
    h("summary", {}, `Đã xong gần đây (${snap.done.length})`),
    h("ul", {}, snap.done.map((d) => h("li", {},
      h("span", { class: `tr-res ${d.result}` }, resultText(d)), " ", runLabel(d),
      h("span", { class: "muted" }, ` · ${d.elapsed} giây`),
      doneLog(d))))) : null;
  done?.addEventListener("toggle", () => { doneOpen = done.open; });
  mount(el,
    h("div", { class: "q-top" }, h("strong", {}, "Hàng đợi"), h("span", { class: "muted" }, "chung cho Translate, Slide, Pipeline và Thuật ngữ")),
    h("div", { class: "q-lanes" }, LANES.map((lane) => laneBox(el, snap, lane))),
    done);
  for (const log of el.querySelectorAll(".tr-log[data-lane]")) {
    if (atEnd[log.dataset.lane] !== false) log.scrollTop = log.scrollHeight;
  }
  for (const log of el.querySelectorAll(".tr-log[data-run]")) {
    log.scrollTop = scrolled[log.dataset.run] ?? log.scrollHeight;          // a log shown the first time starts at its end
  }
  schedule(el, busy ? 2000 : 10000);
}

function schedule(el, ms) {
  clearTimeout(timer);
  timer = setTimeout(async () => {
    if (!el.isConnected) return;                      // panel left the page: stop polling
    let snap;
    try { snap = await qapi.snapshot(); } catch { if (el === panel) schedule(el, 10000); return; }
    if (el !== panel) return;                         // another page's panel took over meanwhile: it polls itself
    paint(el, snap);
  }, ms);
}

/** Show the queue in `el` (a `.tr-queue` section); `onRunEnd(snapshot)` runs when a run finishes. */
export async function renderQueue(el, onRunEnd) {
  lastDone = null;
  lastSnap = null;
  onChange = onRunEnd;
  panel = el;
  try {
    paint(el, await qapi.snapshot());
  } catch (err) {
    mount(el, h("p", { class: "muted" }, `Không đọc được hàng đợi: ${err.message}`));
  }
}

/** Add a run (`{kind, year, title, steps, keys, model, options}`) and repaint the queue panel if it is on the page. */
export async function addRun(run) {
  const snap = await qapi.add(run);
  // Only the panel on screen: the other page's panel stays in the DOM while hidden, and painting it would move the
  // polling there (the visible panel would stop updating).
  if (panel?.isConnected && !panel.closest("[hidden]")) paint(panel, snap);
  return snap;
}
