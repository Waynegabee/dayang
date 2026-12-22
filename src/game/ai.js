// CPU brain: produces the same input struct a player does. lv 0..1
import { noInput } from './sim.js';
const RATE = (lv, a, b) => a + (b - a) * lv;
export class AI {
  constructor(sim, i, lv = 0.5, r = Math.random) { this.s = sim; this.i = i; this.lv = lv; this.r = r; this.wait = 30; this.plan = null; this.seen = -1; this.strafe = 1; this.guardT = 0; }
  input() {
    const s = this.s, F = s.f[this.i], o = s.opp(F), inp = noInput(), lv = this.lv, r = this.r; if (!s.live) return inp;
    const dx = o.x - F.x, dz = o.z - F.z, d = Math.hypot(dx, dz) || 0.01, ux = dx / d, uz = dz / d, go = (x, z, m = 1) => { inp.x = x * m; inp.z = z * m; }, chance = (p) => r() < p;
    if (s.pair) {
      const P = s.pair; if (P.name === 'clinch' && P.A === F) {
        if (this.wait-- > 0) { if (this.drag) go(this.drag[0], this.drag[1]); return inp; }
        if (F.ot > 0) { inp.heavy = 1; return inp; } if (P.env) { inp.heavy = 1; this.wait = 8; return inp; }
        if (P.t < 20) { this.drag = null; this.wait = RATE(lv, 26, 10); let b = null, bd = 2.4; if (chance(0.3 + lv * 0.5)) for (const g of s.arena.segs) if (g.type !== 'crowd' && !s.broken.has(g.id)) { const q = Math.hypot(g.x - o.x, g.z - o.z); if (q < bd) { bd = q; b = g; } } if (b) { const q = Math.hypot(b.x - F.x, b.z - F.z); this.drag = [(b.x - F.x) / q, (b.z - F.z) / q]; this.wait = 40 + bd * 14; } else if (chance(0.45)) { inp.light = 1; this.wait = 34; } return inp; }
        const k = r(); if (k < 0.22 && P.knees < 2) { inp.light = 1; this.wait = 30; } else if (k < 0.4) { const g = s.arena.segs[Math.floor(r() * s.arena.segs.length)]; go(g.nx, g.nz); inp.grab = 1; } else { if (k > 0.7) go(-Math.sin(P.yaw), -Math.cos(P.yaw)); inp.heavy = 1; } this.wait = 10; return inp;
      }
      if (P.V === F) { if (P.name === 'clinch' || P.name === 'mount') { if (chance(RATE(lv, 0.035, 0.085))) inp.light = 1; } else if (P.f === 5 && !P.fin && chance(RATE(lv, 0.03, 0.26))) inp.block = 1; }
      return inp;
    }
    if (['down', 'held', 'groggy'].includes(F.mode)) { if (chance(RATE(lv, 0.03, 0.11))) inp.light = 1; if (F.mode === 'down' && chance(0.02 + lv * 0.04)) inp.heavy = 1; return inp; }
    // reactive defence, decided once per incoming move
    const threat = (o.mode === 'attack' || o.mode === 'grab') && d < 2.1 && !o.hitDone;
    if (threat && this.seen !== o.moveId && o.f > RATE(lv, 9, 3)) { this.seen = o.moveId; const k = r(); if (o.mode === 'grab') this.guard = k < RATE(lv, 0.1, 0.5) ? 'dash' : null; else this.guard = k < RATE(lv, 0.16, 0.62) ? 'block' : k < RATE(lv, 0.2, 0.74) ? 'dash' : null; this.guardT = 16 + r() * 14; this.parry = chance(lv * 0.3); }
    if (this.guardT > 0) { this.guardT--; if (this.guard === 'block') { inp.hBlock = 1; if (this.parry && o.mode === 'attack') { inp.hBlock = 0; const A = o.f; if (A > 4) { inp.block = 1; inp.hBlock = 1; this.parry = false; } } if (o.mode !== 'attack' && this.guardT > 6) this.guardT = 6; if (!this.guardT && chance(0.4 + lv * 0.4)) { inp.light = 1; this.wait = 4; } return inp; } if (this.guard === 'dash' && F.mode === 'free') { const sd = this.strafe; go(-ux * 0.6 + uz * sd, -uz * 0.6 - ux * sd); inp.dash = 1; this.guardT = 0; this.wait = 12; return inp; } }
    if (F.mode === 'attack') { if (F.hitDone && F.f > 8) { if (chance(RATE(lv, 0.1, 0.34))) inp.light = 1; else if (chance(RATE(lv, 0.02, 0.09))) { inp.heavy = 1; if (chance(0.5)) go(ux, uz); } else if (chance(0.03 + lv * 0.03)) inp.grab = 1; } return inp; }
    if (F.mode !== 'free' && F.mode !== 'run' && F.mode !== 'block') return inp;
    if (F.heat >= 100 && !F.ot && (d > 2 || o.mode === 'down' || o.mode === 'groggy') && chance(0.08 + lv * 0.1)) { inp.taunt = 1; return inp; }
    if (F.wep) { if (d < 1.55) { if (this.wait-- <= 0) { inp[chance(0.6) ? 'light' : 'heavy'] = 1; this.wait = RATE(lv, 34, 14); } } else { go(ux, uz); if (d > 2.6 && d < 4.5 && chance(0.012)) inp.grab = 1; } return inp; }
    const it = s.items.find((q) => !q.air && !q.fly); if (it && this.lv > 0.15) { const ix = it.x - F.x, iz = it.z - F.z, q = Math.hypot(ix, iz), oq = Math.hypot(it.x - o.x, it.z - o.z); if (q < oq && q < 3.2 && d > 1.3) { go(ix / q, iz / q); if (q < 0.8) inp.grab = 1; return inp; } }
    if (o.mode === 'down') {
      if (d < 1.4) { if (this.wait-- <= 0) { const k = r(); if (k < 0.35) inp.grab = 1; else if (k < 0.75) inp[chance(0.5) ? 'light' : 'heavy'] = 1; else if (F.heat < 100) inp.taunt = 1; else go(-ux, -uz); this.wait = RATE(lv, 46, 20); } } else if (chance(0.01) && F.heat < 90) inp.taunt = 1; else go(ux, uz, 0.9); return inp;
    }
    if (o.mode === 'getup' || o.inv > 6) { if (d < 1.9) go(-ux * 0.5 + uz * this.strafe * 0.6, -uz * 0.5 - ux * this.strafe * 0.6); return inp; }
    if (o.mode === 'groggy' || o.mode === 'held') { if (d > 1.25) { go(ux, uz); if (d > 2.4) { inp.dash = 1; inp.hDash = 1; } } else if (this.wait-- <= 0) { if (F.ot > 0 || chance(0.45)) inp.grab = 1; else inp.heavy = 1; this.wait = 10; } return inp; }
    if (F.mode === 'run') { go(ux, uz); inp.hDash = 1; if (d < 1.8) inp[chance(0.6) ? 'heavy' : 'grab'] = 1; return inp; }
    if (d > 1.4) {
      if (d > 3 && chance(0.012 + lv * 0.01)) { go(ux, uz); inp.dash = 1; inp.hDash = 1; return inp; }
      if (d > 2.6 && F.heat < 80 && chance(0.004)) { inp.taunt = 1; return inp; }
      if (chance(0.01)) this.strafe *= -1; const side = d < 2.4 ? 0.45 : 0.15; go(ux + uz * side * this.strafe, uz - ux * side * this.strafe, this.wait > 0 && d < 2 ? 0.35 : 1); if (this.wait > 0) this.wait--; if (d < 1.95 && chance(0.02 + lv * 0.02)) { go(ux, uz); inp.heavy = 1; this.wait = 24; } return inp;
    }
    if (this.wait-- > 0) { go(uz * this.strafe * 0.5 - ux * 0.25, -ux * this.strafe * 0.5 - uz * 0.25); if (chance(0.03 * lv)) inp.hBlock = 1; return inp; }
    const k = r(), grabby = o.mode === 'block' ? 0.65 : F.ot > 0 ? 0.6 : 0.24 + (F.kit.main === 'wrestle' || F.kit.main === 'judo' ? 0.12 : 0);
    if (k < grabby) inp.grab = 1; else if (k < grabby + 0.16) { inp.heavy = 1; if (chance(0.5)) go(ux, uz); } else if (k < 0.9) inp.light = 1; else { go(-ux + uz * this.strafe, -uz - ux * this.strafe); inp.dash = 1; }
    this.wait = RATE(lv, 44, 9) * (0.6 + r() * 0.8); return inp;
  }
}
