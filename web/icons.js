// Inline SVG line icons. These constants are trusted markup: the only HTML
// strings the page inserts besides renderRuby / renderRevealRuby output.

const svg = (d, w = 16) =>
  `<svg class="ic" width="${w}" height="${w}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;

export const MIC = svg('<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v5"/>');
export const SEND = svg('<path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7z"/>', 14);
export const PLAY = svg('<polygon points="7 4 20 12 7 20 7 4"/>', 13);
export const TRANSLATE = svg('<path d="M4 5h8M8 3v2M6 5c0 4 3 7 6 8M10 5c0 3-3 7-6 8M13 21l4-9 4 9M14.5 18h5"/>', 13);
export const SUN = svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>', 15);
export const MOON = svg('<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>', 15);
export const END = svg('<path d="M18 6 6 18M6 6l12 12"/>', 14);
export const SPARK = '<svg class="spark" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z"/></svg>';
