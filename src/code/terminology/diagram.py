"""The ```diagram``` block of a term page (design 18c § 3): one JSON object the web draws and plays step by step.

{"kind": one of KINDS, "title": "...", ...data of the kind..., "steps": [{"say": "...", "show": [id…], "focus": id?}]}
Every id named by a step must exist in the data. checkDiagram() returns the object or raises ValueError saying what is
wrong (the writer then asks the model once more).
"""
from __future__ import annotations

MAX_STEPS = 8
KINDS = ("flow", "layers", "compare", "bars", "matrix", "timeline", "tree", "weigh", "predict", "budget", "narrow", "space", "hub", "loop",
         "tokens")
WEIGH_MAX = 8                                # items of a weigh diagram
CONTEXT_MAX, ROUNDS_MAX = 12, 3              # predict: tokens of the context, rounds of prediction


def _need(cond: bool, why: str) -> None:
    if not cond:
        raise ValueError(why)


def _items(d: dict, key: str, fields: tuple[str, ...]) -> list[dict]:
    items = d.get(key)
    _need(isinstance(items, list) and len(items) >= 1, f"'{key}' phải là danh sách có ít nhất 1 phần")
    for it in items:
        _need(isinstance(it, dict), f"mỗi phần của '{key}' phải là object")
        for f in fields:
            _need(isinstance(it.get(f), str) and it[f].strip() != "", f"'{key}' thiếu '{f}'")
    return items


def _tree(node: dict, out: set[str]) -> None:
    _need(isinstance(node, dict) and isinstance(node.get("id"), str) and isinstance(node.get("label"), str), "nút cây cần id và label")
    out.add(node["id"])
    for kid in node.get("children") or []:
        _tree(kid, out)


def _weigh(d: dict) -> set[str]:
    """weigh: a query scores every item (arcs), the best `top` are mixed into a bar, maybe a result under it. Parts a
    step can show: each item, and `query`, `scores`, `merge`, plus `chips` / `result` when the diagram has them."""
    _need(isinstance(d.get("query"), str) and d["query"].strip() != "", "weigh cần 'query' (câu hỏi / phần đang xét)")
    items = _items(d, "items", ("id", "label"))
    _need(2 <= len(items) <= WEIGH_MAX, f"weigh cần 2–{WEIGH_MAX} phần trong 'items'")
    _need(all(isinstance(x.get("score"), (int, float)) and not isinstance(x.get("score"), bool) for x in items), "mỗi phần cần 'score' là số")
    top = d.get("top", len(items))
    _need(isinstance(top, int) and 1 <= top <= len(items), f"'top' phải là số 1–{len(items)}")
    ids = {x["id"] for x in items} | {"query", "scores", "merge"}
    if d.get("chips"):
        ids.add("chips")
    if d.get("result"):
        ids.add("result")
    return ids


def _number(x: object) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _predict(d: dict) -> set[str]:
    """predict: an LLM writing token by token. `context` tokens go in, each round gives a distribution over the next
    token (`options` with `p`) and the `pick` is added to the text. Parts: `context`, `model`, `dist<i>`, `pick<i>`."""
    ctx = d.get("context")
    _need(isinstance(ctx, list) and 1 <= len(ctx) <= CONTEXT_MAX and all(isinstance(t, str) and t.strip() for t in ctx),
          f"predict cần 'context': 1–{CONTEXT_MAX} token")
    rounds = d.get("rounds")
    _need(isinstance(rounds, list) and 1 <= len(rounds) <= ROUNDS_MAX, f"predict cần 'rounds': 1–{ROUNDS_MAX} vòng")
    for i, r in enumerate(rounds, start=1):
        opts = r.get("options") if isinstance(r, dict) else None
        _need(isinstance(opts, list) and 2 <= len(opts) <= 6, f"vòng {i}: 'options' cần 2–6 token")
        for o in opts:
            _need(isinstance(o, dict) and isinstance(o.get("label"), str) and o["label"].strip() != "", f"vòng {i}: mỗi option cần 'label'")
            _need(_number(o.get("p")) and 0 <= o["p"] <= 1, f"vòng {i}: mỗi option cần 'p' là số 0–1")
        _need(r.get("pick") in {o["label"] for o in opts}, f"vòng {i}: 'pick' phải là một label trong options")
    return {"context", "model"} | {f"{p}{i}" for i in range(1, len(rounds) + 1) for p in ("dist", "pick")}


