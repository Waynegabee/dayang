import { h, ui } from './dom.js'; import { LABEL } from '../game/input.js'; import { WEAPONS, THROWS } from '../game/styles.js';
export class HUD {
  constructor(sim, imgs, maps, opt) {
    this.sim = sim; this.maps = maps; this.opt = opt; this.trail = [1, 1]; this.t = 0; this.liveT = 0; this.last = [];
    const side = (i) => { const d = sim.f[i].def, v = h('i.v'), g = h('i'), t = h('i'), hp = h('div.hp', {}, g, v), tube = h('div.tube', {}, t), lab = h('span.hl', {}, '人氣'), wep = h('div.wep'); return { el: h('div', { class: 'side ' + 'ab'[i] }, h('img', { src: imgs[i], alt: '' }), h('div', {}, h('div.nm', {}, h('b', {}, d.name), h('span', {}, d.stall || '')), hp, h('div.tw', {}, lab, tube), wep)), v, g, t, hp, tube, wep }; };
    this.s = [side(0), side(1)]; this.call = [h('div.call.a'), h('div.call.b')]; this.cmb = [h('div.cmb.a'), h('div.cmb.b')]; this.hint = maps[1] ? [h('div.hint.a'), h('div.hint.b')] : [h('div.hint.c'), null];
    this.fin = h('div.fin'); this.big = h('div.big'); this.hud = h('div.hud', {}, this.s.map((s) => s.el), this.call, this.cmb, this.hint.filter(Boolean)); this.el = h('div', { style: 'position:absolute;inset:0;pointer-events:none' }, this.hud, h('div.bar.t'), h('div.bar.u'), this.fin, this.big); ui.append(this.el); this.show(false);
  }
  show(v) { this.hud.classList.toggle('off', !v); } cine(v) { this.el.classList.toggle('cine', v); }
  go(e, c = 'go') { e.classList.remove('go'); void e.offsetWidth; e.classList.add(c); }
  say(t, i) { this.call[i].textContent = t; this.go(this.call[i]); }
  banner(t, ko) { this.big.textContent = t; this.big.classList.toggle('ko', !!ko); this.go(this.big); }
  finisher(name) { this.fin.replaceChildren(h('span', {}, '收攤技'), h('b', {}, name)); this.go(this.fin); }
  hints(i) { if (!this.maps[i]) return [];
    const s = this.sim, F = s.f[i], o = s.f[1 - i], L = LABEL[this.opt.pad(i) ? 'pad' : this.maps[i]], P = s.pair, d = s.dist(), K = (k, t) => [L[k], t]; if (s.over || !s.live || !this.maps[i]) return [];
    if (P?.name === 'clinch') { if (P.A === F) { if (F.ot > 0) return [K('heavy', F.def.finName)]; const e = P.env && { break: '砸爛攤子', shutter: '拉鐵門', wall: '撞牆' }[P.env.type]; return [K('heavy', e || THROWS[F.kit.a].n), ...(e ? [] : [['往後＋' + L.heavy, THROWS[F.kit.b].n]]), K('light', '膝撞'), K('grab', '甩出去')]; } return [['連打', '掙脫'], K('block', '被摔的瞬間反制')]; }
    if (F.mode === 'groggy' || F.mode === 'held') return [['連打任意鍵', F.mode === 'held' ? '掙脫觀眾' : '撐住']]; if (P) return []; if (F.mode === 'down') return [['連打', '快點起來'], K('heavy', '起身踢')];
    if (o.mode === 'groggy') return [K('heavy', '收掉'), K('grab', '抓住再摔')]; if (F.heat >= 100 && !F.ot) return [K('taunt', '加班，可用收攤技')]; if (F.ot > 0) return [K('grab', '抓住對方'), ['再按 ' + L.heavy, '收攤技']];
    if (o.mode === 'down' && d < 1.6) return [K('light', '踩'), K('heavy', '補拳'), ...(o.lie === 'up' && !o.mounted ? [K('grab', '騎上去')] : [])]; const it = s.items.find((q) => !q.fly && !q.air && Math.hypot(q.x - F.x, q.z - F.z) < 1.1); if (it && !F.wep) return [K('grab', '撿起' + WEAPONS[it.k].n)]; if (F.wep) return [K('light', '揮'), K('heavy', '劈'), K('grab', '丟出去')];
    if (this.opt.basic || this.liveT < 14) return [K('move', '移動'), K('light', '輕擊'), K('heavy', '重擊'), K('grab', '擒抱'), K('block', '格擋'), K('dash', '閃身')]; return [];
  }
  update(dt) {
    this.t += dt; if (this.sim.live) this.liveT += dt; this.sim.f.forEach((F, i) => { const s = this.s[i], v = Math.max(0, F.hp / F.maxHp); this.trail[i] += (v - this.trail[i]) * (v < this.trail[i] ? Math.min(1, dt * 2.2) : 1); s.v.style.transform = `scaleX(${v})`; s.g.style.transform = `scaleX(${this.trail[i]})`; s.hp.classList.toggle('low', v < 0.25); s.t.style.transform = `scaleX(${F.heat / 100})`; s.tube.classList.toggle('full', F.heat >= 100 && !F.ot); s.tube.classList.toggle('ot', F.ot > 0); const w = F.wep ? `${WEAPONS[F.wep.k].n} ×${F.wep.uses}` : ''; if (s.wep.textContent !== w) s.wep.textContent = w; const c = F.combo > 1 ? F.combo : 0; if (this.last[i] !== c) { this.last[i] = c; this.cmb[i].innerHTML = c ? `<b>${c}</b> 連擊` : ''; } });
    if (this.t > 0.1) { this.t = 0; this.hint.forEach((e, i) => { if (!e) return; const L = this.opt.hints() ? this.hints(i) : [], k = JSON.stringify(L); if (e.dataset.k !== k) { e.dataset.k = k; e.replaceChildren(...L.map(([a, b]) => h('span', {}, h('kbd', {}, a), ' ' + b))); } }); }
  }
  dispose() { this.el.remove(); }
}
