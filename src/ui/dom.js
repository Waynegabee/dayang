import { onKey } from '../game/input.js'; import * as Snd from '../audio/audio.js';
export const ui = document.getElementById('ui');
export const h = (tag, a = {}, ...kids) => { const [t, ...cs] = tag.split('.'), e = document.createElement(t || 'div'); if (cs.length) e.className = cs.join(' '); for (const k in a) { if (k.startsWith('on')) e.addEventListener(k.slice(2), a[k]); else if (k === 'html') e.innerHTML = a[k]; else if (k === 'style') e.style.cssText = a[k]; else if (a[k] !== false && a[k] != null) e.setAttribute(k, a[k] === true ? '' : a[k]); } e.append(...kids.flat().filter((x) => x != null && x !== false)); return e; };
const stack = [];
// a screen owns focus until closed; arrows move to the nearest control in that direction
export function screen(cls, kids, { back, first, keep } = {}) {
  const el = h('div', { class: 'scr ' + cls }, kids), s = { el, back, close() { const i = stack.indexOf(s); if (i >= 0) stack.splice(i, 1); el.remove(); stack.at(-1)?.refocus(); }, refocus() { (s.lastF?.isConnected ? s.lastF : el.querySelector(first || '.f'))?.focus({ preventScroll: true }); } };
  if (!keep) while (stack.length) stack.at(-1).close(); stack.push(s); ui.append(el); el.addEventListener('focusin', (e) => (s.lastF = e.target)); s.refocus(); return s;
}
export const closeAll = () => { while (stack.length) stack.at(-1).close(); };
export const anyScreen = () => stack.length > 0;
onKey((c, ev) => {
  const s = stack.at(-1); if (!s) return; const a = document.activeElement, typing = a?.tagName === 'INPUT';
  if (c === 'Escape' || (c === 'KeyK' && !typing)) { if (s.back) { Snd.play('ui_tick', { v: 0.6 }); s.back(); } return; }
  if (s.onKey?.(c)) return;
  if (c === 'KeyJ' && !typing || c === 'Enter' && !ev.isTrusted) { if (a?.matches('.f')) a.click(); return; }
  const D = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0], ...(typing ? {} : { KeyW: [0, -1], KeyS: [0, 1], KeyA: [-1, 0], KeyD: [1, 0] }) }[c]; if (!D) return;
  const L = [...s.el.querySelectorAll('.f:not([disabled])')]; if (!L.includes(a)) return L[0]?.focus(); const r = a.getBoundingClientRect(), cx = r.x + r.width / 2, cy = r.y + r.height / 2; let best, bd = 1e9;
  for (const e of L) { if (e === a) continue; const q = e.getBoundingClientRect(), x = q.x + q.width / 2 - cx, y = q.y + q.height / 2 - cy, f = x * D[0] + y * D[1], l = Math.abs(x * D[1]) + Math.abs(y * D[0]); if (f < 6 || l > f * 2.2 + (D[1] ? 400 : 20)) continue; const d = f + l * 2; if (d < bd) { bd = d; best = e; } }
  if (best) { best.focus(); best.scrollIntoView({ block: 'nearest' }); Snd.play('ui_tick', { v: 0.5 }); }
});
export const btn = (cls, label, fn, a = {}) => h('button.f' + (cls ? '.' + cls : ''), { ...a, onclick: () => { Snd.unlock(); Snd.play('ui_ok', { v: 0.55 }); fn(); }, onpointerenter: (e) => { if (e.pointerType === 'mouse' && cls !== 'btn') e.currentTarget.focus({ preventScroll: true }); } }, label);
let sh; export const wait = (ms) => new Promise((r) => setTimeout(r, ms));
// signature transition: the shutter drops, the scene changes behind it, the shutter rolls up
export async function shutter(work, text = '') { sh ??= ui.appendChild(h('div.shut', {}, h('span'))); ui.append(sh); sh.firstChild.textContent = text; void sh.offsetWidth; sh.classList.add('mv', 'dn'); Snd.play('shutter_roll', { v: 0.6, rate: 1.5 }); await wait(360); Snd.play('shutter_hit', { v: 0.4 }); let r; try { r = await work(); } finally { await wait(60); Snd.play('shutter_roll', { v: 0.35, rate: 1.9 }); sh.classList.remove('dn'); } await wait(340); return r; }
