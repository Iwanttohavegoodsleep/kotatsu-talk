import { test } from "node:test";
import assert from "node:assert/strict";
import { REVEAL_FALLBACK_MS, revealDelays, renderRevealRuby } from "./reveal.js";

test("revealDelays spreads the units over 0 … duration × 0.9", () => {
  const d = revealDelays(5, 1000);
  assert.equal(d.length, 5);
  assert.equal(d[0], 0);
  for (let i = 1; i < d.length; i++) assert.ok(d[i] >= d[i - 1], "non-decreasing");
  assert.ok(d[d.length - 1] <= 900, "ends within 90% of the audio");
});

test("revealDelays(0, …) is empty; revealDelays(n, 0) is all zeros", () => {
  assert.deepEqual(revealDelays(0, 1000), []);
  assert.deepEqual(revealDelays(-2, 1000), []);
  assert.deepEqual(revealDelays(3, 0), [0, 0, 0]);
});

test("REVEAL_FALLBACK_MS is 15000 (a safety net, not a timing guess)", () => {
  assert.equal(REVEAL_FALLBACK_MS, 15000);
});

test("renderRevealRuby wraps every character and every ruby in a .ch unit", () => {
  const { html, count } = renderRevealRuby([{ text: "あい", reading: null }, { text: "何", reading: "なに" }]);
  assert.equal(count, 3);
  assert.equal(html, '<span class="ch">あ</span><span class="ch">い</span><ruby class="ch">何<rt>なに</rt></ruby>');
});

test("renderRevealRuby escapes html: no real tags from the text", () => {
  const { html, count } = renderRevealRuby([{ text: "<b>", reading: null }]);
  assert.equal(count, 3);
  assert.equal(html, '<span class="ch">&lt;</span><span class="ch">b</span><span class="ch">&gt;</span>');
  assert.ok(!html.includes("<b>"));
});

test("renderRevealRuby keeps \\n as <br>, not a unit", () => {
  const { html, count } = renderRevealRuby([{ text: "a\nb", reading: null }]);
  assert.equal(count, 2);
  assert.equal(html, '<span class="ch">a</span><br><span class="ch">b</span>');
});

test("renderRevealRuby escapes the reading too", () => {
  const { html, count } = renderRevealRuby([{ text: "<i>", reading: "<b>" }]);
  assert.equal(count, 1);
  assert.equal(html, '<ruby class="ch">&lt;i&gt;<rt>&lt;b&gt;</rt></ruby>');
});
