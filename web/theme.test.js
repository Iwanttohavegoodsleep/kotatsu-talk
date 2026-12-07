import { test } from "node:test";
import assert from "node:assert/strict";
import { THEME_KEY, loadTheme, nextTheme } from "./theme.js";

test("loadTheme(null) is dark (the default)", () => {
  assert.equal(loadTheme(null), "dark");
});

test("loadTheme('light') is light", () => {
  assert.equal(loadTheme("light"), "light");
});

test("loadTheme('blue') — stored junk — is dark", () => {
  assert.equal(loadTheme("blue"), "dark");
});

test("nextTheme('dark') is light", () => {
  assert.equal(nextTheme("dark"), "light");
});

test("nextTheme('light') is dark", () => {
  assert.equal(nextTheme("light"), "dark");
});

test("THEME_KEY is the localStorage key", () => {
  assert.equal(THEME_KEY, "tutor-theme");
});
