import LOOPS from '../../assets/audio/loops.json';
const FILES = import.meta.glob('../../assets/audio/*.mp3', { eager: true, query: '?url', import: 'default' });
const url = {}; for (const k in FILES) url[k.split('/').pop().replace('.mp3', '')] = FILES[k];
let ctx, master, music, sfx, voice, comp, lp; const buf = {}, load = {}; let cur = null, crowd = null, rain = null, voT = 0; const last = {};
export const vol = { music: 0.6, sfx: 0.9, voice: 1 };
export function unlock() {
  if (ctx) { if (ctx.state === 'suspended') ctx.resume(); return; }
  ctx = new (window.AudioContext || window.webkitAudioContext)(); comp = ctx.createDynamicsCompressor(); comp.threshold.value = -10; comp.ratio.value = 5; comp.attack.value = 0.003; comp.release.value = 0.16;
  master = ctx.createGain(); master.connect(comp); comp.connect(ctx.destination); lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 20000;
  music = ctx.createGain(); music.connect(lp); lp.connect(master); sfx = ctx.createGain(); sfx.connect(master); voice = ctx.createGain(); voice.connect(master); setVol();
  for (const k in url) if (!k.startsWith('bgm')) get(k); if (pendingMusic) { const p = pendingMusic; pendingMusic = null; playMusic(p); }
}
export function setVol() { if (!ctx) return; music.gain.value = vol.music * 0.62; sfx.gain.value = vol.sfx; voice.gain.value = vol.voice * 0.95; }
async function bytes(u) { if (u.startsWith('data:')) { const s = atob(u.slice(u.indexOf(',') + 1)), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a.buffer; } return (await fetch(u)).arrayBuffer(); }
function get(k) { if (!url[k]) return Promise.resolve(null); return (load[k] ??= bytes(url[k]).then((b) => ctx.decodeAudioData(b)).then((b) => (buf[k] = b)).catch(() => null)); }
export function play(k, { v = 1, rate = 1, pan = 0, jitter = 0.06, delay = 0 } = {}) {
  if (!ctx) return; if (!buf[k]) { const n = 1 + Math.floor(Math.random() * 2); if (buf[k + n]) k += n; else if (buf[k + '1']) k += '1'; else return; }
  if (last[k] && ctx.currentTime - last[k] < 0.03) return; last[k] = ctx.currentTime;
  const s = ctx.createBufferSource(), g = ctx.createGain(), p = ctx.createStereoPanner(); s.buffer = buf[k]; s.playbackRate.value = rate * (1 + (Math.random() - 0.5) * jitter * 2); g.gain.value = v; p.pan.value = Math.max(-0.8, Math.min(0.8, pan)); s.connect(g); g.connect(p); p.connect(sfx); s.start(ctx.currentTime + delay); return s;
}
// synthetic sub thump under recorded hits so weight stays consistent
export function thump(p = 0.5) { if (!ctx) return; const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime; o.frequency.setValueAtTime(130 + 40 * p, t); o.frequency.exponentialRampToValueAtTime(38, t + 0.16); g.gain.setValueAtTime(0.5 * p, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.2 + p * 0.15); o.connect(g); g.connect(sfx); o.start(t); o.stop(t + 0.4); }
export function say(k, force = false) { if (!ctx || !buf['vo_' + k]) return; const t = ctx.currentTime; if (t < voT && !force) return; const s = ctx.createBufferSource(); s.buffer = buf['vo_' + k]; s.connect(voice); if (say.cur && force) try { say.cur.stop(); } catch { /* already ended */ } s.start(); say.cur = s; voT = t + s.buffer.duration + 0.25; duck(s.buffer.duration); return s.buffer.duration; }
function duck(d) { const g = music.gain, t = ctx.currentTime, b = vol.music * 0.62; g.cancelScheduledValues(t); g.setTargetAtTime(b * 0.5, t, 0.05); g.setTargetAtTime(b, t + d, 0.25); }
let pendingMusic = null;
export async function playMusic(k) {
  if (!ctx) { pendingMusic = k; return; } if (cur?.k === k) return; stopMusic(); const me = (cur = { k, on: true, src: [] }); const b = await get(k); if (!b || !me.on) return;
  const [a, e] = LOOPS[k] || [0, b.duration - 0.1], X = 0.05, one = (at, from) => { if (!me.on) return; const s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = b; s.connect(g); g.connect(music); g.gain.setValueAtTime(from ? 0 : 1, at); if (from) g.gain.linearRampToValueAtTime(1, at + X); const len = e - from; g.gain.setValueAtTime(1, at + len); g.gain.linearRampToValueAtTime(0, at + len + X); s.start(at, from); s.stop(at + len + X + 0.05); me.src = me.src.filter((q) => q.end > ctx.currentTime); me.src.push({ s, g, end: at + len + 1 }); me.tm = setTimeout(() => one(at + len, a), Math.max(0, (at + len - ctx.currentTime - 1.5) * 1000)); };
  one(ctx.currentTime + 0.06, 0);
}
export function stopMusic(f = 0.5) { if (!cur) return; cur.on = false; clearTimeout(cur.tm); for (const { s, g } of cur.src) { const t = ctx.currentTime; g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(0, t, f / 3); try { s.stop(t + f + 0.1); } catch { /* not started */ } } cur = null; }
export function muffle(on) { if (ctx) lp.frequency.setTargetAtTime(on ? 420 : 20000, ctx.currentTime, on ? 0.04 : 0.25); }
async function amb(k, v) { const b = await get(k); if (!b) return null; const s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = b; s.loop = true; g.gain.value = 0; g.gain.setTargetAtTime(v, ctx.currentTime, 0.6); s.connect(g); g.connect(sfx); s.start(); return { s, g }; }
let ambId = 0;
export async function ambience({ crowd: c, rain: r }) { if (!ctx) return; stopAmbience(); const id = ++ambId; const A = c ? await amb('crowd_loop', 0.3) : null, B = r ? await amb('rain', 0.3) : null; if (id !== ambId) { for (const q of [A, B]) q?.s.stop(); return; } crowd = A; rain = B; }
export function stopAmbience() { ambId++; for (const q of [crowd, rain]) if (q) { q.g.gain.setTargetAtTime(0, ctx.currentTime, 0.2); q.s.stop(ctx.currentTime + 1); } crowd = rain = null; }
export function crowdLevel(v) { if (crowd) crowd.g.gain.setTargetAtTime(0.18 + v * 0.5, ctx.currentTime, 0.3); }
export const ready = () => !!ctx;
