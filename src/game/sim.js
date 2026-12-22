// Fight rules at a fixed 60 Hz. No rendering here: the view reads state and drains `events`.
import { ANIMS } from '../engine/moves.js';
import { PAIRS } from '../engine/pairs.js';
import { MOVES, THROWS, WEAPONS, kit } from './styles.js';
import { evalAnim, makeState } from '../engine/poses.js';
import { rng } from '../world/textures.js';

const RAD = Math.PI / 180, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const tmp = makeState(); const rootAt = (keys, f) => evalAnim({ k: keys }, f, tmp).root.slice();
export const noInput = () => ({ x: 0, z: 0, light: 0, heavy: 0, grab: 0, block: 0, dash: 0, taunt: 0, hBlock: 0, hDash: 0 });
const BUTTONS = ['light', 'heavy', 'grab', 'block', 'dash', 'taunt'];

export class Fighter {
  constructor(i, def) {
    this.i = i; this.def = def; this.kit = kit(def.style, def.sub); this.maxHp = 158 + def.tough * 9; this.hp = this.maxHp; this.pw = 0.8 + def.power * 0.036; this.sp = 0.87 + def.speed * 0.025;
    this.heat = 0; this.ot = 0; this.guard = 100; this.x = i ? 1.4 : -1.4; this.z = 0; this.yaw = i ? -Math.PI / 2 : Math.PI / 2; this.vx = 0; this.vz = 0; this.kx = 0; this.kz = 0;
    this.mode = 'free'; this.anim = 'idle'; this.f = 0; this.t = 0; this.buf = {}; this.last = []; this.inv = 0; this.grogs = 0; this.wep = null; this.combo = 0; this.comboT = 0; this.stat = { hits: 0, dmg: 0, throws: 0, env: 0, best: 0, parry: 0 }; this.moveId = 0; this.phase = 0; this.tauntN = 0;
  }
  set(mode, anim, f = 0) { this.mode = mode; if (anim) { this.anim = anim; this.moveId++; } this.f = f; this.t = 0; this.hitDone = false; }
}

export class Sim {
  constructor(defs, arena, { seed = 1, training = false } = {}) {
    this.f = defs.map((d, i) => new Fighter(i, d)); this.arena = arena; this.r = rng(seed); this.events = []; this.pair = null; this.stop = 0; this.time = 0; this.over = null; this.training = training; this.live = false; this.items = []; this.nextItem = 600; this.broken = new Set();
  }
  emit(t, o = {}) { this.events.push({ t, ...o }); }
  opp(F) { return this.f[1 - F.i]; }
  dist() { const [a, b] = this.f; return Math.hypot(a.x - b.x, a.z - b.z); }
  toward(F, o = this.opp(F)) { return Math.atan2(o.x - F.x, o.z - F.z); }

  step(inputs) {
    this.time++; if (this.stop > 0) { this.stop--; this.f.forEach((F, i) => this.buffer(F, inputs[i])); return; }
    this.f.forEach((F, i) => { this.buffer(F, inputs[i]); F.in = this.live ? inputs[i] : noInput(); });
    if (this.pair) this.stepPair(); 
    for (const F of this.time & 1 ? this.f : [this.f[1], this.f[0]]) if (!(this.pair && (this.pair.A === F || this.pair.V === F))) this.stepFighter(F);
    this.collide(); if (this.live) this.world();
    for (const F of this.f) {
      if (F.inv > 0) F.inv--; if (F.comboT > 0 && --F.comboT === 0) F.combo = 0;
      if (F.ot > 0) { F.ot--; F.heat = (100 * F.ot) / F.otMax; if (!F.ot) this.emit('otEnd', { i: F.i }); }
      if (F.mode !== 'block') F.guard = Math.min(100, F.guard + 0.28);
      if (this.training && F.hp < F.maxHp && F.mode === 'free') F.hp = Math.min(F.maxHp, F.hp + 0.6);
    }
  }
  buffer(F, inp) { for (const b of BUTTONS) { if (inp[b]) F.buf[b] = 9; else if (F.buf[b] > 0) F.buf[b]--; } }
  take(F, b) { if (F.buf[b] > 0) { F.buf[b] = 0; return true; } return false; }

