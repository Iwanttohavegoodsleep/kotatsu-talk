import { test } from "node:test";
import assert from "node:assert/strict";
import { renderRuby, escapeHtml } from "./ruby.js";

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
