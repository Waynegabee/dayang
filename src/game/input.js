import { noInput } from './sim.js';
export const noIn = noInput;
const down = new Set(), hit = new Set(); let listeners = [];
addEventListener('keydown', (e) => { if (e.target.tagName === 'INPUT' && e.target.type === 'text') return; if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.code)) e.preventDefault(); if (e.repeat) return; down.add(e.code); hit.add(e.code); for (const l of [...listeners]) l(e.code, e); });
addEventListener('keyup', (e) => down.delete(e.code)); addEventListener('blur', () => down.clear());
export const onKey = (f) => { listeners.push(f); return () => { listeners = listeners.filter((q) => q !== f); }; };
export const KEYS = {
  solo: { up: ['KeyW', 'ArrowUp'], down: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'], light: ['KeyJ'], heavy: ['KeyK'], grab: ['KeyL'], block: ['KeyI'], taunt: ['KeyU'], dash: ['Space', 'ShiftLeft'] },
  p1: { up: ['KeyW'], down: ['KeyS'], left: ['KeyA'], right: ['KeyD'], light: ['KeyF'], heavy: ['KeyG'], grab: ['KeyH'], block: ['KeyR'], taunt: ['KeyT'], dash: ['Space', 'ShiftLeft'] },
  p2: { up: ['ArrowUp'], down: ['ArrowDown'], left: ['ArrowLeft'], right: ['ArrowRight'], light: ['Numpad1', 'KeyJ'], heavy: ['Numpad2', 'KeyK'], grab: ['Numpad3', 'KeyL'], block: ['Numpad5', 'KeyI'], taunt: ['Numpad6', 'KeyO'], dash: ['Numpad0', 'ShiftRight'] },
};
export const LABEL = { solo: { move: 'WASD', light: 'J', heavy: 'K', grab: 'L', block: 'I', taunt: 'U', dash: '空白鍵' }, p1: { move: 'WASD', light: 'F', heavy: 'G', grab: 'H', block: 'R', taunt: 'T', dash: '空白鍵' }, p2: { move: '方向鍵', light: '1 或 J', heavy: '2 或 K', grab: '3 或 L', block: '5 或 I', taunt: '6 或 O', dash: '0 或右 Shift' }, pad: { move: '左搖桿', light: 'X', heavy: 'Y', grab: 'B', block: 'RB', taunt: 'LB', dash: 'A' } };
const B = ['light', 'heavy', 'grab', 'block', 'dash', 'taunt'], PAD = { light: [2], heavy: [3], grab: [1], block: [5, 7], dash: [0], taunt: [4] }, prev = [{}, {}];
export let padUsed = [false, false];
export const pads = () => [...(navigator.getGamepads?.() || [])].filter((p) => p && p.connected);
// stick is camera-relative; the caller rotates it into the ring
export function read(map, padIdx) {
  const i = noInput(), K = KEYS[map], any = (a) => a.some((k) => down.has(k)), h = (a) => a.some((k) => hit.has(k));
  i.x = (any(K.right) ? 1 : 0) - (any(K.left) ? 1 : 0); i.z = (any(K.down) ? 1 : 0) - (any(K.up) ? 1 : 0); for (const b of B) if (h(K[b])) i[b] = 1; i.hBlock = any(K.block) ? 1 : 0; i.hDash = any(K.dash) ? 1 : 0; if (B.some((b) => i[b])) padUsed[padIdx] = false;
  const p = pads()[padIdx]; if (p) { const ax = p.axes, dz = (v) => (Math.abs(v) < 0.22 ? 0 : v); let x = dz(ax[0]) + (p.buttons[15]?.pressed ? 1 : 0) - (p.buttons[14]?.pressed ? 1 : 0), z = dz(ax[1]) + (p.buttons[13]?.pressed ? 1 : 0) - (p.buttons[12]?.pressed ? 1 : 0); if (x || z) { i.x = x; i.z = z; padUsed[padIdx] = true; } for (const b of B) { const on = PAD[b].some((n) => p.buttons[n]?.pressed); if (on && !prev[padIdx][b]) { i[b] = 1; padUsed[padIdx] = true; } if (on && b === 'block') i.hBlock = 1; if (on && b === 'dash') i.hDash = 1; prev[padIdx][b] = on; } }
  const m = Math.hypot(i.x, i.z); if (m > 1) { i.x /= m; i.z /= m; } return i;
}
export const flush = () => hit.clear();
// menu navigation from pads, polled by the main loop
const mp = {}; export function padMenu() { const p = pads()[0]; if (!p) return; const m = { ArrowUp: p.buttons[12]?.pressed || p.axes[1] < -0.6, ArrowDown: p.buttons[13]?.pressed || p.axes[1] > 0.6, ArrowLeft: p.buttons[14]?.pressed || p.axes[0] < -0.6, ArrowRight: p.buttons[15]?.pressed || p.axes[0] > 0.6, Enter: p.buttons[0]?.pressed, Escape: p.buttons[1]?.pressed || p.buttons[9]?.pressed }; for (const k in m) { if (m[k] && !mp[k]) for (const l of [...listeners]) l(k, {}); mp[k] = m[k]; } }
export function rumble(i, s, ms) { pads()[i]?.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: s, weakMagnitude: s * 0.6 }).catch(() => {}); }
