// The GIF encoder of "Lưu GIF" (js/terminology/diagram/gifEncode.js): a header, a palette, one image per frame with
// its delay, LZW data that decodes back to the same palette indexes.
import assert from "node:assert/strict";
import { test } from "node:test";
import { encodeGif, paletteOf } from "../../src/code/app/web/js/terminology/diagram/gifEncode.js";

function rgba(w, h, at) {
  const px = new Uint8ClampedArray(w * h * 4);
  for (let i = 0; i < w * h; i++) { const [r, g, b] = at(i % w, Math.floor(i / w)); px.set([r, g, b, 255], i * 4); }
  return px;
}

/** A small GIF reader for the test: palette, then for each image its delay and decoded indexes. */
function readGif(bytes) {
  let p = 6;
  const w = bytes[p] | (bytes[p + 1] << 8), h = bytes[p + 2] | (bytes[p + 3] << 8), flags = bytes[p + 4];
  p += 7;
  const size = 2 << (flags & 7), pal = [];
  for (let i = 0; i < size; i++) pal.push([bytes[p + 3 * i], bytes[p + 3 * i + 1], bytes[p + 3 * i + 2]]);
  p += 3 * size;
  const frames = [];
  let delay = 0;
  while (bytes[p] !== 0x3b) {
    if (bytes[p] === 0x21) {
      if (bytes[p + 1] === 0xf9) delay = bytes[p + 4] | (bytes[p + 5] << 8);
      p += 2;
      while (bytes[p]) p += bytes[p] + 1;
      p += 1;
    } else if (bytes[p] === 0x2c) {
      p += 10;
      const min = bytes[p++];
      const data = [];
      while (bytes[p]) { data.push(...bytes.slice(p + 1, p + 1 + bytes[p])); p += bytes[p] + 1; }
      p += 1;
      frames.push({ delay, idx: lzwDecode(data, min, w * h) });
    } else throw new Error(`bad block ${bytes[p]}`);
  }
  return { w, h, pal, frames };
}

function lzwDecode(data, min, count) {
  const clear = 1 << min, end = clear + 1, out = [];
  let size = min + 1, dict = [], prev = null, bit = 0;
  const reset = () => { dict = Array.from({ length: clear }, (_, i) => [i]); dict.push([], []); size = min + 1; prev = null; };
  reset();
  while (out.length < count) {
    let code = 0;
    for (let i = 0; i < size; i++, bit++) code |= ((data[bit >> 3] >> (bit & 7)) & 1) << i;
    if (code === clear) { reset(); continue; }
    if (code === end) break;
    const entry = code < dict.length ? dict[code] : [...prev, prev[0]];
    out.push(...entry);
    if (prev) dict.push([...prev, entry[0]]);
    prev = entry;
    if (dict.length === 1 << size && size < 12) size++;
  }
  return out;
}

test("two frames come back with their delays and pixels", () => {
  const w = 40, h = 30;
  const f1 = rgba(w, h, (x) => (x < 20 ? [255, 255, 255] : [30, 90, 200]));
  const f2 = rgba(w, h, (x, y) => (y < 15 ? [200, 40, 40] : [255, 255, 255]));
  const bytes = encodeGif({ width: w, height: h, frames: [{ pixels: f1, delay: 120 }, { pixels: f2, delay: 300 }] });
  assert.equal(String.fromCharCode(...bytes.slice(0, 6)), "GIF89a");
  assert.equal(bytes.at(-1), 0x3b);
  const g = readGif(bytes);
  assert.equal(g.w, w); assert.equal(g.h, h);
  assert.deepEqual(g.frames.map((f) => f.delay), [12, 30]);
  const colour = (f, x, y) => g.pal[g.frames[f].idx[y * w + x]];
  assert.deepEqual(colour(0, 5, 5), [255, 255, 255]);
  assert.deepEqual(colour(0, 30, 5), [30, 90, 200]);
  assert.deepEqual(colour(1, 5, 5), [200, 40, 40]);
});

test("many colours fold into at most 256, each pixel mapped to a near one", () => {
  const w = 64, h = 64, f = rgba(w, h, (x, y) => [x * 4, y * 4, (x + y) * 2]);
  const pal = paletteOf([f]);
  assert.ok(pal.length <= 256 && pal.length > 16);
  const g = readGif(encodeGif({ width: w, height: h, frames: [{ pixels: f, delay: 100 }] }));
  const [r, gg, b] = g.pal[g.frames[0].idx[10 * w + 10]];
  assert.ok(Math.abs(r - 40) < 24 && Math.abs(gg - 40) < 24 && Math.abs(b - 40) < 24);
});

test("a noisy frame fills the LZW table (reset at 4096 codes) and still decodes", () => {
  const w = 200, h = 150;
  let s = 7;
  const rnd = () => (s = (s * 1103515245 + 12345) & 0x7fffffff) % 6;
  const cols = [[0, 0, 0], [255, 255, 255], [200, 30, 30], [30, 200, 30], [30, 30, 200], [240, 200, 20]];
  const want = Array.from({ length: w * h }, () => rnd());
  const f = rgba(w, h, (x, y) => cols[want[y * w + x]]);
  const g = readGif(encodeGif({ width: w, height: h, frames: [{ pixels: f, delay: 100 }] }));
  assert.equal(g.frames[0].idx.length, w * h);
  for (let i = 0; i < w * h; i += 97) assert.deepEqual(g.pal[g.frames[0].idx[i]], cols[want[i]], `pixel ${i}`);
});
