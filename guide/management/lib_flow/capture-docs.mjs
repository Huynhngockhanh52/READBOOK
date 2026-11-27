// Re-takes the screenshots used by guide/management/guide_lib.md and guide/management/lib_flow/ by clicking through the real app
// in headless Edge (Node 22+).
//
//   1. start the app (in READBOOK):  .venv\Scripts\python -m app serve --no-browser
//   2. set the admin password:       set LIB_ADMIN_PASS=...      (never written to any file)
//   3. run:                          node guide/management/lib_flow/capture-docs.mjs
//
// It creates a throw-away viewer account "demo_viewer" for the viewer pictures; delete it afterwards with
//   .venv\Scripts\python -c "import sqlite3; c=sqlite3.connect('data/management/library.db'); c.execute(\"delete from users where username='demo_viewer'\"); c.commit()"
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", PORT = 9338;
const APP = process.env.LIB_URL || "http://127.0.0.1:8765/";   // another port: set LIB_URL=http://127.0.0.1:8766/
const OUT = process.argv[2] || fileURLToPath(new URL("./images/man-hinh", import.meta.url));
const ADMIN_PASS = process.env.LIB_ADMIN_PASS;
if (!ADMIN_PASS) { console.error("Đặt biến môi trường LIB_ADMIN_PASS trước khi chạy."); process.exit(2); }
const PROFILE = mkdtempSync(join(tmpdir(), "library-shots-"));   // throw-away browser profile (~500 MB), removed at the end
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const edge = spawn(EDGE, ["--headless=new", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${PORT}`, `--user-data-dir=${PROFILE}`, "about:blank"]);
let t; for (let i = 0; i < 40 && !t; i++) { try { t = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((x) => x.type === "page"); } catch { await sleep(250); } }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let seq = 0; const pending = new Map(); const errors = [];
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.method === "Runtime.exceptionThrown") { const d = m.params.exceptionDetails; errors.push(`${d.exception?.description || d.text} @ ${d.url}:${d.lineNumber}`); }
  if (pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
};
const send = (method, params = {}) => new Promise((r) => { const id = ++seq; pending.set(id, r); ws.send(JSON.stringify({ id, method, params })); });
const js = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); if (r.result?.exceptionDetails) throw new Error(e + " => " + r.result.exceptionDetails.exception?.description); return r.result?.result?.value; };
const shot = async (name) => { const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${OUT}/${name}`, Buffer.from(r.result.data, "base64")); console.log("saved", name); };
const vp = (w, h, mobile = false) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile });
const go = async (u) => { await send("Page.navigate", { url: u }); await sleep(2200); };
const click = (sel, text = "") => js(`(() => { const t = ${JSON.stringify(text)}; const el = [...document.querySelectorAll(${JSON.stringify(sel)})].find(e => !t || e.textContent.trim().includes(t)); if (!el) throw new Error("not found: " + ${JSON.stringify(sel)} + " " + t); el.click(); return true; })()`);
const type = (sel, value) => js(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); el.value = ${JSON.stringify(value)}; el.dispatchEvent(new Event("input")); return true; })()`);
const submitAuth = async (user, pass) => {
  await type(".auth-card input[type=text]", user);
  await type(".auth-card input[type=password]", pass);
  await click(".auth-card button[type=submit]");
  await sleep(1800);
};

await send("Page.enable"); await send("Runtime.enable");
await vp(1440, 960);
await go(APP);
await js(`localStorage.clear(); localStorage.setItem("theme", JSON.stringify("light")); fetch("/api/auth/logout", { method: "POST" })`);
await go(APP);
await shot("00-dang-nhap.png");

await submitAuth("admin", ADMIN_PASS);
await shot("01-trang-chu.png");
await click(".tab.grp", "Cybersecurity"); await sleep(400); await click(".tab.sub", "Malware & Reverse Engineering"); await sleep(400); await click(".chip", "Malware Analysis"); await sleep(500); await js("scrollTo(0,0)");
await shot("02-chon-linh-vuc.png");
await click(".card", "Malware Data Science"); await sleep(1200); await shot("03-chi-tiet-sach.png");
await js(`document.querySelector("#book").scrollTop = 99999`); await sleep(400); await shot("03b-muc-luc.png");
await click("#book button", "Sửa thông tin"); await sleep(500); await shot("05-sua-thong-tin.png");
await click("#book button", "Huỷ"); await sleep(200);
await js(`document.querySelector("#book").close()`); await sleep(400);
// table of contents with parts > chapters > sections
await click(".tab.grp", "Tất cả"); await sleep(300);
await js(`(() => { const q = document.querySelector("#search"); q.value = "Practical Binary Analysis"; q.dispatchEvent(new Event("input")); })()`); await sleep(700);
await click(".card", "Practical Binary Analysis"); await sleep(2000);
await js(`document.querySelector(".toc2 .toc-ch details")?.setAttribute("open", ""); document.querySelector(".toc2").scrollIntoView({ block: "start" })`); await sleep(400);
await shot("03c-muc-luc-phan-cap.png");
await js(`document.querySelector("#book").close()`); await sleep(300);
await js(`(() => { const q = document.querySelector("#search"); q.value = ""; q.dispatchEvent(new Event("input")); })()`); await sleep(400);
await click('[data-view="grid"]'); await sleep(500); await shot("08-luoi-bia.png");
await click('[data-view="list"]'); await sleep(200);
await click(".tab.grp", "Tất cả"); await sleep(300);
await js(`(() => { const q = document.querySelector("#search"); q.value = "mat ma"; q.dispatchEvent(new Event("input")); })()`); await sleep(700);
await shot("07-tim-kiem-khong-dau.png");
await js(`(() => { const q = document.querySelector("#search"); q.value = ""; q.dispatchEvent(new Event("input")); })()`); await sleep(400);

await click("[data-page]", "Roadmap"); await sleep(400); await click(".tab.grp", "Tất cả"); await sleep(600);
await shot("11-roadmap-so-do.png");
await click(".tab.grp", "Cryptography"); await sleep(400); await click(".tab.sub", "Cryptography"); await sleep(600); await shot("12-roadmap-so-do-nhanh.png");
await click("[data-mode]", "Lộ trình theo nhánh"); await click(".tab.grp", "Artificial Intelligence"); await sleep(400); await click(".tab.sub", "AI Agents"); await sleep(900);
await shot("13-roadmap-lo-trinh.png");
// hover a book that has arrows: the whole chain through it lights up
await js(`(() => {
  const svg = [...document.querySelectorAll(".pg-svg")].sort((a, b) => b.querySelectorAll(".pg-edge").length - a.querySelectorAll(".pg-edge").length)[0];
  const edges = [...svg.querySelectorAll(".pg-edge")];
  const mid = edges.map((e) => e.dataset.to).find((id) => edges.some((e) => e.dataset.from === id)) || edges[0].dataset.to;
  svg.scrollIntoView({ block: "center" });
  svg.querySelector('[data-node="' + mid + '"]').closest(".pg-node").dispatchEvent(new PointerEvent("pointerenter")); })()`);
await sleep(500); await shot("13b-lo-trinh-hover.png");
await click("[data-mode]", "Sơ đồ"); await click("[data-page]", "Thư viện"); await sleep(300);

// admin page: tools, job console, arrow editor
await click("[data-page]", "Quản trị"); await sleep(1500); await js("scrollTo(0,0)");
await shot("15-quan-tri-cong-cu.png");
await click("[data-section=paths]"); await sleep(800);
await js(`document.querySelector(".ws-item")?.click()`); await sleep(800);   // a custom path, if there is one
await js(`document.querySelector("#adm-ws-t").scrollIntoView({ block: "start" }); scrollBy(0, -90)`); await sleep(700);
await shot("16-quan-tri-chinh-lo-trinh.png");
await click("[data-page]", "Roadmap"); await sleep(600); await click("[data-mode=custom]"); await sleep(1000);
await shot("13c-lo-trinh-rieng.png");
await click("[data-page]", "Quản trị"); await sleep(800); await click("[data-section=books]"); await sleep(1200); await js("scrollTo(0,0)");
await shot("17-quan-tri-quan-ly-sach.png");
await click("[data-section=tools]"); await sleep(400); await click("[data-page]", "Roadmap"); await sleep(400);
await click("[data-mode=map]"); await sleep(300);
await click("[data-page]", "Thư viện"); await sleep(300);

await js(`localStorage.setItem("theme", JSON.stringify("dark")); localStorage.setItem("selectedField", "null"); localStorage.setItem("group", "null")`);
await go(APP); await shot("04-nen-toi.png");

// viewer account
await js(`fetch("/api/auth/logout", { method: "POST" })`); await go(APP);
await click(".auth-tabs button", "Đăng ký"); await sleep(200);
await submitAuth("demo_viewer", "demo-viewer-pass");
if (await js(`document.body.classList.contains("locked")`)) {        // left over from an earlier run: log in
  await click(".auth-tabs button", "Đăng nhập"); await sleep(200);
  await submitAuth("demo_viewer", "demo-viewer-pass");
}
await click(".card", "CKA Study Guide"); await sleep(1200); await shot("14-viewer-chi-tiet.png");
await js(`document.querySelector("#book").close()`); await sleep(300);

await vp(390, 844, true); await go(APP); await shot("09-man-hinh-dien-thoai.png");
await click(".card", "CKA Study Guide"); await sleep(1200); await shot("10-dien-thoai-chi-tiet.png");
console.log("errors:", errors.length ? errors : "none");
ws.close(); edge.kill();
await new Promise((r) => (edge.exitCode !== null ? r() : edge.once("exit", r)));
for (let i = 0; i < 10; i++) {          // Edge child processes may hold the folder for a moment
  try { rmSync(PROFILE, { recursive: true, force: true }); break; } catch { await sleep(500); }
}
process.exit(0);
