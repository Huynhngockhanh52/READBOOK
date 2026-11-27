// Bản đồ thuật ngữ, phần thuần (tests/web/terminology.test.mjs): dựng cây phân tầng từ liên kết "sub", dàn cây
// (tidy tree trái → phải), đặt nhãn không đè nhau, một bước mô phỏng lực của mạng liên kết. Không đụng DOM.

export const COLX = [0, 150, 350, 560, 760];
export const ROW = 24;

/** par[key] = cha qua liên kết "sub" cùng cụm (nhiều cuốn nhất), null nếu không có; kids: root → "c<id>" (cụm) →
 * "t<key>" (thuật ngữ gốc của cụm) → "t<key>" (con); lvl[key] = tầng từ API. */
export function buildTree(nodes, links, clusters) {
  const by = new Map(nodes.map((n) => [n.key, n]));
  const par = {};
  for (const n of nodes) par[n.key] = null;
  for (const l of links) {
    if (l.type !== "sub") continue;
    const a = by.get(l.a);
    const b = by.get(l.b);
    if (!a || !b || a.cluster !== b.cluster || a.key === b.key) continue;
    if (par[b.key] === null || a.books > by.get(par[b.key]).books) par[b.key] = a.key;
  }
  for (const k of Object.keys(par)) {                   // drop a cycle: a node may not be its own ancestor
    const seen = new Set([k]);
    for (let p = par[k]; p !== null; p = par[p]) {
      if (seen.has(p)) { par[k] = null; break; }
      seen.add(p);
    }
  }
  const order = (keys) => keys.sort((x, y) => by.get(y).books - by.get(x).books || (x < y ? -1 : 1));
  const kids = { root: clusters.map((c) => `c${c.id}`) };
  for (const c of clusters) kids[`c${c.id}`] = order(nodes.filter((n) => n.cluster === c.id && par[n.key] === null).map((n) => n.key)).map((k) => `t${k}`);
  for (const n of nodes) kids[`t${n.key}`] = order(nodes.filter((m) => par[m.key] === n.key).map((m) => m.key)).map((k) => `t${k}`);
  const lvl = Object.fromEntries(nodes.map((n) => [n.key, n.level]));
  return { par, kids, lvl };
}

/** {pos: {id: {x, y, dep, open}}, leaves}. Một nút mở có con hiện thì nằm giữa con đầu và con cuối. */
export function treeLayout(kids, open, visible) {
  const pos = {};
  let leaves = 0;
  const visit = (id, dep) => {
    const ks = open.has(id) ? (kids[id] || []).filter(visible) : [];
    if (!ks.length) {
      pos[id] = { x: COLX[Math.min(dep, COLX.length - 1)], y: leaves * ROW, dep, open: false };
      leaves += 1;
      return;
    }
    ks.forEach((k) => visit(k, dep + 1));
    pos[id] = { x: COLX[Math.min(dep, COLX.length - 1)], y: (pos[ks[0]].y + pos[ks[ks.length - 1]].y) / 2, dep, open: true };
  };
  visit("root", 0);
  return { pos, leaves };
}

const over = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** items (đã xếp theo ưu tiên): {id, x, y, r, w, h, s?}; s = 1/zoom (khoảng cách và độ lệch chân chữ theo màn hình).
 * Thử phải, trái, trên, dưới rồi 4 góc chéo; chỗ không chạm nhãn đã đặt hay vòng tròn nút khác thì nhận.
 * -> Map(id → {anchor, dx, dy, box} | null). */