  stepFighter(F) {
    const o = this.opp(F), inp = F.in, sp = F.sp * (F.ot > 0 ? 1.1 : 1); F.t++; const A = ANIMS[F.anim];
    const slow = F.mode === 'attack' ? sp * (F.kit.perk('box') && !MOVES[F.anim]?.heavy ? 1 + 0.08 * F.kit.perk('box') : 1) : 1; F.f += slow;
    // knockback
    F.x += F.kx / 60; F.z += F.kz / 60; F.kx *= 0.9; F.kz *= 0.9;
    F.vx = F.vz = 0; const near = Math.hypot(o.x - F.x, o.z - F.z), mag = Math.min(1, Math.hypot(inp.x, inp.z));
    const face = (rate) => { F.yaw += clamp(wrap(this.toward(F) - F.yaw), -rate, rate); };
    switch (F.mode) {
      case 'free': {
        if (this.over) { F.anim = this.over.winner === F.i && F.t > 50 ? (F.i ? 'win1' : 'win0') : 'relax'; F.f %= ANIMS[F.anim].d; break; }
        face(0.16); if (F.anim !== 'idle') { F.anim = 'idle'; F.moveId++; F.f = 0; }
        if (inp.hBlock && !inp.block) { F.set('block', 'block'); F.blockAt = this.time - 30; break; }
        if (this.actions(F, o, near)) break;
        const v = (2.1 + F.def.speed * 0.09) * (F.ot > 0 ? 1.1 : 1) * mag; if (mag > 0.15) { F.vx = (inp.x / Math.max(mag, 0.01)) * v * mag; F.vz = (inp.z / Math.max(mag, 0.01)) * v * mag; F.x += F.vx / 60; F.z += F.vz / 60; }
        F.phase += Math.hypot(F.vx, F.vz) / 60; F.f %= A.d; break;
      }
      case 'run': {
        F.f %= A.d; const run = 5.0 + F.def.speed * 0.08; if (mag > 0.2) F.yaw += clamp(wrap(Math.atan2(inp.x, inp.z) - F.yaw), -0.09, 0.09); else F.t += 4;
        F.x += (Math.sin(F.yaw) * run) / 60; F.z += (Math.cos(F.yaw) * run) / 60;
        if (this.take(F, 'light') || this.take(F, 'heavy')) { this.attack(F, F.kit.dash); break; }
        if (this.take(F, 'grab')) { F.yaw = this.toward(F); F.set('grab', 'grab', 5); break; }
        if (!inp.hDash || F.t > 110) F.set('free', 'idle'); break;
      }
      case 'dash': {
        const s = F.f < 10 ? 5.4 : 1.6; F.x += (F.dx * s) / 60; F.z += (F.dz * s) / 60; face(0.2);
        if (F.f > 5 && F.dfwd > 0.3 && (this.take(F, 'light') || this.take(F, 'heavy'))) { this.attack(F, F.kit.dash); break; }
        if (F.f > 5 && F.dfwd > 0.3 && this.take(F, 'grab')) { F.set('grab', 'grab', 4); break; }
        if (F.f >= A.d) { if (inp.hDash && mag > 0.3) { F.yaw = Math.atan2(inp.x, inp.z); F.set('run', 'run'); } else F.set('free', 'idle'); } break;
      }
      case 'block': { face(0.12); F.f %= A.d; if (this.take(F, 'grab')) { F.set('grab', 'grab'); break; } if (this.take(F, 'dash')) { this.dash(F, inp); break; } if (!inp.hBlock) F.set('free', 'idle'); break; }
      case 'attack': this.stepAttack(F, o, A, near); break;
      case 'grab': {
        if (F.f < 12) { face(0.1); const st = clamp(near - 0.8, 0, 0.6); F.x += (Math.sin(F.yaw) * st) / 9; F.z += (Math.cos(F.yaw) * st) / 9; }
        if (!F.hitDone && F.f >= A.hit[0] && F.f <= A.hit[1] && near < 1.18 && Math.abs(wrap(this.toward(F) - F.yaw)) < 0.8) this.tryGrab(F, o);
        if (F.mode === 'grab' && F.f >= A.d) F.set('free', 'idle'); break;
      }
      case 'pushoff': case 'hit': case 'shoved': case 'parry': case 'blockHit': case 'pickup': case 'hurl': {
        if (F.mode === 'pickup' && !F.hitDone && F.f >= 12) { F.hitDone = true; const it = this.items.find((q) => q === F.want); if (it && !it.fly) { this.items.splice(this.items.indexOf(it), 1); F.wep = { k: it.k, uses: WEAPONS[it.k].uses + (F.kit.perk('brawl') ? 1 : 0) }; this.emit('pickup', { i: F.i, k: it.k, id: it.id }); } }
        if (F.mode === 'hurl' && !F.hitDone && F.f >= 13) { F.hitDone = true; if (F.wep) { this.items.push({ id: ++this.itemId, k: F.wep.k, x: F.x + Math.sin(F.yaw) * 0.6, z: F.z + Math.cos(F.yaw) * 0.6, y: 1.5, vx: Math.sin(F.yaw) * 11, vz: Math.cos(F.yaw) * 11, vy: 0.6, fly: F.i + 1 }); this.emit('drop', { i: F.i }); F.wep = null; } }
        if (F.f >= (F.dur || A.d)) { F.dur = 0; F.set('free', 'idle'); } break;
      }
      case 'forced': { // whipped or kicked across the ring
        F.x += (F.wx * F.ws) / 60; F.z += (F.wz * F.ws) / 60; F.ws *= 0.975; F.f = Math.min(F.f, A.d - 1); const e = this.edgeHit(F); if (e) { this.edgeImpact(F, e); break; } if (F.t > 38) F.set('hit', 'stagger', 12); break;
      }
      case 'held': { F.f %= A.d; F.hold -= 1 + (BUTTONS.some((b) => inp[b]) ? 7 : 0); if (F.hold <= 0) { F.kx = -F.hx * 3; F.kz = -F.hz * 3; F.set('shoved', 'shoved'); this.emit('crowdLet', { i: F.i }); } break; }
      case 'fall': { if (!F.hitDone && F.f >= A.fall) { F.hitDone = true; this.emit('land', { x: F.x, z: F.z, p: 0.6 }); } if (F.f >= A.d) this.toDown(F, A.end || 'up', A.k.at(-1)[1].hip, A.turn || 0); break; }
      case 'down': {
        F.f %= A.d; if (F.anim !== 'lieUp' && F.anim !== 'lieDn' && F.t > 22) { F.anim = F.lie === 'dn' ? 'lieDn' : 'lieUp'; F.f = 0; F.moveId++; }
        if (this.over && this.over.winner !== F.i) break;
        F.downT -= 1 + (BUTTONS.some((b) => inp[b]) ? 5 : 0); if (F.downT <= 0) { F.inv = 40; if (F.lie === 'up' && F.buf.heavy > 0 && near < 1.7) { F.buf.heavy = 0; F.yaw = this.toward(F); this.attack(F, 'getUpKick'); } else F.set('getup', F.lie === 'dn' ? 'getUpDn' : 'getUp'); } break;
      }
      case 'getup': { face(0.08); if (F.f >= A.d) { F.inv = 14; F.set('free', 'idle'); } break; }
      case 'groggy': { F.f %= A.d; F.grogT -= 1 + (BUTTONS.some((b) => inp[b]) ? 3 : 0); if (F.grogT <= 0) { F.hp = F.maxHp * 0.14; F.set('free', 'idle'); F.inv = 30; this.emit('recover', { i: F.i }); } break; }
      case 'taunt': { if (!F.hitDone && F.f >= 34) { F.hitDone = true; const g = 16 * Math.pow(0.65, F.tauntN++); this.addHeat(F, g); this.emit('taunt', { i: F.i }); } if (F.f >= A.d) F.set('free', 'idle'); break; }
      case 'power': { F.inv = 5; if (!F.hitDone && F.f >= 24) { F.hitDone = true; this.emit('otOn', { i: F.i }); } if (F.f >= A.d) F.set('free', 'idle'); break; }
      case 'win': F.f %= A.d; break;
    }
  }
  actions(F, o, near) {
    const inp = F.in, fwd = (inp.x * Math.sin(F.yaw) + inp.z * Math.cos(F.yaw));
    if (this.take(F, 'block')) { F.set('block', 'block'); F.blockAt = this.time; return true; }
    if (this.take(F, 'dash')) { this.dash(F, inp); return true; }
    if (this.take(F, 'taunt')) { if (F.heat >= 100 && !F.ot) { F.otMax = F.ot = 840; F.set('power', 'power'); } else F.set('taunt', this.r() > 0.5 ? 'taunt0' : 'taunt1'); return true; }
    const grounded = o.mode === 'down' && near < 1.55;
    if (this.take(F, 'grab')) {
      if (F.wep) { F.set('hurl', 'hurl'); return true; }
      const it = this.items.find((q) => !q.fly && Math.hypot(q.x - F.x, q.z - F.z) < 0.95); if (it && !(near < 0.95 && !grounded)) { F.want = it; F.yaw = Math.atan2(it.x - F.x, it.z - F.z); F.set('pickup', 'pickup'); return true; }
      if (grounded && !o.mounted && o.lie === 'up') { o.mounted = true; this.startPair('mount', F, o, { yaw: o.yaw + Math.PI, from: o }); return true; }
      F.set('grab', 'grab'); return true;
    }
    if (this.take(F, 'heavy')) { this.attack(F, grounded ? 'gpunch' : F.wep ? 'overswing' : fwd > 0.45 ? F.kit.fwd : F.kit.heavy); return true; }
    if (this.take(F, 'light')) { F.chain = 0; this.attack(F, grounded ? 'stomp' : F.wep ? 'swing' : F.kit.chain[0]); return true; }
    return false;
  }
  dash(F, inp) { const m = Math.hypot(inp.x, inp.z), a = m > 0.2 ? Math.atan2(inp.x, inp.z) : F.yaw + Math.PI; F.dx = Math.sin(a); F.dz = Math.cos(a); F.dfwd = Math.cos(wrap(a - F.yaw)); F.set('dash', 'dash'); F.inv = 9; this.emit('dash', { i: F.i }); }
  attack(F, name) { const M = MOVES[name]; F.set('attack', name); const nr = this.dist(); F.step = clamp(nr - M.r * 0.86, 0, 0.62); F.yaw += clamp(wrap(this.toward(F) - F.yaw), -0.9, 0.9); this.emit('swing', { i: F.i, h: M.heavy }); }
  stepAttack(F, o, A, near) {
    const M = MOVES[F.anim], h0 = A.hit[0], next = (n) => this.attack(F, n);
    if (F.f <= h0) { F.yaw += clamp(wrap(this.toward(F) - F.yaw), -0.05, 0.05); F.x += (Math.sin(F.yaw) * F.step) / h0; F.z += (Math.cos(F.yaw) * F.step) / h0; }
    if (!F.hitDone && F.f >= h0 && F.f <= A.hit[1] + 1 && near < M.r + 0.06 && Math.abs(wrap(this.toward(F) - F.yaw)) < 0.95) this.tryHit(F, o, A, M);
    if (F.mode === 'attack' && F.f > A.hit[1] + 2 && F.hitDone && !M.heavy && F.anim !== 'getUpKick' && !A.down) { // chains
      if (F.buf.heavy > 0) { const inp = F.in, fwd = inp.x * Math.sin(F.yaw) + inp.z * Math.cos(F.yaw); this.take(F, 'heavy'); return next(F.wep ? 'overswing' : fwd > 0.45 ? F.kit.fwd : F.kit.heavy); }
      if (F.buf.light > 0 && !F.wep && F.chain < F.kit.chain.length - 1) { this.take(F, 'light'); F.chain++; return next(F.kit.chain[F.chain]); }
      if (F.buf.grab > 0 && !F.wep) { this.take(F, 'grab'); return F.set('grab', 'grab', 3); }
    }
    if (F.f >= A.d) F.set('free', 'idle');
  }
  dmgMul(F, name) { const rep = F.last.filter((q) => q === name).length; return F.pw * (F.ot > 0 ? 1.22 : 1) * Math.max(0.55, 1 - 0.07 * F.combo) * (rep > 2 ? 0.85 : 1); }
  note(F, name, base) { const rep = F.last.filter((q) => q === name).length; F.last.push(name); if (F.last.length > 6) F.last.shift(); this.addHeat(F, base * [1, 0.75, 0.5, 0.3, 0.2, 0.15, 0.1][rep]); }
  addHeat(F, v) { if (F.ot > 0) return; const b = F.heat; F.heat = clamp(F.heat + v * (F.def.charm || 1), 0, 100); if (b < 100 && F.heat >= 100) this.emit('heatFull', { i: F.i }); }
  hurt(o, d, by) { o.hp -= d; if (by) { by.stat.dmg += d; by.stat.hits++; by.combo++; by.comboT = 70; by.stat.best = Math.max(by.stat.best, by.combo); } this.addHeat(o, -d * 0.25); }
  tryHit(F, o, A, M) {
    const grounded = o.mode === 'down'; if (A.down ? !grounded : grounded || o.mode === 'fall' || o.mode === 'getup') return; if (o.inv > 0 || (this.pair && (this.pair.A === o || this.pair.V === o))) return;
    F.hitDone = true; const wep = M.wep && F.wep ? WEAPONS[F.wep.k] : null, name = F.anim, dir = F.yaw;
    let d = M.dmg * this.dmgMul(F, name) * (wep ? wep.dmg * (1 + 0.4 * F.kit.perk('brawl')) : 1); const snd = wep ? wep.s : M.s;
    const facing = Math.abs(wrap(this.toward(o, F) - o.yaw)) < 1.3;
    if (o.mode === 'block' && facing && !A.down) {
      const win = 7 + 5 * o.kit.perk('judo'); 
      if (this.time - o.blockAt <= win) { o.stat.parry++; o.set('parry', 'parry'); o.inv = 20; o.buf = {}; F.set('hit', 'stagger', 4); F.dur = 40; F.kx = -Math.sin(dir) * 2; F.kz = -Math.cos(dir) * 2; this.note(o, 'parry', 14); this.stop = 9; this.emit('parry', { i: o.i, at: o.i }); return; }
      d *= 0.12 + 0.2 * F.kit.perk('muay'); o.hp = Math.max(1, o.hp - d); o.guard -= M.dmg * 4.2; o.kx = Math.sin(dir) * (1.4 + M.kb * 0.5); o.kz = Math.cos(dir) * (1.4 + M.kb * 0.5); this.stop = 4;
      if (o.guard <= 0) { o.guard = 60; o.set('hit', 'stagger'); this.emit('guardBreak', { i: o.i }); } else { o.set('blockHit', 'blockHit'); this.emit('block', { i: o.i, name }); }
      if (wep) this.useWep(F); return;
    }
    if (o.mode === 'attack' && !o.hitDone) d *= 1.15;
    this.note(F, name, 2.5 + d * 0.75); this.hurt(o, d, F); const p = clamp(d / 15, 0.2, 1); this.stop = Math.round(3 + p * 8); if (o.wep && M.heavy) this.dropWep(o);
    this.emit('hit', { i: F.i, o: o.i, name, d, p, s: snd, part: A.part, side: A.side, react: M.react, wep: !!wep }); if (wep) this.useWep(F);
    if (A.down) { if (o.hp <= 0) return M.heavy ? this.ko(F, o) : (o.hp = 1); o.anim = o.lie === 'dn' ? 'groundHitDn' : 'groundHitUp'; o.moveId++; o.f = 0; o.t = 0; o.gh = (o.gh || 0) + 1; if (o.gh >= 2) { o.downT = 0; o.inv = 60; } return; }
    const closing = M.heavy || o.mode === 'groggy' && o.grogs >= 3;
    if (o.hp <= 0 || o.mode === 'groggy') { if (closing) { this.react(F, o, /^kd/.test(M.react) ? M.react : 'crumple', M.kb, dir); return this.ko(F, o); } o.hp = 0; if (o.mode !== 'groggy') return this.groggy(F, o); return; }
    this.react(F, o, M.react, M.kb, dir);
  }
  react(F, o, r, kb, dir) {
    o.yaw = dir + Math.PI; o.kx = Math.sin(dir) * kb * 1.5; o.kz = Math.cos(dir) * kb * 1.5;
    if (/^kd|crumple/.test(r)) { o.set('fall', r); o.downT = 74; o.mounted = false; o.gh = 0; }
    else if (r === 'stagger' && kb > 3) { o.set('forced', 'shoved'); o.wx = Math.sin(dir); o.wz = Math.cos(dir); o.ws = kb * 0.95; o.kx = o.kz = 0; }
    else { o.set('hit', r); o.dur = 0; }
  }
  groggy(F, o) { o.grogs++; if (o.wep) this.dropWep(o); o.set('groggy', 'groggy'); o.grogT = 250; F.combo = 0; this.emit('groggy', { i: o.i }); }
  ko(F, o) { if (this.training) { o.hp = o.maxHp; o.grogs = 0; return; } if (this.over) return; o.hp = 0; F.ot = 0; this.over = { winner: F.i, at: this.time, by: this.pair?.name || F.anim }; this.live = false; if (this.pair?.A !== F && F.mode !== 'attack') F.set('free', 'relax'); this.emit('ko', { i: F.i, o: o.i }); }
  toDown(F, lie, hip = [0, 0, 0], turn = 0) { const c = Math.cos(F.yaw), s = Math.sin(F.yaw); F.x += hip[0] * c + hip[2] * s; F.z += -hip[0] * s + hip[2] * c; F.yaw += turn * RAD; F.lie = lie; F.set('down', lie === 'dn' ? 'lieDn' : 'lieUp'); F.gh = 0; F.mounted = false; F.downT = Math.max(F.downT || 0, 74); if (F.i !== undefined && this.training && F.i === 1) F.downT = 60; }
  useWep(F) { if (F.wep && --F.wep.uses <= 0) { this.emit('wepBreak', { i: F.i, k: F.wep.k }); F.wep = null; } }
  dropWep(o) { const id = ++this.itemId, c = -Math.cos(o.yaw), s = Math.sin(o.yaw); this.items.push({ id, k: o.wep.k, x: o.x + c * 0.4, z: o.z + s * 0.4, y: 1, vx: c * 0.9 + this.r() - 0.5, vz: s * 0.9 + this.r() - 0.5, vy: 2, fly: 0, air: 1 }); this.emit('drop', { i: o.i }); o.wep = null; }
  itemId = 0;

