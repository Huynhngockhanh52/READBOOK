// The right column of a study page: "Mục lục" (the cards shown, the one being read, how far) and "Tuỳ biến thẻ"
// (which cards show and in what order, three templates; kept in the browser). Also the progress rail on the left of
// the cards: it fills while scrolling and each knot turns solid once read past.
import { h, storage } from "../utils.js";
import { CARDS } from "./studyCards.js";

const TPL = { full: CARDS.map((c) => c[0]), short: ["def", "anim", "rel", "ref"], review: ["def", "anim", "fig", "check", "mine"] };
const TPL_NAMES = [["full", "Đầy đủ"], ["short", "Ngắn"], ["review", "Ôn tập"]];
let layout = storage.get("studyLayout", { order: TPL.full, shown: TPL.full });
let tab = "toc";

/** The keys to show, in the person's order (cards the page lacks are skipped by the caller). */
export function cardOrder() {
  const order = [...layout.order, ...TPL.full.filter((k) => !layout.order.includes(k))];
  return order.filter((k) => layout.shown.includes(k));
}
function setLayout(next, redraw) { layout = next; storage.set("studyLayout", layout); redraw(); }

/** The panel for the cards in `stalk`; redraw() draws the page again after a layout change. */
export function studyPanel(stalk, redraw) {
  const box = h("aside", { class: "pt-card st-panel" });
  const paint = () => {
    const secs = [...stalk.querySelectorAll(":scope > section")];
    const tabs = h("div", { class: "lib-views st-ptabs" }, [["toc", "Mục lục"], ["edit", "✎ Tuỳ biến thẻ"]].map(([k, l]) =>
      h("button", { type: "button", "aria-pressed": String(tab === k), onClick: () => { tab = k; paint(); } }, l)));
    if (tab === "toc") {
      const done = secs.filter((s) => s.classList.contains("done")).length;
      box.replaceChildren(tabs, h("div", { class: "st-prog" }, `Đã đọc ${done}/${secs.length} thẻ`),
        h("nav", { class: "st-toc" }, secs.map((s, i) => h("a", { href: `#${s.id}`, class: s.classList.contains("cur") ? "cur" : "",
          onClick: (e) => { e.preventDefault(); s.scrollIntoView({ behavior: "smooth", block: "start" }); } },
        h("span", {}, String(i + 1)), s.querySelector("h2")?.textContent || ""))));
      return;
    }
    let drag = null;
    const order = [...layout.order, ...TPL.full.filter((k) => !layout.order.includes(k))];
    box.replaceChildren(tabs,
      h("div", { class: "st-tpl" }, TPL_NAMES.map(([k, l]) => h("button", { type: "button", class: "btn small",
        onClick: () => setLayout({ order: TPL.full, shown: TPL[k] }, redraw) }, l))),
      h("div", { class: "st-secs" }, order.map((k) => {
        const [, title] = CARDS.find((c) => c[0] === k);
        return h("label", { draggable: "true", class: `t-${k}`,
          onDragstart: () => { drag = k; }, onDragover: (e) => e.preventDefault(),
          onDrop: () => { if (!drag || drag === k) return; const o = order.filter((x) => x !== drag); o.splice(o.indexOf(k), 0, drag); setLayout({ ...layout, order: o }, redraw); } },
        h("input", { type: "checkbox", checked: layout.shown.includes(k), onChange: (e) => setLayout({ ...layout,
          shown: e.target.checked ? [...layout.shown, k] : layout.shown.filter((x) => x !== k) }, redraw) }),
        h("span", { class: "st-sw" }), title, h("span", { class: "st-grip", title: "Kéo để đổi thứ tự" }, "⋮⋮"));
      })),
      h("p", { class: "muted st-hint" }, "Bỏ tick để ẩn thẻ, kéo để đổi thứ tự. Lưu trên trình duyệt này."));
  };
  let queued = false;
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; follow(); }); } };
  const follow = () => {
    if (!stalk.isConnected) { removeEventListener("scroll", onScroll); return; }
    if (!stalk.offsetParent) return;
    const r = stalk.getBoundingClientRect(), mid = innerHeight * 0.45;
    stalk.style.setProperty("--prog", Math.max(0, Math.min(1, (mid - r.top) / r.height)).toFixed(3));
    let cur = null;
    stalk.querySelectorAll(":scope > section").forEach((s) => { const past = s.getBoundingClientRect().top < mid; s.classList.toggle("done", past); if (past) cur = s; });
    stalk.querySelectorAll(":scope > section").forEach((s) => s.classList.toggle("cur", s === cur));
    if (tab === "toc") paint();
  };
  addEventListener("scroll", onScroll, { passive: true });
  requestAnimationFrame(onScroll);
  paint();
  return box;
}