export function placeLabels(items, obstacles) {
  const placed = [...obstacles];
  const dots = items.map((n) => ({ x: n.x - n.r, y: n.y - n.r, w: 2 * n.r, h: 2 * n.r, id: n.id }));
  const hit = (box, id) => placed.some((b) => over(box, b)) || dots.some((d) => d.id !== id && over(box, d));
  const out = new Map();
  for (const n of items) {
    const s = n.s || 1;
    const g = 3 * s;
    const base = 4 * s;
    const d = n.r * 0.7;
    const { w, h } = n;
    const spots = [
      ["start", n.r + g, base, n.x + n.r + g, n.y - h / 2],
      ["end", -(n.r + g), base, n.x - n.r - g - w, n.y - h / 2],
      ["middle", 0, -(n.r + g + base), n.x - w / 2, n.y - n.r - g - h],
      ["middle", 0, n.r + g + h - base, n.x - w / 2, n.y + n.r + g],
      ["start", d + g, -(d + g), n.x + d + g, n.y - d - g - h],
      ["start", d + g, d + g + h - base, n.x + d + g, n.y + d + g],
      ["end", -(d + g), -(d + g), n.x - d - g - w, n.y - d - g - h],
      ["end", -(d + g), d + g + h - base, n.x - d - g - w, n.y + d + g],
    ];
    let pick = null;
    for (const [anchor, dx, dy, x, y] of spots) {
      const box = { x, y, w, h };
      if (!hit(box, n.id)) { pick = { anchor, dx, dy, box }; placed.push(box); break; }
    }
    out.set(n.id, pick);
  }
  return out;
}

/** Tâm của mỗi cụm trên một hình elip (rộng hơn cao, theo khung màn hình rộng); spread < 1 kéo các tâm lại gần nhau
 * (bản đồ ít nút: một cụm lẻ không bị đẩy ra tận góc, làm "vừa màn hình" phải thu nhỏ cả bản đồ). */
export function clusterAnchors(count, W, H, spread = 1) {
  const R = Math.min(W, H) * 0.42 * spread;
  return Array.from({ length: count }, (_, c) => {
    const a = (c / Math.max(1, count)) * Math.PI * 2 - Math.PI / 2;
    return { x: W / 2 + Math.cos(a) * R * 1.5, y: H / 2 + Math.sin(a) * R };
  });
}

/** Một bước của mạng liên kết: đẩy nhau (va chạm hình elip vì nhãn nằm ngang), lò xo theo liên kết (trong cụm ngắn,
 * khác cụm dài và yếu), kéo về tâm cụm. state: {nodes:[{x,y,vx,vy,r,c,vis,fixed}], edges:[{s,t,type,w,vis}],
 * anchors, alpha}; s / t là chỉ số trong nodes. */
export function forceStep(state) {
  const N = state.nodes.filter((n) => n.vis);
  const a = state.alpha;
  for (let p = 0; p < N.length; p += 1) {
    for (let q = p + 1; q < N.length; q += 1) {
      const A = N[p];
      const B = N[q];
      let dx = B.x - A.x;
      let dy = B.y - A.y;
      const d2 = dx * dx + dy * dy || 1;
      const d = Math.sqrt(d2);
      const de = Math.hypot(dx / 2.3, dy);
      const min = (A.r + B.r) / 1.6 + 13;
      let f = (3000 * a) / Math.max(d2, 80);
      if (de < min) f += (min - de) * 0.45;
      dx /= d;
      dy /= d;
      A.vx -= dx * f; A.vy -= dy * f; B.vx += dx * f; B.vy += dy * f;
    }
  }
  for (const e of state.edges) {
    if (!e.vis) continue;
    const A = state.nodes[e.s];
    const B = state.nodes[e.t];
    const dx = B.x - A.x;
    const dy = B.y - A.y;
    const d = Math.hypot(dx, dy) || 1;
    const same = A.c === B.c;
    const rest = same ? (e.type === "co" ? 100 : 80) : 180;
    const k = same ? (e.type === "co" ? 0.02 + Math.min(e.w || 0, 12) * 0.002 : 0.05) : (e.type === "co" ? 0.004 : 0.012);
    const f = (d - rest) * k * a;
    A.vx += (dx / d) * f; A.vy += (dy / d) * f; B.vx -= (dx / d) * f; B.vy -= (dy / d) * f;
  }
  for (const n of N) {
    const an = state.anchors[n.c] || state.anchors[0];
    n.vx += (an.x - n.x) * 0.04 * a;
    n.vy += (an.y - n.y) * 0.04 * a;
    if (n.fixed) { n.vx = 0; n.vy = 0; continue; }
    n.vx *= 0.6; n.vy *= 0.6;
    n.x += n.vx; n.y += n.vy;
  }
}
