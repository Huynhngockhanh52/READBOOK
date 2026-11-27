// node --test tests/web   (pytest chạy file này qua tests/translate/test_markdown_js.py)
import assert from "node:assert/strict";
import { test } from "node:test";
import { renderMarkdown } from "../../src/code/app/web/js/translate/markdown.js";

const r = (md, opts) => renderMarkdown(md, opts);

test("headings, paragraphs, emphasis, code", () => {
  assert.equal(r("# Chương 1\n\nĐoạn **đậm** và *nghiêng*, `x < 1`."),
    "<h1>Chương 1</h1>\n<p>Đoạn <strong>đậm</strong> và <em>nghiêng</em>, <code>x &lt; 1</code>.</p>");
});

test("raw HTML is shown as text, never as tags", () => {
  const html = r("<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>");
  assert.ok(!html.includes("<script"));
  assert.ok(!html.includes("<img"));
  assert.ok(html.includes("&lt;script&gt;alert(1)&lt;/script&gt;"));
});

test("escaped characters stay literal", () => {
  assert.equal(r("Có dấu \\*sao\\* và a\\_b"), "<p>Có dấu *sao* và a_b</p>");
  assert.equal(r("snake_case_name stays"), "<p>snake_case_name stays</p>");
});

test("fenced code keeps text exactly", () => {
  assert.equal(r("```python\nif a < b:\n    print('**x**')\n```"),
    '<pre><code class="lang-python">if a &lt; b:\n    print(&#39;**x**&#39;)</code></pre>');
});

test("lists, nested lists, ordered lists", () => {
  assert.equal(r("- một\n- hai\n  - con\n- ba"),
    "<ul><li>một</li><li>hai<ul><li>con</li></ul></li><li>ba</li></ul>");
  assert.equal(r("1. a\n2. b"), "<ol><li>a</li><li>b</li></ol>");
});

test("tables with escaped pipe", () => {
  assert.equal(r("| a | b |\n| --- | --- |\n| 1 | 2\\|3 |"),
    "<table><thead><tr><th>a</th><th>b</th></tr></thead><tbody><tr><td>1</td><td>2|3</td></tr></tbody></table>");
});

test("blockquote and rule", () => {
  assert.equal(r("> Định nghĩa\n\n---"), "<blockquote><p>Định nghĩa</p></blockquote>\n<hr>");
});

test("images go through the image callback; unknown images are dropped", () => {
  const image = (src) => (src.startsWith("img/") ? `/api/x/${src.slice(4)}` : null);
  assert.equal(r("![Hình 1. Kiến trúc \\[mẫu\\]](img/01.1.jpg)", { image }),
    '<p><img src="/api/x/01.1.jpg" alt="Hình 1. Kiến trúc [mẫu]" loading="lazy"></p>');
  assert.equal(r("![a](http://evil/x.png)", { image }), "<p></p>");
});

test("links only for http(s)", () => {
  assert.equal(r("[OWASP](https://owasp.org) và [x](javascript:alert(1))"),
    '<p><a href="https://owasp.org" target="_blank" rel="noopener noreferrer">OWASP</a> và x</p>');
});

test("hard line break and soft wrap", () => {
  assert.equal(r("dòng một  \ndòng hai\nvẫn đoạn"), "<p>dòng một<br>dòng hai vẫn đoạn</p>");
});

test("empty and missing input", () => {
  assert.equal(r(""), "");
  assert.equal(r(null), "");
});

// ---------- final review fixes ----------
test("numbered steps split by code blocks keep their numbers", () => {
  assert.equal(r("1. Cài đặt:\n\n```bash\npip install x\n```\n\n2. Chạy\n\n3. Xong"),
    '<ol><li>Cài đặt:</li></ol>\n<pre><code class="lang-bash">pip install x</code></pre>\n<ol start="2"><li>Chạy</li><li>Xong</li></ol>');
});

test("a code fence inside a list item keeps its lines and indentation", () => {
  assert.equal(r("- Mục:\n  ```python\n  if a < b:\n      print(1)\n  ```\n- Sau"),
    '<ul><li>Mục:<pre><code class="lang-python">if a &lt; b:\n    print(1)</code></pre></li><li>Sau</li></ul>');
});

test("<br> in table cells is a line break, other tags stay text", () => {
  assert.equal(r("| a | b |\n| --- | --- |\n| x<br>y | z<BR/><b>k</b> |"),
    "<table><thead><tr><th>a</th><th>b</th></tr></thead><tbody><tr><td>x<br>y</td><td>z<br>&lt;b&gt;k&lt;/b&gt;</td></tr></tbody></table>");
});

test("NUL characters in the source cannot freeze the page", () => {
  assert.equal(r("`\u00000\u0000` và \u0000"), "<p><code>0</code> và </p>");
});

test("an image inside a link URL never ends up in an attribute", () => {
  const image = (src) => `/api/x/${src}`;
  const html = r("[a](http://x![b](img/c.png))", { image });
  assert.ok(!/href="[^"]*</.test(html), html);
});
