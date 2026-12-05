// "Hàng đợi và nhật ký" on a page of its own (area `monitor` of every module with the dock): the queue table full
// width, then a large log with run picker, filter and search. "Thu về thanh đáy" goes back to the page you came from.
import { h, mount } from "../utils.js";
import { currentNav, go, showArea } from "./app.js";
import { latestSnap, onSnap } from "./dock.js";
import { hero, statChip } from "./hero.js";
import { ico } from "./icons.js";
import { isBad, logLines, logRuns, queueTable, runLabel } from "./queueView.js";

const ui = { run: null, filter: "all", query: "" };
let root = null, from = null;

export function renderMonitor(el, mod, came) {
  root = el;
  from = came;
  const snap = latestSnap();
  const lanes = snap ? Object.values(snap.lanes) : [];
  const n = (f) => lanes.reduce((a, l) => a + f(l), 0);
  mount(el,
    hero({ icon: "queue", title: "Hàng đợi và nhật ký", lead: "Mọi lượt chạy của Translate, Slide, Pipeline, Terminology. Bấm một lượt để xem nhật ký của nó bên dưới.",
      stats: snap ? [statChip(n((l) => (l.current ? 1 : 0)), "đang chạy", "play"), statChip(n((l) => l.waiting.length), "đang chờ", "queue"),
        statChip(snap.done.filter((d) => d.result === "done").length, "xong gần đây", "check"),
        statChip(snap.done.filter((d) => d.result !== "done").length, "lỗi hoặc dừng", "warn", () => { ui.filter = "bad"; paintLog(); })] : [],
      actions: [h("button", { type: "button", class: "btn", onClick: back }, ico("chev", 15), " Thu về thanh đáy")] }),
    h("section", { class: "pt-card mon", id: "mon-queue" }, h("div", { class: "pt-card-h" }, ico("queue", 19), h("b", {}, "Hàng đợi"), h("span", { class: "muted" }, "Bấm một dòng để xem nhật ký")), h("div", { class: "mon-q" })),
    h("section", { class: "pt-card mon", id: "mon-log" }, h("div", { class: "pt-card-h" }, ico("log", 19), h("b", {}, "Nhật ký"), h("div", { class: "mon-logbar" })), h("pre", { class: "dk-log big" })));
  paintQueue();
  paintBar();
  paintLog();
}

function back() {
  const { mod } = currentNav();
  showArea(mod, from && from !== "monitor" ? from : null);
  go(`${{ admin: "a", translate: "t", slide: "s", pipeline: "p", terms: "m" }[mod] || "a"}q`);
}

function paintQueue() {
  const box = root?.querySelector(".mon-q"), snap = latestSnap();
  if (!box) return;
  mount(box, snap ? queueTable(snap, { onPick: (r) => { ui.run = r.id; paintQueue(); paintBar(); paintLog(); }, picked: ui.run, doneMax: 20 }) : h("p", { class: "muted" }, "Đang đọc hàng đợi…"));
}
function paintBar() {
  const bar = root?.querySelector(".mon-logbar"), snap = latestSnap();
  if (!bar || !snap) return;
  const runs = logRuns(snap), run = runs.find((r) => r.id === ui.run) || runs[0];
  mount(bar,
    h("select", { class: "dk-runsel", "aria-label": "Lượt", onChange: (e) => { ui.run = Number(e.target.value) || e.target.value; paintLog(); } }, runs.map((r) => h("option", { value: r.id, selected: run && r.id === run.id }, runLabel(r)))),
    [["all", "Tất cả"], ["bad", "Cảnh báo và lỗi"]].map(([k, l]) => h("button", { type: "button", class: `chip${ui.filter === k ? " on" : ""}`, onClick: () => { ui.filter = k; paintBar(); paintLog(); } }, l)),
    h("input", { type: "search", class: "mon-q-in", placeholder: "Tìm trong nhật ký…", value: ui.query, onInput: (e) => { ui.query = e.target.value; paintLog(); } }));
}
function paintLog() {
  const pre = root?.querySelector(".dk-log.big"), snap = latestSnap();
  if (!pre || !snap) return;
  const runs = logRuns(snap), run = runs.find((r) => r.id === ui.run) || runs[0];
  const atEnd = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 8;
  mount(pre, run ? logLines(run, ui).map((l) => h("span", { class: isBad(l) ? "bad" : null }, `${l}\n`)) : "Chưa có lượt nào có nhật ký.");
  if (atEnd) pre.scrollTop = pre.scrollHeight;
}

onSnap(() => { if (root?.isConnected && !root.hidden) { paintQueue(); paintLog(); } });