def _budget(d: dict) -> set[str]:
    """budget: a fixed `capacity` (a context window) and the `parts` that want in; `fill` pours them all in, each of
    the `stages` then changes some sizes (select, compress, trim). Parts: `fill`, each stage id, each part id (focus)."""
    _need(_number(d.get("capacity")) and d["capacity"] > 0, "budget cần 'capacity' là số > 0")
    parts = _items(d, "parts", ("id", "label"))
    _need(2 <= len(parts) <= 8, "budget cần 2–8 phần trong 'parts'")
    _need(all(_number(p.get("size")) and p["size"] >= 0 for p in parts), "mỗi phần cần 'size' là số ≥ 0")
    ids = {p["id"] for p in parts}
    _need(d.get("key") in (None, "") or d["key"] in ids, "'key' phải là id của một phần (phần không được cắt, như câu hỏi)")
    stages = d.get("stages") or []
    _need(isinstance(stages, list) and len(stages) <= 4, "'stages' có tối đa 4 bước xử lý")
    seen = {"fill"} | ids
    for s in stages:
        _need(isinstance(s, dict) and isinstance(s.get("id"), str) and s["id"] not in seen, "mỗi stage cần 'id' riêng (khác 'fill' và id các phần)")
        seen.add(s["id"])
        sizes = s.get("sizes")
        _need(isinstance(sizes, dict) and all(k in ids and _number(v) and v >= 0 for k, v in sizes.items()),
              f"stage '{s['id']}': 'sizes' chỉ đổi size (số ≥ 0) của các phần có trong 'parts'")
    return seen


def _text(d: dict, key: str, why: str) -> str:
    _need(isinstance(d.get(key), str) and d[key].strip() != "", why)
    return d[key]


def _narrow(d: dict) -> set[str]:
    """narrow: a bare prompt (`task`) and its vague `answer`; each of the `parts` (role, context, example, format…)
    added in turn, with the sample answer after it. Parts: the part ids."""
    _text(d, "task", "narrow cần 'task' (prompt trần)")
    _text(d, "answer", "narrow cần 'answer' (câu trả lời của prompt trần)")
    parts = _items(d, "parts", ("id", "label", "text", "answer"))
    _need(1 <= len(parts) <= 5, "narrow cần 1–5 phần trong 'parts'")
    return {p["id"] for p in parts}


def _space(d: dict) -> set[str]:
    """space: chunks grouped by topic, each with its similarity `score` (0–1) to the `query`; the `top` nearest go
    into the prompt, then the `answer`. Parts: points, query, nearest, prompt, answer."""
    _text(d, "query", "space cần 'query' (câu hỏi)")
    groups = d.get("groups")
    _need(isinstance(groups, list) and 2 <= len(groups) <= 4, "space cần 2–4 nhóm trong 'groups'")
    total = 0
    for g in groups:
        _need(isinstance(g, dict) and isinstance(g.get("name"), str), "mỗi nhóm cần 'name'")
        items = _items(g, "items", ("label",))
        _need(len(items) <= 4, "mỗi nhóm tối đa 4 chunk")
        _need(all(_number(x.get("score")) and 0 <= x["score"] <= 1 for x in items), "mỗi chunk cần 'score' là số 0–1")
        total += len(items)
    _need(4 <= total <= 12, "space cần 4–12 chunk")
    top = d.get("top", 2)
    _need(isinstance(top, int) and 1 <= top < total, f"'top' phải là số 1–{total - 1}")
    return {"points", "query", "nearest", "prompt", "answer"}


def _hub(d: dict) -> set[str]:
    """hub: apps (`left`) and tools (`right`): L × R direct integrations, then L + R through the `hub`, then one
    `call` from an app to a tool and back. Parts: direct, hub, links, request, response."""
    for side, lo, hi in (("left", 2, 5), ("right", 2, 6)):
        xs = d.get(side)
        _need(isinstance(xs, list) and lo <= len(xs) <= hi and all(isinstance(x, str) and x.strip() for x in xs), f"hub cần '{side}': {lo}–{hi} tên")
    call = d.get("call")
    if call is not None:
        _need(isinstance(call, dict) and call.get("from") in d["left"] and call.get("to") in d["right"],
              "'call' cần 'from' (một tên bên left) và 'to' (một tên bên right)")
    return {"direct", "hub", "links", "request", "response"}


def _loop(d: dict) -> set[str]:
    """loop: the `stations` of the harness around the model, a run `log`; a step lights the stations it names and
    shows its log lines. Parts: station ids, log ids, center, done."""
    stations = _items(d, "stations", ("id", "label"))
    _need(3 <= len(stations) <= 6, "loop cần 3–6 trạm trong 'stations'")
    log = d.get("log") or []
    _need(isinstance(log, list) and len(log) <= 7, "'log' tối đa 7 dòng")
    if log:
        _items(d, "log", ("id", "text"))
    ids = [s["id"] for s in stations] + [x["id"] for x in log]
    _need(len(set(ids)) == len(ids) and not {"center", "done"} & set(ids), "id các trạm và dòng log phải khác nhau (và khác center, done)")
    return set(ids) | {"center", "done"}


