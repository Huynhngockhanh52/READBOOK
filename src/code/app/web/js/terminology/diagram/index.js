// The diagram engine of a term page (design 18c § 3), pure part: layout of a diagram block and what each step shows.
// Drawing is draw.js, playing is player.js, the GIF is gif.js.
import { KINDS } from "./kinds.js";
import { budgetScene } from "./scenes/budget.js";
import { hubScene } from "./scenes/hub.js";
import { loopScene } from "./scenes/loop.js";
import { narrowScene } from "./scenes/narrow.js";
import { predictScene } from "./scenes/predict.js";
import { spaceScene } from "./scenes/space.js";
import { tokensScene } from "./scenes/tokens.js";

/** Kinds drawn as a scene (as the mock-ups): their own drawing and step logic, see scenes/. */
export const SCENES = { predict: predictScene, budget: budgetScene, narrow: narrowScene, space: spaceScene, hub: hubScene, loop: loopScene,
  tokens: tokensScene };

export const KIND_NAMES = { flow: "Luồng từng bước", layers: "Các lớp xếp chồng", compare: "So sánh A / B", bars: "Trọng số",
  matrix: "Ma trận", timeline: "Dòng thời gian", tree: "Cây khái niệm", weigh: "Chấm điểm và chọn", predict: "Dự đoán token tiếp theo",
  budget: "Ngân sách context", narrow: "Thu hẹp câu trả lời", space: "Không gian embedding", hub: "Kết nối qua giao thức chung",
  loop: "Vòng lặp quanh model", tokens: "Cắt văn bản thành token" };

/** {w, h, shapes} of a diagram; throws on an unknown kind. */
export function layoutOf(d) {
  const fn = KINDS[d.kind];
  if (!fn) throw new Error(`Sơ đồ kiểu "${d.kind}" chưa có`);
  return fn(d);
}

/** Ids visible at step `i`: those named by steps 0..i, plus those no step ever names (there from the start). */
export function visibleAt(d, i) {
  const named = new Set((d.steps || []).flatMap((s) => [...(s.show || []), ...(s.focus ? [s.focus] : [])]));
  const out = new Set();
  for (const s of layoutOf(d).shapes) if (s.ref && !named.has(s.ref)) out.add(s.ref);
  (d.steps || []).slice(0, i + 1).forEach((s) => (s.show || []).concat(s.focus ? [s.focus] : []).forEach((x) => out.add(x)));
  return out;
}
