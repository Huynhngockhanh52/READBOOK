// The "Sơ đồ động" card: the diagram drawn once, then played step by step (each step shows more and says one
// sentence). Plays by itself while on screen (not when the person asked for reduced motion); ⏮ ⏯ ⏭, dots to jump,
// "Lưu GIF" (gif.js) and the script (the JSON the model wrote) folded below.
import { h } from "../../utils.js";
import { drawSvg, paintStep, paletteFor } from "./draw.js";
import { saveGif } from "./gif.js";
import { KIND_NAMES, SCENES, layoutOf, visibleAt } from "./index.js";

const STEP_MS = 2600, LAST_MS = 3800;
const dark = () => (document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";

/** d: the diagram object; name: used for the GIF file name. */
export function diagramPlayer(d, name) {
  const pal = paletteFor(dark()), scene = SCENES[d.kind];
  let L = null, sc = null, svg;
  try {
    if (scene) { sc = scene(d, pal); svg = sc.svg; } else { L = layoutOf(d); svg = drawSvg(L, pal); }
  } catch (err) { return h("p", { class: "tr-warn" }, `Không vẽ được sơ đồ: ${err.message}`); }
  const steps = d.steps?.length ? d.steps : [{ say: d.title || "" }];
  let at = 0, timer = null;
  const say = h("div", { class: "dg-say", "aria-live": "polite" });
  const dots = h("div", { class: "dg-dots" }, steps.map((_, i) => h("button", { type: "button", "aria-label": `Bước ${i + 1}`, onClick: () => { stop(); set(i); } })));
  const playBtn = h("button", { type: "button", class: "btn small dg-play", onClick: () => (timer ? stop() : play()) }, "⏸");
  let shown = new Set();
  function set(i) {
    at = (i + steps.length) % steps.length;
    if (sc) sc.set(at);
    else {
      const vis = visibleAt(d, at);
      paintStep(svg, L, vis, steps[at].focus, pal, { fresh: new Set([...vis].filter((x) => !shown.has(x))) });
      shown = vis;
    }
    say.textContent = `Bước ${at + 1}/${steps.length}. ${steps[at].say}`;
    [...dots.children].forEach((b, k) => b.classList.toggle("on", k <= at));
  }
  function stop() { clearTimeout(timer); timer = null; playBtn.textContent = "⏵"; }
  function play() {
    stop();
    playBtn.textContent = "⏸";
    const tick = () => { timer = setTimeout(() => { if (!box.isConnected) return stop(); set(at + 1); tick(); }, at === steps.length - 1 ? LAST_MS : STEP_MS); };
    tick();
  }
  const box = h("div", { class: "dg" },
    h("div", { class: "dg-head" }, h("span", { class: "dg-kind" }, KIND_NAMES[d.kind] || d.kind), d.title ? h("b", {}, d.title) : null),
    h("div", { class: "dg-stage" }, svg),
    h("div", { class: "dg-bar" }, dots,
      h("button", { type: "button", class: "btn small", title: "Bước trước", onClick: () => { stop(); set(at - 1); } }, "⏮"), playBtn,
      h("button", { type: "button", class: "btn small", title: "Bước sau", onClick: () => { stop(); set(at + 1); } }, "⏭"),
      say,
      h("button", { type: "button", class: "btn small", title: "Xuất từng bước thành file GIF (dùng trong slide, gửi cho lớp)",
        onClick: (e) => saveGif(d, L, name, e.currentTarget) }, "Lưu GIF")),
    h("details", { class: "dg-spec" }, h("summary", {}, "Kịch bản sơ đồ (AI viết)"), h("pre", {}, JSON.stringify(d, null, 1))));
  set(0);
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    new IntersectionObserver(([e], obs) => {
      if (!box.isConnected) { obs.disconnect(); stop(); return; }
      if (e.isIntersecting) { if (!timer) play(); } else stop();
    }, { threshold: 0.4 }).observe(box);
  } else stop();
  return box;
}
