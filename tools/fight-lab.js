// ?shot&a=tuna&b=ice&arena=fish&seed=1&until=pairHit&skip=0&plus=4  : CPU fight, stop at the n-th event, render that frame
import { Stage, FightView, makeRig } from '../src/game/view.js';
import { Sim } from '../src/game/sim.js'; import { AI } from '../src/game/ai.js'; import { byId } from '../src/game/roster.js';
import { fontsReady } from '../src/ui/fonts.js'; await fontsReady;
const q = new URLSearchParams(location.search), g = (k, d) => q.get(k) ?? d; const t0 = performance.now();
const st = new Stage(document.getElementById('gl')); await st.setArena(g('arena', 'fish')); const t1 = performance.now(); const defs = [byId(g('a', 'tuna')), byId(g('b', 'ice'))]; const rigs = await Promise.all(defs.map((d) => makeRig(d, st.scene))); const t2 = performance.now();
const sim = new Sim(defs, st.arena.def, { seed: +g('seed', 1) }), v = new FightView(st, sim, rigs), ai = [new AI(sim, 0, 0.8, sim.r), new AI(sim, 1, 0.8, sim.r)]; sim.live = true;
let n = 0, hit = 0, left = -1; const until = g('until', ''), skip = +g('skip', 0), plus = +g('plus', 4), max = +g('max', 7000), fin = g('fin', '');
if (g('heat')) sim.f[0].heat = +g('heat');
const real = st.render.bind(st); st.render = () => {}; const tick = () => { sim.step([ai[0].input(), ai[1].input()]); if (until && left < 0) for (const e of sim.events) if (e.t === until && (!g('name') || e.name === g('name') || sim.pair?.name === g('name')) && hit++ === skip) left = plus; n++; };
let occ = 0, tot = 0; const probe = () => { const [A, B] = sim.f, X = B.x - A.x, Z = B.z - A.z, d = Math.hypot(X, Z), cx = st.camP.x - (A.x + B.x) / 2, cz = st.camP.z - (A.z + B.z) / 2, c = Math.hypot(cx, cz); if (!sim.over && !sim.pair && d > 0.6) { tot++; if (Math.abs(X * cx + Z * cz) / d / c > 0.85) occ++; } };
while (n < (until ? max : +g('t', 200)) && left !== 0) { v.frame(1 / 60, tick); probe(); if (left > 0) left--; if (sim.over && until !== 'ko' && ++n > 0 && sim.time > sim.over.at + 240) break; }
st.render = real; st.adapt = () => {}; for (let i = 0; i < 3; i++) v.frame(0.0001, () => {}); const a = performance.now(); if (g('perf')) { for (let i = 0; i < 60; i++) v.frame(1 / 60, tick); st.r.getContext().finish(); const px = new Uint8Array(4); st.r.getContext().readPixels(0, 0, 1, 1, 6408, 5121, px); }
window.info = { occluded: +(occ / tot).toFixed(3), arena: Math.round(t1 - t0), rigs: Math.round(t2 - t1), ticks: n, found: left === 0, frame: +((performance.now() - a) / 60).toFixed(1), calls: st.r.info.render.calls, tris: st.r.info.render.triangles, state: sim.f.map((f) => [f.mode, f.anim, Math.round(f.hp), Math.round(f.heat)]) }; console.warn('INFO ' + JSON.stringify(window.info)); document.title = 'ready';
