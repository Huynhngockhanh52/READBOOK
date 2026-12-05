// State shared by the Management pages (tools, jobs, the path workspace).
import { currentNav } from "../shell/app.js";
import { storage } from "../utils.js";

export const STATUS = { running: "Đang chạy", stopping: "Đang dừng", done: "Xong", stopped: "Đã dừng", failed: "Lỗi" };
export const isBusy = (job) => job?.status === "running" || job?.status === "stopping";
export const MODELS = [["claude", "Claude CLI (claude -p)"], ["codex", "Codex CLI"], ["api", "Gemini API"]];
export const POLL_MS = 1500;

export const ui = {
  overview: null,
  loading: false,
  job: null,
  llm: "claude", jobs: 3, limit: 30, force: false,      // tool settings
  pathField: "", pathForce: false,
  ws: null,                                              // path workspace: { kind: "custom" | "branch", id }
  wsQuery: "", newTitle: "", renaming: false, branchFilter: "",
  area: storage.get("adminArea", "over"),
};
/** root: the page element; reload(): reload the library; repaint(): draw the shown area again. */
export const ctx = { root: null, reload: async () => {}, repaint: () => {} };
export const adminShown = () => currentNav().mod === "admin";
