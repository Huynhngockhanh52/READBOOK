// Management tools run on the server one at a time (services/jobs.py): rescan, new books, summaries, learning paths.
// This file draws their cards, starts them, polls the running one and shows its log.
import { api } from "../api.js";
import { state } from "../store.js";
import { h, keepFocus, mount, toast } from "../utils.js";
import { adminShown, ctx, isBusy, MODELS, POLL_MS, STATUS, ui } from "./shared.js";

let timer;
export const TOOL_KEYS = ["scan", "ingest", "sum", "path"];

export async function refresh() {
  ui.loading = true;
  try {
    ui.overview = await api.overview();
    ui.job = ui.overview.job;
    if (isBusy(ui.job)) poll();
  } catch (err) {
    toast(`Không tải được trang quản trị: ${err.message}`, { error: true });
  } finally {
    ui.loading = false;
  }
  if (adminShown()) ctx.repaint();
}

// ---------- tools ----------

export function llmRow() {
  return h("div", { class: "adm-row adm-llm" },
    h("label", {}, "LLM ",
      h("select", { "data-key": "llm", onChange: (e) => { ui.llm = e.target.value; } },
        MODELS.map(([v, label]) => h("option", { value: v, selected: ui.llm === v }, label)))),
    h("label", {}, "Gọi song song ",
      h("input", { type: "number", min: 1, max: 6, value: ui.jobs, "data-key": "jobs",
        onChange: (e) => { ui.jobs = clamp(e.target.value, 1, 6, 1); } })));
}

export function toolCards(which = TOOL_KEYS) {
  const busy = isBusy(ui.job);
  const adds = ui.overview?.adds || [];
  const branches = (ui.overview?.branches || []).filter((b) => b.leveled >= 2);
  const run = (label, body, disabled = false) =>
    h("button", { class: "btn", type: "button", disabled: busy || disabled, onClick: () => start(body) }, label);
  const cards = [
    h("article", { class: "adm-card" },
      h("h3", {}, "Quét lại thư mục"),
      h("p", {}, "Đọc lại READBOOK\\BOOKS: file thêm hoặc mất, ảnh bìa, mục lục, và nhập các file .md tóm tắt, lộ trình bạn sửa ngoài app."),
      run("Quét lại", { kind: "sync" })),
    h("article", { class: "adm-card" },
      h("h3", {}, "Xử lý sách mới"),
      h("p", {}, "Sách chép vào BOOKS\\adds được đặt tên “Tên sách (Năm)”, chuyển vào BOOKS, rồi LLM viết tóm tắt, gán lĩnh vực, tag, cấp độ và nối vào lộ trình học. File trùng được để riêng trong adds\\_trung."),
      adds.length ? h("ul", { class: "adm-adds" }, adds.map((n) => h("li", {}, n))) : h("p", {}, "Thư mục adds đang trống."),
      run(adds.length ? `Xử lý ${adds.length} file` : "Xử lý sách mới", { kind: "ingest" }, !adds.length)),
    h("article", { class: "adm-card" },
      h("h3", {}, "Viết tóm tắt"),
      h("p", {}, "LLM đọc mục lục và lời nói đầu của những cuốn chưa có tóm tắt. Cuốn bạn đã sửa tay giữ nguyên lĩnh vực, cấp độ, tag; LLM chỉ điền phần còn trống."),
      h("label", {}, "Số cuốn (0 = tất cả chưa có)",
        h("input", { type: "number", min: 0, max: 1000, value: ui.limit, "data-key": "limit",
          onChange: (e) => { ui.limit = clamp(e.target.value, 0, 1000, 30); } })),
      h("label", {}, "Viết lại cả cuốn đã có",
        h("input", { type: "checkbox", checked: ui.force, "data-key": "force", onChange: (e) => { ui.force = e.target.checked; } })),
      run("Viết tóm tắt", { kind: "summarize" })),
    h("article", { class: "adm-card" },
      h("h3", {}, "Tạo lộ trình học"),
      h("p", {}, "LLM nối các cuốn đã có cấp độ trong từng nhánh thành mũi tên “đọc trước, đọc sau”. Nhánh bạn đã chỉnh tay được giữ nguyên, trừ khi chọn ghi đè."),
      h("label", { class: "stack" }, "Nhánh",
        h("select", { "data-key": "path-field", onChange: (e) => { ui.pathField = e.target.value; } },
          h("option", { value: "" }, `Tất cả (${branches.length} nhánh)`),
          branches.map((b) => h("option", { value: b.field_id, selected: String(b.field_id) === ui.pathField },
            `${b.path} (${b.leveled})`)))),
      h("label", {}, "Ghi đè nhánh đã chỉnh tay",
        h("input", { type: "checkbox", checked: ui.pathForce, "data-key": "path-force", onChange: (e) => { ui.pathForce = e.target.checked; } })),
      run("Tạo lộ trình", { kind: "paths" }, !branches.length)),
  ];
  cards.forEach((c, n) => { c.id = `tool-${TOOL_KEYS[n]}`; });
  return cards.filter((c, n) => which.includes(TOOL_KEYS[n]));
}

