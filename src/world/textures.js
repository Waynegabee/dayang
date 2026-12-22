// Every texture in the game is drawn here on canvases.
import * as THREE from 'three';
export const DISPLAY = '"WDXL Lubrifont TC", "Noto Sans TC", sans-serif', BODY = '"Noto Sans TC", "Microsoft JhengHei", sans-serif';
export function rng(seed) { let s = seed >>> 0 || 1; return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export function canvasTex(w, h, draw, { repeat, srgb = true, aniso = 8 } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = aniso; if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; if (Array.isArray(repeat)) t.repeat.set(...repeat); } return t;
}
const cache = new Map(); const memo = (k, f) => (cache.has(k) ? cache.get(k) : (cache.set(k, f()), cache.get(k)));

export const patterns = {
  tarp: () => memo('tarp', () => canvasTex(256, 256, (g) => { const cs = ['#c93a32', '#e9e6dc', '#2c5aa0', '#e9e6dc']; for (let i = 0; i < 8; i++) { g.fillStyle = cs[i % 4]; g.fillRect(i * 32, 0, 32, 256); } }, { repeat: true })),
  aloha: (bg = '#1c5c50', a = '#f0b23a', b = '#e2543c') => memo('aloha' + bg, () => canvasTex(512, 512, (g) => {
    g.fillStyle = bg; g.fillRect(0, 0, 512, 512); const r = rng(5);
    const leaf = (x, y, an, l, c) => { g.save(); g.translate(x, y); g.rotate(an); g.fillStyle = c; for (let i = 0; i < 7; i++) { g.beginPath(); g.ellipse(l * (i / 7), 0, l * 0.32 * (1 - i / 9), 5, (i % 2 ? 0.8 : -0.8), 0, 7); g.fill(); } g.restore(); };
    const flower = (x, y, s, c) => { g.save(); g.translate(x, y); g.fillStyle = c; for (let i = 0; i < 5; i++) { g.rotate(1.2566); g.beginPath(); g.ellipse(0, -s * 0.6, s * 0.36, s * 0.56, 0, 0, 7); g.fill(); } g.fillStyle = '#fff3cf'; g.beginPath(); g.arc(0, 0, s * 0.2, 0, 7); g.fill(); g.restore(); };
    const wrap = (f) => { for (const dx of [-512, 0, 512]) for (const dy of [-512, 0, 512]) { g.save(); g.translate(dx, dy); f(); g.restore(); } };
    for (let i = 0; i < 16; i++) { const x = r() * 512, y = r() * 512, an = r() * 6.28; wrap(() => leaf(x, y, an, 110, i % 2 ? '#2f8a6d' : '#154a41')); }
    for (let i = 0; i < 9; i++) { const x = (i % 3) * 170 + r() * 60, y = Math.floor(i / 3) * 170 + r() * 60, c = i % 2 ? a : b; wrap(() => flower(x, y, 48, c)); }
  }, { repeat: true })),
  plaid: (a = '#8d2f2a', b = '#1d1a1a', c = '#d8c9a8') => memo('pl' + a + b, () => canvasTex(256, 256, (g) => { g.fillStyle = a; g.fillRect(0, 0, 256, 256); g.globalAlpha = 0.55; g.fillStyle = b; g.fillRect(0, 40, 256, 70); g.fillRect(40, 0, 70, 256); g.globalAlpha = 0.6; g.fillStyle = c; g.fillRect(0, 180, 256, 8); g.fillRect(180, 0, 8, 256); }, { repeat: true })),
  camo: (cs = ['#4b5140', '#2f3429', '#767a5e', '#1e211c']) => memo('camo' + cs[0], () => canvasTex(256, 256, (g) => { const r = rng(9); g.fillStyle = cs[0]; g.fillRect(0, 0, 256, 256); for (let i = 0; i < 70; i++) { g.fillStyle = cs[1 + (i % 3)]; const x = r() * 256, y = r() * 256, s = 10 + r() * 20; for (const dx of [-256, 0, 256]) for (const dy of [-256, 0, 256]) { g.beginPath(); for (let k = 0; k < 7; k++) { const an = k * 0.9, q = s * (0.6 + 0.8 * Math.abs(Math.sin(i * 3.1 + k * 2.3))); g.lineTo(x + dx + Math.cos(an) * q * 1.4, y + dy + Math.sin(an) * q * 0.8); } g.fill(); } } }, { repeat: true })),
  pin: (bg = '#e8e3d6', l = '#b9b2a0') => memo('pin' + bg, () => canvasTex(128, 128, (g) => { g.fillStyle = bg; g.fillRect(0, 0, 128, 128); g.fillStyle = l; for (let i = 0; i < 4; i++) g.fillRect(i * 32 + 14, 0, 2, 128); }, { repeat: true })),
  waves: () => memo('waves', () => canvasTex(256, 256, (g) => { g.fillStyle = '#b3262b'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#e9b64a'; g.lineWidth = 5; for (let y = 0; y < 4; y++) for (let x = -1; x < 5; x++) for (let k = 1; k < 4; k++) { g.beginPath(); g.arc(x * 64 + (y % 2) * 32, y * 64 + 52, k * 13, Math.PI, 0); g.stroke(); } }, { repeat: true })),
};
// original tattoos: fish scales + waves, bolts + gears
export const tattoos = {
  scales: () => memo('tsc', () => canvasTex(512, 512, (g) => { g.clearRect(0, 0, 512, 512); g.strokeStyle = '#16323c'; g.lineWidth = 5; for (let y = 0; y < 13; y++) for (let x = -1; x < 11; x++) { g.beginPath(); g.arc(x * 52 + (y % 2) * 26, y * 40, 28, 0.15, Math.PI - 0.15); g.stroke(); if ((x + y) % 3 === 0) { g.fillStyle = 'rgba(150,44,40,.6)'; g.fill(); } } }, { repeat: true })),
  gears: () => memo('tge', () => canvasTex(512, 512, (g) => { g.clearRect(0, 0, 512, 512); g.strokeStyle = g.fillStyle = '#1b2329'; const r = rng(4); for (let i = 0; i < 9; i++) { const x = (i % 3) * 170 + 80, y = Math.floor(i / 3) * 170 + 80, s = 46 + r() * 24; g.lineWidth = 9; g.beginPath(); g.arc(x, y, s, 0, 7); g.stroke(); for (let k = 0; k < 10; k++) { const a = k * 0.628; g.save(); g.translate(x + Math.cos(a) * (s + 9), y + Math.sin(a) * (s + 9)); g.rotate(a); g.fillRect(-7, -8, 14, 16); g.restore(); } g.beginPath(); g.arc(x, y, s * 0.35, 0, 7); g.stroke(); } }, { repeat: true })),
};
// lettering decal for shirts and aprons
export function decal(text, { w = 512, h = 256, fg = '#f2ead8', bg, size = 150, sub, ring, rect, stroke } = {}) {
  const tex = canvasTex(w, h, (g) => {
    if (bg) { g.fillStyle = bg; g.fillRect(0, 0, w, h); }
    g.fillStyle = g.strokeStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
    if (ring) { g.lineWidth = 12; g.beginPath(); g.arc(w / 2, h / 2, Math.min(w, h) / 2 - 12, 0, 7); g.stroke(); }
    g.font = `${size}px ${DISPLAY}`; if (stroke) { g.lineWidth = 12; g.strokeStyle = stroke; g.lineJoin = 'round'; g.strokeText(text, w / 2, h / 2 - (sub ? h * 0.12 : 0)); }
    g.fillText(text, w / 2, h / 2 - (sub ? h * 0.12 : 0)); if (sub) { g.font = `${size * 0.32}px ${DISPLAY}`; g.fillText(sub, w / 2, h * 0.82); }
  });
  return { tex, rect: rect || [0, 1.25, 0.24, 0.12] };
}
