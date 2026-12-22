// Fighters posing in the arena behind the menus.
import * as THREE from 'three';
import { makeState, evalAnim } from '../engine/poses.js'; import { ANIMS } from '../engine/moves.js'; import { makeRig, walk } from './view.js';
export class Menu3D {
  constructor(stage) { this.stage = stage; this.slots = [null, null]; this.t = 0; this.cam = { p: [0, 1.4, 4.6], t: [0, 1.1, 0], f: 34 }; this.req = [0, 0]; this.snap = true; }
  async set(i, def, { x = 0, z = 0, yaw = 0, anim = 'idle' } = {}) {
    const id = ++this.req[i]; if (!def) { this.drop(i); return; } const key = def.key || def.id, cur = this.slots[i]; if (cur && cur.key === key) { Object.assign(cur, { x, z, yaw }); this.act(i, anim); return; }
    const rig = await makeRig(def, null); if (id !== this.req[i]) { rig.dispose(); return; } this.drop(i); this.stage.scene.add(rig.root); this.slots[i] = { rig, key, x, z, yaw, S: makeState(), f: 0, anim, loop: 'idle', F: { yaw: 0, vx: 0, vz: 0, phase: 0 } };
  }
  act(i, anim) { const s = this.slots[i]; if (s && anim !== 'idle') { s.anim = anim; s.f = 0; s.rig.startBlend(0.2); } }
  drop(i) { this.slots[i]?.rig.dispose(); this.slots[i] = null; }
  take(i) { const s = this.slots[i]; this.slots[i] = null; return s?.rig; }
  clear() { this.req[0]++; this.req[1]++; this.drop(0); this.drop(1); }
  view(p, t, f, snap) { this.cam = { p, t, f }; if (snap) this.snap = true; }
  frame(dt) {
    this.t += dt; const st = this.stage; if (!st.arena) return; const look = st.camP.clone();
    this.slots.forEach((s, i) => { if (!s) return; if (s.anim !== 'idle') { s.f += dt * 60; const A = ANIMS[s.anim]; if (s.f >= A.d) { s.anim = 'idle'; s.rig.startBlend(0.25); } } if (s.anim === 'idle') evalAnim({ k: [[0, walk(s.F, s.S, this.t + i)]] }, 0, s.S); else evalAnim(ANIMS[s.anim], s.f, s.S); s.rig.root.position.set(s.x, 0, s.z); s.rig.root.rotation.y = s.yaw; s.rig.root.updateMatrixWorld(true); s.rig.solve(s.S, dt, null, look); s.rig.face.update(dt, s.S.open, Math.max(s.S.shut, 0.1)); });
    const c = this.cam, sw = Math.sin(this.t * 0.25) * 0.08; st.shake = 0; st.grade.uniforms.uAb.value = 0; st.grade.uniforms.uHot.value = 0; st.grade.uniforms.uV.value = 1.05; st.place(new THREE.Vector3(c.p[0] + sw, c.p[1], c.p[2]), new THREE.Vector3(...c.t), c.f, this.snap ? 1 : 1 - Math.exp(-dt * 4)); this.snap = false; st.arena.setDim(this.dim ?? 0); st.cam.updateMatrixWorld(); st.arena.update(dt, 0.12, 5.2, st.cam); st.render(dt);
  }
}
