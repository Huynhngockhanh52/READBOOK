// Glue between the shell and the modules: where each module draws and how its ribbon actions work.
// Each module keeps its own renderer; the shell only says which area is shown.
import { readerMode, setReaderMode } from "./translate/reader.js";
import { renderAccount } from "./account/index.js";
import { registerLibrary } from "./library/index.js";
import { registerAdmin } from "./admin/index.js";
import { renderPipeline } from "./pipeline/index.js";
import { registerPage } from "./shell/app.js";
import { renderMonitor } from "./shell/monitor.js";
import { renderSlide } from "./slide/index.js";
import { renderTerminology } from "./terminology/index.js";
import { renderTranslate } from "./translate/index.js";

const $ = (id) => document.getElementById(id);

export function registerPages() {
  registerLibrary();
  registerAdmin();
  registerPage("translate", { el: () => $("translate-page"), render: (el, area) => renderTranslate(el, area),
    actions: { mode: (v) => setReaderMode(v) }, isOn: (c) => c.act?.type === "mode" && readerMode() === c.act.value });
  registerPage("slide", { el: () => $("slide-page"), render: (el, area) => renderSlide(el, area) });
  registerPage("pipeline", { el: () => $("pipeline-page"), render: (el) => renderPipeline(el) });
  const TERM_TAB = { notes: "notes", terms: "terms", study: "study", map: "map", proc: "process" };
  registerPage("terms", { el: () => $("terminology-page"), render: (el, area) => renderTerminology(el, TERM_TAB[area]) });
  registerPage("account", { el: () => $("account-page"), render: (el, area) => renderAccount(el, area === "grant" ? "grants" : "accounts") });
  registerPage("_monitor", { el: () => $("monitor-page"), render: (el, mod, came) => renderMonitor(el, mod, came) });
}