function clamp(value, lo, hi, fallback) {
  const n = Number.parseInt(value, 10);
  return Number.isNaN(n) ? fallback : Math.min(hi, Math.max(lo, n));
}

function jobBody(base) {
  const body = { ...base, model: ui.llm === "api" ? "claude" : ui.llm, api: ui.llm === "api", jobs: ui.jobs };
  if (base.kind === "summarize") Object.assign(body, { limit: ui.limit, force: ui.force });
  if (base.kind === "paths" && base.field_id == null) {
    Object.assign(body, { force: ui.pathForce, field_id: ui.pathField ? Number(ui.pathField) : null });
  }
  return body;
}

export async function start(base) {
  try {
    const res = await api.startJob(jobBody(base));
    ui.job = res.job;
    paintJob();
    poll();
  } catch (err) {
    toast(err.message, { error: true });
  }
}

function poll() {
  clearTimeout(timer);
  timer = setTimeout(async () => {
    let job;
    try {
      job = (await api.job()).job;
    } catch {
      poll();                     // server busy for a moment: try again
      return;
    }
    const was = ui.job?.status;
    ui.job = job;
    if (isBusy(job)) {
      if (adminShown()) paintConsole();
      poll();
      return;
    }
    if (was === "running" || was === "stopping") await finished(job);
  }, POLL_MS);
}

async function finished(job) {
  const text = { done: "xong", stopped: "đã dừng, phần làm xong được giữ lại" }[job.status] ?? "có lỗi, xem nhật ký";
  toast(`${job.label}: ${text}`, { error: job.status === "failed" });
  await ctx.reload();                 // new books, summaries, arrows
  ui.overview = null;
  await refresh();
}

// ---------- job console ----------

export function consoleBody() {
  const job = ui.job;
  if (!job) return [h("div", { class: "adm-console-h" }, "Nhật ký"), h("pre", { class: "adm-log" }, "Chưa chạy công cụ nào từ lúc mở thư viện.")];
  return [
    h("div", { class: "adm-console-h" },
      h("span", {}, job.label), h("span", { class: `adm-status ${job.status}` }, STATUS[job.status]),
      h("span", { class: "adm-time" }, `bắt đầu ${job.started}, ${job.elapsed} giây`),
      isBusy(job) && job.kind !== "sync" ? h("button", {
        type: "button", class: "btn small adm-stop", disabled: job.status === "stopping", onClick: stopJob,
        title: "Không bắt đầu cuốn / nhánh mới; các lượt đang gọi LLM chạy nốt rồi dừng (thường dưới 1 phút)",
      }, job.status === "stopping" ? "Đang dừng…" : "Dừng") : null),
    h("pre", { class: "adm-log" }, job.lines.length ? job.lines.join("\n") : "…"),
  ];
}

async function stopJob() {
  try {
    ui.job = (await api.stopJob()).job;
    paintConsole();
  } catch (err) {
    toast(err.message, { error: true });
  }
}

export function paintConsole() {
  const box = ctx.root?.querySelector("#adm-console");
  if (!box) return;
  mount(box, consoleBody());
  scrollLog();
}

export function paintJob() {
  paintConsole();
  const tools = ctx.root?.querySelector("#adm-tools");
  if (tools) keepFocus(tools, () => mount(tools, toolCards((tools.dataset.which || "").split(",").filter(Boolean))));
}

export function scrollLog() {
  const log = ctx.root?.querySelector(".adm-log");
  if (log) log.scrollTop = log.scrollHeight;
}

