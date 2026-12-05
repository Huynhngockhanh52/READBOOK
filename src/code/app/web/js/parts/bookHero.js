// The title card of one book in Translate / Slide: cover, title, one line, stat chips, and on the right the way back
// to the list, the big tab switch (Đọc | Xử lý, Xem | Xử lý) and extra buttons.
import { state } from "../store.js";
import { hero } from "../shell/hero.js";
import { ico } from "../shell/icons.js";
import { h } from "../utils.js";

/** opts: {stem, title, lead, stats, back: [label, onClick], tabs: [[name, label]] | null, tab, onTab(name), extra: [Element]} */
export function bookHero({ stem, title, lead, stats = [], back, tabs = null, tab, onTab, extra = [] }) {
  const lib = state.books.find((b) => b.stem === stem);
  const cover = lib?.cover ? h("img", { src: `/covers/${lib.cover}`, alt: "" }) : null;
  return hero({ icon: "book", cover, title, lead, stats,
    actions: [
      h("button", { type: "button", class: "btn ghost small bh-back", onClick: back[1] }, ico("out", 15), ` ${back[0]}`),
      tabs ? h("div", { class: "bh-tabs", role: "group", "aria-label": "Chế độ" }, tabs.map(([name, label]) =>
        h("button", { type: "button", "aria-pressed": String(tab === name), onClick: () => tab !== name && onTab(name) }, label))) : null,
      ...extra,
    ].filter(Boolean) });
}
