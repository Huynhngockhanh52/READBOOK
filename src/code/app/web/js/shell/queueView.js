// Drawing the shared queue (/api/queue snapshot) for the bottom dock and the monitor page: one table (Làn AI, then
// Làn nhanh: the running run, the waiting runs, the last finished ones) and a log view of any run.
import { KIND_LABELS, qapi, resultText, runText } from "../queue.js";
import { h, toast } from "../utils.js";

const LANES = [["ai", "Làn AI", "Claude, Codex, Gemini: dịch, tóm tắt, soạn slide. Mỗi lúc một lượt."], ["quick", "Làn nhanh", "Không gọi AI: tách, DOCX, PPTX, PDF, Thuật ngữ bước 1–2."]];
const STATE = { idle: "Rảnh", running: "Đang chạy", paused: "Đang dừng chờ" };
const BAD = /\[(LỖI|LOI|ERROR|CẢNH BÁO|CANH BAO|WARN)|Traceback|Error:|Exception/i;
export const kindOf = (r) => (KIND_LABELS[r.kind] ? r.kind : "translate");
export const isBad = (line) => BAD.test(line);

async function act(call, after) {
  try { after(await call()); } catch (err) { toast(err.message, { error: true }); }
}

/** The queue table. opts: {onSnap(snap) after an action, onPick(run) to show a run's log, picked: run id, doneMax} */
export function queueTable(snap, { onSnap = () => {}, onPick = null, picked = null, doneMax = 6 } = {}) {
  const head = h("div", { class: "dk-qhead" }, h("span"), h("span", {}, "Loại"), h("span", {}, "Việc"), h("span", {}, "Tiến độ"), h("span", {}, "Trạng thái"), h("span", {}, "Thời gian"), h("span"));
  const row = (r, cls, cells) => h("div", { class: `dk-qr ${cls}${onPick ? " pick" : ""}${picked != null && picked === r.id ? " sel" : ""}`, style: `--kc:var(--q-${kindOf(r)})`,
    onClick: onPick ? (e) => { if (!e.target.closest("button")) onPick(r); } : null }, cells);
  const pill = (r) => h("span", { class: "dk-qk" }, KIND_LABELS[r.kind] || KIND_LABELS.translate);
  const name = (r, sub) => h("span", { class: "dk-qt" }, h("b", {}, r.title || runText(r)), h("small", {}, sub || runText(r)));
  const parts = [head];
  for (const [key, title, note] of LANES) {
    const lane = snap.lanes[key];
    parts.push(h("div", { class: `dk-lane ${lane.state}` }, h("b", {}, title), h("span", { class: "dk-lane-state" }, STATE[lane.state] || lane.state), h("span", { class: "dk-note" }, note),
      lane.held ? h("span", { class: "dk-note warn" }, "Đang chờ: cuốn này đang chạy ở làn kia.") : null,
      h("span", { class: "rb-grow" }),
      lane.state === "paused" ? h("button", { type: "button", class: "btn small primary", onClick: () => act(() => qapi.resume(key), onSnap) }, "Chạy tiếp") : null,
      lane.current ? h("button", { type: "button", class: "btn small dk-stop", title: "Tắt lượt đang chạy và dừng làn này", onClick: () => act(() => qapi.stop(key), onSnap) }, "Dừng") : null));
    const cur = lane.current;
    if (cur) {
      const last = [...(cur.lines || [])].reverse().find((l) => l.trim()) || "…";
      parts.push(row(cur, "running", [h("span"), pill(cur), name(cur), h("span", { class: "dk-qp" }, h("span", { class: "dk-track" }, h("i", { class: "run" })), h("small", { class: "dk-step" }, last)),
        h("span", { class: "dk-qs" }, h("i"), "Đang chạy"), h("span", { class: "dk-qtime" }, `${cur.started} · ${cur.elapsed}s`), h("span")]));
    }
    lane.waiting.forEach((r, i) => parts.push(row(r, "wait", [h("span", { class: "dk-qn" }, String(i + 1)), pill(r), name(r), h("span", { class: "dk-qp" }, h("span", { class: "dk-track" }), h("small", { class: "dk-step" }, "chờ lượt")),
      h("span", { class: "dk-qs" }, h("i"), "Chờ"), h("span"), h("span", { class: "dk-qa" }, h("button", { type: "button", class: "btn small ghost", onClick: () => act(() => qapi.drop(r.id), onSnap) }, "Bỏ"))])));
    if (!cur && !lane.waiting.length) parts.push(h("p", { class: "dk-empty" }, "Không có lượt nào."));
  }
  const done = snap.done.slice(0, doneMax);
  if (done.length) {
    parts.push(h("div", { class: "dk-lane done" }, h("b", {}, "Đã xong gần đây"), h("span", { class: "dk-note" }, `${snap.done.length} lượt`)));
    for (const d of done) parts.push(row(d, `done ${d.result}`, [h("span"), pill(d), name(d), h("span", { class: "dk-qp" }, h("span", { class: "dk-track" }, h("i", { class: d.result }))),
      h("span", { class: "dk-qs" }, h("i"), resultText(d)), h("span", { class: "dk-qtime" }, `${d.elapsed}s`),
      h("span", { class: "dk-qa" }, onPick ? h("button", { type: "button", class: "btn small ghost", onClick: () => onPick(d) }, "Xem log") : null)]));
  }
  return h("div", { class: "dk-qtable" }, parts);
}

/** Every run that has a log: the running ones first, then the finished ones. */
export function logRuns(snap) {
  return [...LANES.map(([k]) => snap.lanes[k].current).filter(Boolean), ...snap.done.filter((d) => d.lines?.length)];
}

/** Log lines of one run, filtered ("all" | "bad") and searched. */
export function logLines(run, { filter = "all", query = "" } = {}) {
  const q = query.trim().toLowerCase();
  return (run?.lines || []).filter((l) => (filter !== "bad" || isBad(l)) && (!q || l.toLowerCase().includes(q)));
}
export const runLabel = (r) => `${KIND_LABELS[r.kind] || KIND_LABELS.translate} · ${r.title || runText(r)}${r.result ? ` · ${resultText(r)}` : " · đang chạy"}`;
