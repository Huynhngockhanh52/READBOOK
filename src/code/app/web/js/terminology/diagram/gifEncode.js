// A small GIF89a encoder (pure, no library): one global palette of at most 256 colours shared by every frame, each
// frame a full image with its own delay, looping forever. Used by "Lưu GIF" of the diagram player.

/** Up to 256 colours for the frames: colours counted on a 5-bit grid, the most used kept (each the mean of its cell). */
export function paletteOf(frameList) {
  const cells = new Map();
  for (const px of frameList) {
    for (let i = 0; i < px.length; i += 4) {
      const key = ((px[i] >> 3) << 10) | ((px[i + 1] >> 3) << 5) | (px[i + 2] >> 3);
      const c = cells.get(key) || cells.set(key, [0, 0, 0, 0]).get(key);
      c[0] += px[i]; c[1] += px[i + 1]; c[2] += px[i + 2]; c[3] += 1;
    }
  }
  return [...cells.values()].sort((a, b) => b[3] - a[3]).slice(0, 256)
    .map(([r, g, b, n]) => [Math.round(r / n), Math.round(g / n), Math.round(b / n)]);
}

function nearest(pal) {
  const memo = new Map();
  return (r, g, b) => {
    const key = (r << 16) | (g << 8) | b;
    let best = memo.get(key);
    if (best !== undefined) return best;
    let dist = Infinity;
    for (let i = 0; i < pal.length; i++) {
      const dr = pal[i][0] - r, dg = pal[i][1] - g, db = pal[i][2] - b, d = dr * dr * 2 + dg * dg * 4 + db * db * 3;
      if (d < dist) { dist = d; best = i; }
    }
    memo.set(key, best);
    return best;
  };
}

/** LZW of the palette indexes, packed into GIF sub-blocks. */
function lzw(indexes, minSize) {
  const clear = 1 << minSize, end = clear + 1, out = [];
  let size = minSize + 1, next = end + 1, acc = 0, bits = 0, dict = new Map();
  const put = (code) => {
    acc |= code << bits; bits += size;
    while (bits >= 8) { out.push(acc & 255); acc >>= 8; bits -= 8; }
  };
  put(clear);
  let cur = indexes[0];
  for (let i = 1; i < indexes.length; i++) {
    const k = indexes[i], key = cur * 4096 + k, hit = dict.get(key);
    if (hit !== undefined) { cur = hit; continue; }
    put(cur);
    if (next < 4096) {
      dict.set(key, next++);
      if (next > 1 << size && size < 12) size++;
    } else { put(clear); dict = new Map(); size = minSize + 1; next = end + 1; }
    cur = k;
  }
  put(cur);
  put(end);
  if (bits > 0) out.push(acc & 255);
  const blocks = [];
  for (let i = 0; i < out.length; i += 255) blocks.push(Math.min(255, out.length - i), ...out.slice(i, i + 255));
  return blocks;
}

/** {width, height, frames: [{pixels: RGBA Uint8ClampedArray, delay: ms}]} → the bytes of a looping GIF. */
export function encodeGif({ width, height, frames }) {
  const pal = paletteOf(frames.map((f) => f.pixels));
  const bitsPal = Math.max(1, Math.ceil(Math.log2(Math.max(2, pal.length))));
  const size = 1 << bitsPal, find = nearest(pal);
  const u16 = (n) => [n & 255, (n >> 8) & 255];
  const out = [...[..."GIF89a"].map((c) => c.charCodeAt(0)), ...u16(width), ...u16(height), 0xf0 | (bitsPal - 1), 0, 0];
  for (let i = 0; i < size; i++) out.push(...(pal[i] || [0, 0, 0]));
  out.push(0x21, 0xff, 11, ...[..."NETSCAPE2.0"].map((c) => c.charCodeAt(0)), 3, 1, 0, 0, 0);   // loop forever
  const minSize = Math.max(2, bitsPal);
  for (const f of frames) {
    out.push(0x21, 0xf9, 4, 0, ...u16(Math.round((f.delay || 100) / 10)), 0, 0);
    out.push(0x2c, 0, 0, 0, 0, ...u16(width), ...u16(height), 0);
    const idx = new Array(width * height);
    for (let i = 0, p = 0; i < idx.length; i++, p += 4) idx[i] = find(f.pixels[p], f.pixels[p + 1], f.pixels[p + 2]);
    out.push(minSize, ...lzw(idx, minSize), 0);
  }
  out.push(0x3b);
  return Uint8Array.from(out);
}
