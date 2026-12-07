// The dark/light theme, remembered in localStorage. Pure functions, no DOM,
// so node --test can cover them.

export const THEME_KEY = "tutor-theme";

// Anything but "light" (including junk from an older version) means dark.
export function loadTheme(stored) {
  return stored === "light" ? "light" : "dark";
}

export function nextTheme(theme) {
  return theme === "dark" ? "light" : "dark";
}