  // ---- grappling ----
  tryGrab(F, o) {
    if (o.inv > 0 || ['down', 'fall', 'getup', 'power'].includes(o.mode)) return; F.hitDone = true;
    if (o.mode === 'grab' && o.f < 16) { F.set('pushoff', 'pushoff', 8); o.set('shoved', 'shoved'); o.kx = Math.sin(F.yaw) * 2; o.kz = Math.cos(F.yaw) * 2; this.emit('tech', {}); return; }
    if (o.wep) this.dropWep(o); if (F.wep) this.dropWep(F); this.emit('grab', { i: F.i, o: o.i }); this.startPair('clinch', F, o, {}); this.pair.t = 0; this.pair.knees = 0; this.pair.esc = 0;
  }
  startPair(name, A, V, { yaw = A.yaw, from = null, origin = null, fin = false, seg = null } = {}) {
    const D = PAIRS[name], prev = this.pair, P = { name, D, A, V, f: 0, yaw, ox: A.x, oz: A.z, done: 0, evd: 0, fin, seg, t: prev?.t || 0, knees: prev?.knees || 0, esc: prev?.esc || 0 };
    if (origin) { P.ox = origin[0]; P.oz = origin[1]; }
    const w = (r, x = P.ox, z = P.oz) => [x + r[0] * Math.cos(yaw) + r[1] * Math.sin(yaw), z - r[0] * Math.sin(yaw) + r[1] * Math.cos(yaw)];
    if (from) { const r = rootAt(D.v, 0), q = w(r, 0, 0); P.ox = from.x - q[0]; P.oz = from.z - q[1]; }
    // keep the whole exchange inside the ring
    P.sx = P.sz = 0; if (name !== 'clinch' && !D.env) { const { hx, hz } = this.arena; let a = 0, b = 0, c = 0, d = 0; for (const [K, m] of [[D.a, 0.35], [D.v, 0.75]]) for (const k of K) { const q = w(k[1].rt || [0, 0]); a = Math.min(a, q[0] + hx - m); b = Math.max(b, q[0] - hx + m); c = Math.min(c, q[1] + hz - m); d = Math.max(d, q[1] - hz + m); } P.sx = -(a + b); P.sz = -(c + d); }
    const eA = w(rootAt(D.a, 0)), eV = w(rootAt(D.v, 0)); P.eA = [A.x - eA[0], A.z - eA[1]]; P.eV = [V.x - eV[0], V.z - eV[1]]; P.yA = wrap(A.yaw - yaw); P.yV = wrap(V.yaw - (yaw + Math.PI)); 
    A.set('pair', name); V.set('pair', name); A.role = 'a'; V.role = 'v'; this.pair = P; this.placePair(); return P;
  }
  placePair() {
    const P = this.pair, bl = Math.max(0, 1 - P.f / 9), e = bl * bl * (3 - 2 * bl), sh = Math.min(1, P.f / 26), c = Math.cos(P.yaw), s = Math.sin(P.yaw);
    for (const [F, k, err, ye, base] of [[P.A, 'a', P.eA, P.yA, 0], [P.V, 'v', P.eV, P.yV, Math.PI]]) { const r = rootAt(P.D[k], P.f); F.x = P.ox + P.sx * sh + r[0] * c + r[1] * s + err[0] * e; F.z = P.oz + P.sz * sh - r[0] * s + r[1] * c + err[1] * e; F.y = r[3]; F.yaw = P.yaw + base + r[2] * RAD + ye * e; F.f = P.f; F.vx = F.vz = 0; }
  }
  stepPair() {
    const P = this.pair, { A, V, D } = P; P.f++;
    if (P.name === 'clinch') return this.stepClinch(P);
    if (P.name !== 'mount' && !P.fin && P.name !== 'clinchKnee' && P.f <= 13 + 6 * V.kit.perk('judo') && P.f > 2 && V.mode === 'pair' && this.live && V.buf.block > 0 && !P.noRev) { V.buf.block = 0; if (V.revAt === undefined || this.time - V.revAt > 26) { V.stat.parry++; this.note(V, 'rev', 16); this.release(V, A, true); this.emit('reversal', { i: V.i }); return; } }
    if (V.in?.block) V.revAt = this.time;
    this.placePair();
    while (D.ev && P.evd < D.ev.length && P.f >= D.ev[P.evd][0]) this.emit(D.ev[P.evd++][1], { seg: P.seg });
    while (P.done < D.hits.length && P.f >= D.hits[P.done][0]) {
      const [, kind, frac] = D.hits[P.done++], last = P.done === D.hits.length, base = P.fin ? 46 : THROWS[P.name].dmg;
      const d = base * frac * (P.fin ? 0.75 + A.pw * 0.25 : this.dmgMul(A, P.name)) * (1 + 0.22 * A.kit.perk('wrestle')); this.hurt(V, d, A); this.stop = P.fin && last ? 14 : last && kind !== 'gut' ? 8 : 5;
      this.emit('pairHit', { i: A.i, o: V.i, name: P.name, kind, last, p: clamp((base * frac) / 20, 0.25, 1), fin: P.fin, seg: P.seg, n: P.done });
      if (last) { if (P.name !== 'clinchKnee') { this.note(A, P.name, D.env ? 24 : 6 + d * 0.8); A.stat[D.env ? 'env' : 'throws']++; } if (D.env === 'break' && P.seg) { this.broken.add(P.seg.id); this.emit('break', { seg: P.seg }); } }
      if (V.hp <= 0) { if (last && P.name !== 'clinchKnee') this.ko(A, V); else V.hp = P.name === 'clinchKnee' ? 0.5 : 0; }
    }
    if (P.name === 'mount' && this.live) { P.esc += V.buf && BUTTONS.some((b) => V.in[b]) ? 1 : 0; if (P.esc > 11 && P.f < 62) { this.pair = null; V.inv = 40; V.mode = 'free'; this.toDown(V, 'up'); V.downT = 0; A.set('shoved', 'shoved'); this.emit('escape', { i: V.i }); return; } }
    if (P.f >= D.d) {
      this.pair = null; A.y = V.y = 0;
      if (P.name === 'clinchKnee') { A.mode = V.mode = 'free'; const k = P.knees + 1; const N = this.startPair('clinch', A, V, { yaw: P.yaw }); N.knees = k; N.t = P.t + 20; N.esc = P.esc; return; }
      V.mode = 'free'; const [, last] = D.v.at(-1); this.toDown(V, D.end === 'dn' ? 'dn' : 'up', [last.hip[0], 0, last.hip[2]], D.turn || 0); if (P.name === 'mount') { V.downT = 6; V.inv = 50; V.mounted = true; } else V.downT = P.fin ? 110 : 86;
      A.set('free', 'idle'); A.inv = 10; if (P.fin) A.ot = 0, A.heat = 0; if (this.over) A.t = 0;
    }
  }
  release(W, L, strong) { this.pair = null; W.y = L.y = 0; const a = this.toward(W, L); W.yaw = a; L.yaw = a + Math.PI; W.set('pushoff', 'pushoff', 6); if (strong) { L.set('hit', 'stagger'); L.dur = 52; } else L.set('shoved', 'shoved'); L.kx = Math.sin(a) * 3.2; L.kz = Math.cos(a) * 3.2; W.inv = 16; }
  // which part of the ring edge lies behind the opponent
  envFor(A, V, yaw) {
    let best = null; for (const s of this.arena.segs) { if (s.type === 'crowd' || this.broken.has(s.id)) continue; const nx = s.nx, nz = s.nz, al = Math.sin(yaw) * nx + Math.cos(yaw) * nz; if (al < 0.55) continue; const d = (s.x - V.x) * nx + (s.z - V.z) * nz, lat = Math.abs((V.x - s.x) * nz - (V.z - s.z) * nx); if (d < 1.35 && lat < s.w / 2 + 0.15 && (!best || d < best.d)) best = { s, d }; } return best?.s || null;
  }
  envPair(A, V, s, fin) { const name = s.type === 'break' ? 'through' : s.type === 'shutter' ? 'shutter' : 'wallface', D = PAIRS[name], yaw = Math.atan2(s.nx, s.nz), lat = clamp((V.x - s.x) * s.nz - (V.z - s.z) * s.nx, -s.w / 2 + 0.6, s.w / 2 - 0.6) * (s.w > 1.4 && s.type === 'wall' ? 1 : 0); this.startPair(name, A, V, { yaw, seg: s, origin: [s.x + s.nz * lat - s.nx * D.dist, s.z - s.nx * lat - s.nz * D.dist] }); }
  stepClinch(P) {
    const { A, V } = P, ia = A.in, iv = V.in; P.t++; P.f %= P.D.d; const m = Math.hypot(ia.x, ia.z), a = Math.atan2(ia.x, ia.z), rel = wrap(a - P.yaw);
    P.env = this.envFor(A, V, P.yaw); const { hx, hz } = this.arena;
    if (m > 0.25) { P.yaw += clamp(rel, -0.055, 0.055) * (Math.abs(rel) > 2.4 ? 0.35 : 1); const v = 1.35 * (0.8 + A.def.power * 0.03); P.ox = clamp(P.ox + (ia.x * v) / 60, -hx + 0.4, hx - 0.4); P.oz = clamp(P.oz + (ia.z * v) / 60, -hz + 0.4, hz - 0.4); A.phase += v / 60; }
    { const vx = P.ox + Math.sin(P.yaw) * 0.74, vz = P.oz + Math.cos(P.yaw) * 0.74; P.ox -= vx - clamp(vx, -hx + 0.4, hx - 0.4); P.oz -= vz - clamp(vz, -hz + 0.4, hz - 0.4); }
    this.placePair(); if (!this.live) return;
    if (BUTTONS.some((b) => iv[b])) P.esc += 1; const need = 9 + A.def.power * 0.5 - V.def.power * 0.3 + (V.hp < V.maxHp * 0.3 ? 3 : 0);
    if (P.esc >= need || P.t > 170) { this.emit('escape', { i: V.i }); return this.release(V, A, false); }
    if (P.t < 10) return; const go = (n, o) => this.startPair(n, A, V, { yaw: P.yaw, ...o });
    if (A.ot > 0 && (A.buf.heavy > 0 || A.buf.taunt > 0)) { A.buf = {}; this.emit('finisher', { i: A.i, name: A.def.finisher }); const Q = go(A.def.finisher, { fin: true, yaw: Math.sin(P.yaw) >= 0 ? Math.PI / 2 : -Math.PI / 2 }); Q.fin = true; return; }
    if (this.take(A, 'light')) { if (P.knees < 3) { const k = P.knees, t = P.t, e = P.esc; const Q = go('clinchKnee'); Q.knees = k; Q.t = t; Q.esc = e; return; } }
    if (this.take(A, 'heavy')) { if (P.env) return this.envPair(A, V, P.env); go(m > 0.4 && Math.abs(rel) > 1.7 ? A.kit.b : A.kit.a); return; }
    if (this.take(A, 'grab')) { if (m > 0.3) P.yaw = a; const y = P.yaw; this.startPair('whip', A, V, { yaw: y }); this.pair.whip = true; this.pair.D = { ...PAIRS.whip, hits: [] }; return; }
    if (this.take(A, 'block')) { this.release(A, V, false); return; }
  }
  // ---- ring edge ----
  segAt(x, z) { let best = null, bd = 9; for (const s of this.arena.segs) { const d = (s.x - x) * s.nx + (s.z - z) * s.nz, lat = Math.abs((x - s.x) * s.nz - (z - s.z) * s.nx); if (lat <= s.w / 2 + 0.01 && d < bd) { bd = d; best = s; } } return best; }
  edgeHit(F) { const { hx, hz } = this.arena, m = 0.42; if (Math.abs(F.x) > hx - m || Math.abs(F.z) > hz - m) return this.segAt(F.x, F.z); return null; }
  edgeImpact(F, s) {
    const o = this.opp(F), out = Math.atan2(s.nx, s.nz); F.yaw = out + Math.PI; const brk = this.broken.has(s.id);
    if (s.type === 'crowd' || brk) {
      const like = 0.35 + (F.heat - o.heat) / 160; if (this.r() < like) { F.set('shoved', 'shoved'); F.kx = -s.nx * 5; F.kz = -s.nz * 5; this.emit('crowdPush', { i: F.i, x: F.x, z: F.z }); }
      else { F.hold = 78; F.hx = s.nx; F.hz = s.nz; F.set('held', 'held'); this.emit('crowdHold', { i: F.i, x: F.x, z: F.z }); } return;
    }
    const d = (s.type === 'break' ? 13 : 9) * o.pw; this.hurt(F, d, o); this.note(o, 'edge' + s.type, 14); o.stat.env++; this.stop = 8; this.emit('edge', { i: F.i, seg: s, x: F.x, z: F.z });
    if (F.hp <= 0) { if (s.type === 'break') { this.broken.add(s.id); this.emit('break', { seg: s }); } F.set('fall', 'crumple'); return this.ko(o, F); }
    if (s.type === 'break') { this.broken.add(s.id); this.emit('break', { seg: s }); F.set('fall', 'crumple'); F.downT = 80; F.mounted = false; F.gh = 0; } else F.set('hit', 'wallHit');
  }
  collide() {
    const [a, b] = this.f, { hx, hz } = this.arena, solid = (F) => !['down', 'fall', 'pair', 'getup'].includes(F.mode);
    if (this.pair?.whip && this.pair.f >= 17) { const { A, V, yaw } = this.pair; this.pair = null; A.set('free', 'idle'); V.yaw = yaw + Math.PI; V.set('forced', 'shoved'); V.wx = Math.sin(yaw); V.wz = Math.cos(yaw); V.ws = 6.4; this.emit('whip', { i: A.i }); }
    if (solid(a) && solid(b)) { const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz) || 0.01, min = 0.7; if (d < min) { const p = (min - d) / 2 / d; a.x -= dx * p; a.z -= dz * p; b.x += dx * p; b.z += dz * p; } }
    for (const F of this.f) if (F.mode !== 'pair') { const m = F.mode === 'down' || F.mode === 'fall' ? 0.7 : 0.38; if (F.mode !== 'forced') { if (Math.hypot(F.kx, F.kz) > 3 && F.mode === 'fall') { const e = this.edgeHit(F); if (e && e.type !== 'crowd') { F.kx = F.kz = 0; } } } F.x = clamp(F.x, -hx + m, hx - m); F.z = clamp(F.z, -hz + m, hz - m); }
  }
  world() {
    // the crowd grabs whoever it dislikes
    for (const F of this.f) { const o = this.opp(F); if (F.mode === 'free' && !F.inv && this.time % 50 === F.i * 25) { const e = this.edgeHit({ x: F.x * 1.02, z: F.z * 1.02 }); if (e && e.type === 'crowd' && this.r() < 0.16 + (o.heat - F.heat) / 260 && !this.training) { F.hold = 60; F.hx = e.nx; F.hz = e.nz; F.yaw = Math.atan2(-e.nx, -e.nz); F.set('held', 'held'); this.emit('crowdHold', { i: F.i, x: F.x, z: F.z }); } } }
    if (--this.nextItem <= 0 && this.items.length < 2 && !this.pair) { this.nextItem = 900 + this.r() * 700; const ks = Object.keys(WEAPONS), k = ks[Math.floor(this.r() * ks.length)], { hx, hz } = this.arena, sd = this.r() > 0.5 ? 1 : -1, x = (this.r() - 0.5) * hx, z = (this.r() - 0.3) * hz * 0.6; this.items.push({ id: ++this.itemId, k, x: sd * (hx + 0.6), z, y: 1.8, vx: (x - sd * (hx + 0.6)) / 0.9, vz: 0, vy: 3.2, fly: 0, air: 1 }); this.emit('item', { k }); }
    for (const it of [...this.items]) {
      if (!it.fly && !it.air) continue; it.x += it.vx / 60; it.z += it.vz / 60; it.vy -= 9.8 / 60 * (it.fly ? 0.35 : 1); it.y += it.vy / 60;
      if (it.fly) { const V = this.f[2 - it.fly], S = this.f[it.fly - 1]; if (!V.inv && !['down', 'fall', 'getup', 'pair'].includes(V.mode) && Math.hypot(V.x - it.x, V.z - it.z) < 0.5) { this.items.splice(this.items.indexOf(it), 1); this.emit('wepBreak', { k: it.k, x: it.x, z: it.z, i: -1 }); if (V.mode === 'block') { V.set('blockHit', 'blockHit'); this.emit('block', { i: V.i }); } else { const d = 9 * S.pw * WEAPONS[it.k].dmg; this.hurt(V, d, S); this.note(S, 'throwWep', 9); this.stop = 7; this.emit('hit', { i: S.i, o: V.i, d, p: 0.7, s: WEAPONS[it.k].s, name: 'hurl', wep: true }); if (V.hp <= 0) { this.react(S, V, 'kdBack', 1.5, Math.atan2(it.vx, it.vz)); this.ko(S, V); } else this.react(S, V, 'stagger', 1.6, Math.atan2(it.vx, it.vz)); } continue; } }
      const { hx, hz } = this.arena; if (Math.abs(it.x) > hx - 0.3 && it.fly) { it.vx *= -0.2; it.fly = 0; it.air = 1; } if (Math.abs(it.z) > hz - 0.3 && it.fly) { it.vz *= -0.2; it.fly = 0; it.air = 1; }
      if (it.y < 0.1) { it.y = 0.1; if (Math.abs(it.vy) > 1.4) { it.vy *= -0.35; it.vx *= 0.5; it.vz *= 0.5; this.emit('itemLand', { k: it.k }); } else { it.air = 0; it.fly = 0; it.vx = it.vz = it.vy = 0; it.x = clamp(it.x, -hx + 0.6, hx - 0.6); it.z = clamp(it.z, -hz + 0.6, hz - 0.6); } }
    }
  }
}
