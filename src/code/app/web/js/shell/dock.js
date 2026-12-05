// The bottom dock (every module but Library and Account): tab Hàng đợi (the shared queue as one table) and tab Nhật ký
// (the log of a run), resizable, Ctrl+J, "Mở rộng" opens the monitor page. It owns the queue polling: every 2 s while a
// run goes, every 10 s otherwise, and tells the pages when a run ended (queue.js emitRunEnd).
import { emitRunEnd, onQueueChange, qapi } from "../queue.js";
import { h, mount, storage } from "../utils.js";
import { currentNav, go, repaint, setDockHooks } from "./app.js";
import { ico } from "./icons.js";
import { logLines, logRuns, queueTable, runLabel } from "./queueView.js";

const DOCKED = new Set(["admin", "translate", "slide", "pipeline", "terms"]);
const ui = { open: false, tab: "queue", h: storage.get("dockH", 0) || Math.max(420, Math.round(innerHeight * 0.52)), run: null, filter: "all", follow: true };
let el, body, snap = null, lastDone = null, timer = 0, listeners = new Set();
export const latestSnap = () => snap;
export const onSnap = (fn) => listeners.add(fn);
const busy = () => !!snap && Object.values(snap.lanes).some((l) => l.state === "running");

export function initDock(host) {
  el = host;
  const tabBtn = (t, icon, label, extra) => h("button", { type: "button", "data-t": t, onClick: () => (ui.open && ui.tab === t ? close() : open(t)) }, ico(icon, 17), label, extra);
  body = h("div", { class: "dk-body" });
  mount(el, h("div", { class: "dk-grip", title: "Kéo để đổi chiều cao", onPointerdown: drag }),
    h("div", { class: "dk-bar" },
      h("div", { class: "dk-tabs" }, tabBtn("queue", "queue", "Hàng đợi", [h("span", { class: "dk-live", id: "dk-live" }), h("span", { class: "dk-cnt", id: "dk-cnt" })]),
        tabBtn("log", "log", "Nhật ký", h("span", { class: "dk-last", id: "dk-last" }))),
      h("span", { class: "rb-grow" }),
      h("button", { type: "button", class: "btn small ghost", title: "Mở thành trang riêng", onClick: expand }, ico("ext", 15), " Mở rộng"),
      h("button", { type: "button", class: "icon-btn dk-toggle", title: "Mở / thu nhỏ (Ctrl+J)", onClick: () => (ui.open ? close() : open(ui.tab)) }, ico("chev", 17, 2.2))),
    body);
  setDockHooks({
    action: (tab) => open(tab),
    isOn: (tab, area) => area !== "monitor" && ui.open && ui.tab === tab,
    live: busy,
    place: () => place(),
  });
  onQueueChange((s) => take(s));
  document.addEventListener("keydown", (e) => { if (e.ctrlKey && e.key.toLowerCase() === "j" && !el.hidden) { e.preventDefault(); ui.open ? close() : open(ui.tab); } });
  poll();
}

function place() {
  const { mod, area } = currentNav();
  const show = DOCKED.has(mod) && area !== "monitor";
  el.hidden = !show;
  document.body.classList.toggle("has-dock", show);
  document.body.classList.toggle("dock-open", show && ui.open);
  paint();
}
function open(tab) { ui.open = true; ui.tab = tab; place(); repaint(); el.classList.remove("pulse"); void el.offsetWidth; el.classList.add("pulse"); }
function close() { ui.open = false; place(); repaint(); }
function expand() { const { mod } = currentNav(); ui.open = false; go(`${{ admin: "a", translate: "t", slide: "s", pipeline: "p", terms: "m" }[mod] || "a"}mon`); }

function drag(e) {
  const y0 = e.clientY, h0 = ui.open ? ui.h : 46;
  el.classList.add("dragging");
  if (!ui.open) { ui.open = true; place(); }
  const move = (ev) => { ui.h = Math.max(200, Math.min(innerHeight * 0.8, h0 + (y0 - ev.clientY))); el.style.setProperty("--dh", `${ui.h}px`); document.documentElement.style.setProperty("--dh", `${ui.h}px`); };
  const up = () => { el.classList.remove("dragging"); storage.set("dockH", Math.round(ui.h)); removeEventListener("pointermove", move); removeEventListener("pointerup", up); };
  addEventListener("pointermove", move); addEventListener("pointerup", up);
}

async function poll() {
  clearTimeout(timer);
  try { take(await qapi.snapshot()); } catch { /* offline for a moment: try again later */ }
  timer = setTimeout(poll, busy() ? 2000 : 10000);
}
function take(s) {
  const wasBusy = busy();
  snap = s;
  const head = s.done[0] ? `${s.done[0].id}:${s.done[0].result}` : "";
  if (lastDone !== null && head !== lastDone) emitRunEnd(s);
  lastDone = head;
  if (wasBusy !== busy()) repaint();
  paint();
  listeners.forEach((fn) => fn(s));
}

function paint() {
  if (!el || !snap) return;
  el.style.setProperty("--dh", `${ui.h}px`);
  document.documentElement.style.setProperty("--dh", `${ui.h}px`);
  el.classList.toggle("open", ui.open);
  const running = Object.values(snap.lanes).filter((l) => l.state === "running").length;
  const waiting = Object.values(snap.lanes).reduce((n, l) => n + l.waiting.length, 0);
  mount(el.querySelector("#dk-live"), running ? [h("i"), `${running} đang chạy`] : "rảnh");
  el.querySelector("#dk-live").classList.toggle("on", !!running);
  el.querySelector("#dk-cnt").textContent = waiting ? `${waiting} chờ` : "";
  const runs = logRuns(snap), lastRun = runs[0];
  el.querySelector("#dk-last").textContent = lastRun ? [...(lastRun.lines || [])].reverse().find((l) => l.trim()) || "" : "";
  el.querySelectorAll(".dk-tabs [data-t]").forEach((b) => b.classList.toggle("on", ui.open && b.dataset.t === ui.tab));
  if (!ui.open || el.hidden) { mount(body); return; }
  if (ui.tab === "queue") { mount(body, queueTable(snap, { onSnap: take, onPick: (r) => { ui.run = r.id; ui.tab = "log"; paint(); repaint(); } })); return; }
  paintLog(runs);
}

function paintLog(runs) {
  const run = runs.find((r) => r.id === ui.run) || runs[0];
  const pre = h("pre", { class: "dk-log" }, run ? logLines(run, { filter: ui.filter }).join("\n") || "(không có dòng nào)" : "Chưa có lượt nào có nhật ký.");
  const old = body.querySelector(".dk-log");
  const atEnd = !old || old.scrollTop + old.clientHeight >= old.scrollHeight - 8;
  mount(body, h("div", { class: "dk-logbar" },
    h("select", { class: "dk-runsel", "aria-label": "Lượt", onChange: (e) => { ui.run = Number(e.target.value) || e.target.value; paint(); } },
      runs.map((r) => h("option", { value: r.id, selected: run && r.id === run.id }, runLabel(r)))),
    [["all", "Tất cả"], ["bad", "Cảnh báo và lỗi"]].map(([k, l]) => h("button", { type: "button", class: `chip${ui.filter === k ? " on" : ""}`, onClick: () => { ui.filter = k; paint(); } }, l))), pre);
  if (atEnd || ui.follow) pre.scrollTop = pre.scrollHeight;
}