def _tokens(d: dict) -> set[str]:
    """tokens: 1–3 sample `rows` ({id, label, text, tokens: [{t, id?}]}); steps show rows, then `split`, `ids`, `count`."""
    rows = _items(d, "rows", ("id", "text"))
    _need(len(rows) <= 3, "tokens cần 1–3 dòng trong 'rows'")
    for r in rows:
        toks = r.get("tokens")
        _need(isinstance(toks, list) and 1 <= len(toks) <= 40, f"dòng '{r['id']}': 'tokens' cần 1–40 token")
        _need(all(isinstance(t, dict) and isinstance(t.get("t"), str) and t["t"] != "" for t in toks), f"dòng '{r['id']}': mỗi token cần 't'")
        _need(all(t.get("id") is None or (isinstance(t["id"], int) and not isinstance(t["id"], bool)) for t in toks), f"dòng '{r['id']}': 'id' của token là số nguyên")
    ids = {r["id"] for r in rows}
    _need(len(ids) == len(rows) and not ids & {"split", "ids", "count"}, "id các dòng phải khác nhau (và khác split, ids, count)")
    return ids | {"split", "ids", "count"}


def idsOf(d: dict) -> set[str]:
    """Every id a step may show or focus, for the kind of `d` (checks the shape of the data on the way)."""
    kind = d.get("kind")
    if kind == "flow":
        ids = {n["id"] for n in _items(d, "nodes", ("id", "label"))}
        for e in d.get("edges") or []:
            _need(isinstance(e, list) and len(e) >= 2 and e[0] in ids and e[1] in ids, f"cạnh {e!r} nối id không có")
        return ids
    if kind == "layers":
        return {x["id"] for x in _items(d, "layers", ("id", "label"))}
    if kind == "compare":
        ids = set()
        for side in ("a", "b"):
            s = d.get(side)
            _need(isinstance(s, dict) and isinstance(s.get("title"), str), f"thiếu bên '{side}'")
            ids |= {x["id"] for x in _items(s, "items", ("id", "text"))}
        return ids
    if kind == "bars":
        items = _items(d, "items", ("id", "label"))
        _need(all(isinstance(x.get("value"), (int, float)) for x in items), "mỗi cột cần 'value' là số")
        return {x["id"] for x in items}
    if kind == "matrix":
        rows, cols, cells = d.get("rows"), d.get("cols"), d.get("cells")
        _need(isinstance(rows, list) and rows and isinstance(cols, list) and cols, "ma trận cần rows và cols")
        _need(isinstance(cells, list) and len(cells) == len(rows) and all(isinstance(r, list) and len(r) == len(cols) for r in cells),
              "cells phải có đủ số hàng × số cột")
        return ({f"r{i}c{j}" for i in range(len(rows)) for j in range(len(cols))} | {f"row{i}" for i in range(len(rows))}
                | {f"col{j}" for j in range(len(cols))})
    if kind == "timeline":
        return {x["id"] for x in _items(d, "events", ("id", "when", "label"))}
    if kind == "tree":
        out: set[str] = set()
        _tree(d.get("root"), out)
        return out
    if kind == "weigh":
        return _weigh(d)
    if kind == "predict":
        return _predict(d)
    if kind == "budget":
        return _budget(d)
    if kind in ("narrow", "space", "hub", "loop", "tokens"):
        return {"narrow": _narrow, "space": _space, "hub": _hub, "loop": _loop, "tokens": _tokens}[kind](d)
    raise ValueError(f"kind '{kind}' không có (chọn: {', '.join(KINDS)})")


def checkDiagram(d: object) -> dict:
    _need(isinstance(d, dict), "sơ đồ phải là một object JSON")
    _need(d.get("kind") in KINDS, f"kind '{d.get('kind')}' không có (chọn: {', '.join(KINDS)})")
    ids = idsOf(d)
    steps = d.get("steps")
    _need(isinstance(steps, list) and 1 <= len(steps) <= MAX_STEPS, f"steps phải có 1–{MAX_STEPS} bước")
    for i, s in enumerate(steps, start=1):
        _need(isinstance(s, dict) and isinstance(s.get("say"), str) and s["say"].strip() != "", f"bước {i} thiếu câu 'say'")
        show = s.get("show") or []
        _need(isinstance(show, list), f"bước {i}: 'show' phải là danh sách id")
        for x in show + ([s["focus"]] if s.get("focus") else []):
            _need(x in ids, f"bước {i} nhắc id '{x}' không có trong sơ đồ")
    return d
