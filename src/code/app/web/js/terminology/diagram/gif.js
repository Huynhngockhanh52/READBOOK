// "Lưu GIF": the diagram played into a GIF (light colours, like a slide). Each step: two in-between frames where the
// new parts fade in and their arrows draw themselves, then the full step held while its sentence shows in a band under
// the diagram. Encoded in the browser (gifEncode.js) and downloaded as <name>.gif; nothing leaves the browser.
import { toast } from "../../utils.js";
import { drawSvg, paintStep, paletteFor } from "./draw.js";
import { encodeGif } from "./gifEncode.js";
import { SCENES, visibleAt } from "./index.js";
import { wrap } from "./shapes.js";

const BAND = 58, HOLD = 2600, LAST = 3800, TWEEN = [0.35, 0.7], TWEEN_MS = 90;
const NS = "http://www.w3.org/2000/svg";

function rasterize(svg, w, h) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)], { type: "image/svg+xml" }));
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = w; c.height = h;
      const ctx = c.getContext("2d");
      ctx.drawImage(img, 0, 0, w, h);
      URL.revokeObjectURL(url);
      resolve(ctx.getImageData(0, 0, w, h).data);
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("không vẽ được sơ đồ ra ảnh")); };
    img.src = url;
  });
}

/** The caption band under the diagram: a thin rule and up to two lines of the step's sentence. */
function band(svg, L, pal) {
  const g = document.createElementNS(NS, "g");
  const rule = document.createElementNS(NS, "rect");
  Object.entries({ x: 0, y: L.h + 4, width: L.w, height: 1, fill: "#d9e0e8" }).forEach(([k, v]) => rule.setAttribute(k, v));
  g.append(rule);
  const lines = [0, 1].map((i) => {
    const t = document.createElementNS(NS, "text");
    Object.entries({ x: 18, y: L.h + 26 + i * 20, "font-size": 15, "font-family": "Segoe UI, system-ui, sans-serif", fill: pal.ink }).forEach(([k, v]) => t.setAttribute(k, v));
    g.append(t);
    return t;
  });
  svg.append(g);
  return (text) => { const w = wrap(text, L.w - 36, 15); lines.forEach((t, i) => { t.textContent = (w[i] || "") + (i === 1 && w.length > 2 ? "…" : ""); }); };
}

export async function saveGif(d, L, name, button) {
  if (button) { button.disabled = true; button.textContent = "Đang tạo GIF…"; }
  try {
    const pal = paletteFor(false), scene = SCENES[d.kind], sc = scene ? scene(d, pal, BAND) : null;
    if (sc) L = { w: sc.w, h: sc.h };
    const H = L.h + BAND;
    const svg = sc ? sc.svg : drawSvg(L, pal, BAND);
    svg.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    const say = band(svg, L, pal);
    const steps = d.steps?.length ? d.steps : [{ say: d.title || "" }];
    const frames = [];
    let before = new Set();
    for (let i = 0; i < steps.length; i++) {
      const vis = sc ? new Set() : visibleAt(d, i), fresh = new Set([...vis].filter((x) => !before.has(x)));
      say(`Bước ${i + 1}/${steps.length}. ${steps[i].say || ""}`);
      if (sc || fresh.size) for (const k of TWEEN) {
        if (sc) sc.set(i, k); else paintStep(svg, L, vis, steps[i].focus, pal, { fresh, k });
        frames.push({ pixels: await rasterize(svg, L.w, H), delay: TWEEN_MS });
      }
      if (sc) sc.set(i, 1); else paintStep(svg, L, vis, steps[i].focus, pal, { fresh, k: 1 });
      frames.push({ pixels: await rasterize(svg, L.w, H), delay: i === steps.length - 1 ? LAST : HOLD });
      before = vis;
    }
    const bytes = encodeGif({ width: L.w, height: H, frames });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([bytes], { type: "image/gif" }));
    a.download = `${String(name || "so-do").replace(/[\\/:*?"<>|]+/g, " ").trim()}.gif`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    toast(`Đã lưu ${a.download} (${steps.length} bước)`);
  } catch (err) {
    toast(`Chưa lưu được GIF: ${err.message}`, { error: true });
  } finally {
    if (button) { button.disabled = false; button.textContent = "Lưu GIF"; }
  }
}
