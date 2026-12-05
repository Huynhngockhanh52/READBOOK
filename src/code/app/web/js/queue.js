// The shared run queue (/api/queue): the API, how a run is named, and who is told when a run ends.
// The queue itself is shown by the bottom dock (shell/dock.js, shell/queueView.js); pages only add runs (addRun) and
// ask to be told when one finishes (watchQueue), e.g. to redraw their chapter marks.
import { request } from "./api.js";

export const qapi = {
  snapshot: () => request("GET", "/api/queue"),
  add: (run) => request("POST", "/api/queue", run),
  drop: (id) => request("DELETE", `/api/queue/${id}`),
  stop: (lane) => request("POST", "/api/queue/stop", { lane }),
  resume: (lane) => request("POST", "/api/queue/resume", { lane }),
};

const KINDS = { translate: "Dịch", slide: "Slide", pipeline: "Pipeline", term: "Thuật ngữ" };
const AI_STEPS = { translate: "3", slide: "23" };
const RESULT = { done: "Xong", failed: "Lỗi", quota: "Hết quota", stopped: "Đã dừng" };
export const KIND_LABELS = KINDS;

/** What a run does, without its page: "X · bước 34 · chương 01, 02 · codex". */
export function runText(r) {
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

/** One line for a run: "Dịch · X · bước 34 · chương 01, 02 · codex". */
export function runName(r) {
  return `${KINDS[r.kind] || KINDS.translate} · ${runText(r)}`;
}

/** How a finished run ended. A pipeline run that stopped to wait for review exits 0 ("done") by contract: it reads
 * "Chờ duyệt". */
export function resultText(d) {
  if (d.result === "done" && (d.lines || []).some((l) => l.includes("[CHỜ DUYỆT]"))) return "Chờ duyệt";
  return RESULT[d.result] || d.result;
}

const watchers = new Set();
const changeHooks = new Set();

/** The page's `el` (kept in the DOM, hidden) wants `onRunEnd(snapshot)` when a run finishes; dropped once `el` leaves. */
export function watchQueue(el, onRunEnd) {
  el.hidden = true;
  watchers.add({ el, onRunEnd });
}

/** Called by the dock when a run finished. */
export function emitRunEnd(snap) {
  for (const w of [...watchers]) {
    if (!w.el.isConnected) { watchers.delete(w); continue; }
    try { w.onRunEnd?.(snap); } catch (err) { console.error(err); }
  }
}

/** The dock subscribes: a new snapshot right after a run was added. */
export const onQueueChange = (fn) => changeHooks.add(fn);

/** Add a run (`{kind, year, title, steps, keys, model, options}`); the dock shows it at once. */
export async function addRun(run) {
  const snap = await qapi.add(run);
  changeHooks.forEach((fn) => fn(snap));
  return snap;
}
