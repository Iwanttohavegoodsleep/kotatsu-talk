import { test } from "node:test";
import assert from "node:assert/strict";
import { renderRuby, renderMarkedRuby, escapeHtml } from "./ruby.js";

test("ruby for readings, plain text otherwise", () => {
  assert.equal(renderRuby([{ text: "食", reading: "た" }, { text: "べる", reading: null }]),
               "<ruby>食<rt>た</rt></ruby>べる");
});
test("escapes html in text and reading", () => {
  assert.equal(renderRuby([{ text: "<script>&\"'", reading: null }]),
               "&lt;script&gt;&amp;&quot;&#39;");
  assert.equal(renderRuby([{ text: "<b>", reading: "<i>" }]),
               "<ruby>&lt;b&gt;<rt>&lt;i&gt;</rt></ruby>");
});
test("newlines become <br>", () => {
  assert.equal(renderRuby([{ text: "あ\nい", reading: null }]), "あ<br>い");
});
test("escapeHtml", () => assert.equal(escapeHtml("a<b"), "a&lt;b"));

// --- renderMarkedRuby: the better sentence with its changed part marked -----

test("renderMarkedRuby wraps marked pieces in <em>, escapes everything", () => {
  assert.equal(
    renderMarkedRuby([
      { text: "公園", reading: "こうえん", mark: false },
      { text: "に", reading: null, mark: true },
      { text: "行きました。", reading: null, mark: false },
    ]),
    "<ruby>公園<rt>こうえん</rt></ruby><em>に</em>行きました。",
  );
});

test("renderMarkedRuby marks a whole ruby piece inside one <em>", () => {
  assert.equal(
    renderMarkedRuby([{ text: "公園", reading: "こうえん", mark: true }]),
    "<em><ruby>公園<rt>こうえん</rt></ruby></em>",
  );
});

test("renderMarkedRuby escapes html in marked text and readings", () => {
  assert.equal(
    renderMarkedRuby([{ text: "<script>&\"'", reading: null, mark: true }]),
    "<em>&lt;script&gt;&amp;&quot;&#39;</em>",
  );
  assert.equal(
    renderMarkedRuby([{ text: "<b>", reading: "<i>", mark: true }]),
    "<em><ruby>&lt;b&gt;<rt>&lt;i&gt;</rt></ruby></em>",
  );
  assert.equal(renderMarkedRuby([{ text: "あ\nい", reading: null, mark: true }]), "<em>あ<br>い</em>");
});

test("renderMarkedRuby with nothing marked equals renderRuby", () => {
  const segments = [
    { text: "食", reading: "た", mark: false },
    { text: "べる", reading: null, mark: false },
  ];
  assert.equal(renderMarkedRuby(segments), renderRuby(segments));
});
