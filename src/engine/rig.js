// Skeleton + two-bone IK pose solver. A pose is authored as hand/foot targets, not joint angles.
import * as THREE from 'three';
import { SK, REST, PARENT, BONES, BI, HEAD } from './body.js';
import { charMaterial, charUniforms } from './material.js';
import { LIMBS, TURNS, untwist } from './twist.js';
import { girth, keepOff, placeElbow } from './arms.js';
import { buildAccessories, buildFace } from './accessories.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), QN = () => new THREE.Quaternion();
const RAD = Math.PI / 180, IDQ = QN(), LEAN = 0.42, PALM = V(Math.SQRT1_2, -Math.SQRT1_2, 0); // a weapon lies slantwise in the fist, leaning from the thumb towards the fingers; PALM: out of the right palm
const near = (a) => a - 2 * Math.PI * Math.round(a / (2 * Math.PI));
export function eq(p, y, r, out = QN()) { return out.setFromEuler(new THREE.Euler(p * RAD, y * RAD, r * RAD, 'YXZ')); }

const REL = REST.map((p, i) => (PARENT[i] < 0 ? V(...p) : V(...p).sub(V(...REST[PARENT[i]]))));
const _m1 = new THREE.Matrix4(), _m2 = new THREE.Matrix4(), _x = V(), _y = V(), _z = V();
function basis(dir, hinge, m) { _y.copy(dir).normalize(); _x.copy(hinge).addScaledVector(_y, -hinge.dot(_y)).normalize(); _z.crossVectors(_x, _y); return m.makeBasis(_x, _y, _z); }
const s2 = Math.SQRT1_2;
const restBasis = {
  aL: basis(V(s2, -s2, 0), V(s2, s2, 0), new THREE.Matrix4()).clone().invert(), aR: basis(V(-s2, -s2, 0), V(s2, -s2, 0), new THREE.Matrix4()).clone().invert(),
  legL: basis(V(...SK.ankle).sub(V(...SK.hip)), V(1, 0, 0), new THREE.Matrix4()).clone().invert(), legR: basis(V(-SK.ankle[0] + SK.hip[0], SK.ankle[1] - SK.hip[1], 0), V(1, 0, 0), new THREE.Matrix4()).clone().invert(),
};
const LEN = { ua: SK.ua, fa: SK.fa, th: V(...SK.knee).distanceTo(V(...SK.hip)), sh: V(...SK.ankle).distanceTo(V(...SK.knee)) };

// local rotation of every finger bone when the hand is fully clenched, found from where each phalanx should point (D along the hand, Z to the thumb side, N out of the palm)
function fingerBones(names, pos) {
  const out = [[], []], at = Object.fromEntries(names.map((n, i) => [n, V(...pos[i])]));
  for (let s = 0; s < 2; s++) {
    const sg = s ? -1 : 1, S = 'LR'[s], D = V(sg * s2, -s2, 0), Z = V(0, 0, 1), N = V(-sg * s2, -s2, 0), dir = (d, z, n) => V().addScaledVector(D, d).addScaledVector(Z, z).addScaledVector(N, n).normalize();
    for (const [f, lean] of [['idx', -0.1], ['mid', -0.03], ['rng', 0.07], ['lit', 0.2], ['thb', 0]]) {
      const p = [1, 2, 3].map((k) => at[f + k + S]), d1 = p[1].clone().sub(p[0]).normalize(), d2 = p[2].clone().sub(p[1]).normalize(), rest = [d1, d2, d2];
      const goal = f === 'thb' ? [dir(0.70, 0.44, 0.52), dir(0.80, -0.58, 0.12), dir(0.22, -0.97, -0.08)] : [84, 206, 280].map((a) => dir(Math.cos(a * RAD), lean, Math.sin(a * RAD)));
      let up = QN(); for (let k = 0; k < 3; k++) { let w = QN().setFromUnitVectors(rest[k], goal[k]); if (f !== 'thb' && k) { const ax = V().crossVectors(D, N).normalize(); w = QN().setFromAxisAngle(ax, [0, 122, 74][k] * RAD).multiply(up); } out[s].push([names.indexOf(f + (k + 1) + S), up.clone().invert().multiply(w)]); up = w; }
    }
  }
  return out;
}
// same interface as buildFace(), driven by morph targets
function morphFace(inf) {
  const F = { open: 0, shut: 0.15, blink: 0, nextBlink: 2 }, to = (n, v) => { for (const [k, a, i] of inf) if (k === n) a[i] = v; };
  F.update = (dt, open, close) => {
    F.open += (open - F.open) * Math.min(1, dt * 22); F.shut += (close - F.shut) * Math.min(1, dt * 22);
    F.nextBlink -= dt; if (F.nextBlink < 0) { F.blink = 1; F.nextBlink = 1.5 + Math.random() * 3; } F.blink = Math.max(0, F.blink - dt * 8);
    to('jaw', F.open); to('blink', Math.max(THREE.MathUtils.clamp((F.shut - 0.12) / 0.88, 0, 1), F.blink > 0.3 ? 1 : 0)); to('strain', THREE.MathUtils.clamp(F.open * 0.6 + (F.shut - 0.15) * 0.9, 0, 1));
  };
  F.pose = (o) => { for (const n in o) to(n, o[n]); }; // a held expression, for portraits
  F.update(1, 0, 0.12); return F;
}

export class Rig {
  constructor(layers, spec, scene) {
    this.spec = spec; this.scale = spec.height || 1; this.root = new THREE.Group(); this.root.scale.setScalar(this.scale);
    const K = (this.baked = layers.baked), H = K?.H, roots = H ? LIMBS.flatMap(([a]) => Array(TURNS).fill(a)) : [], rest = H ? [...H.rest, ...H.xrest, ...roots.map((a) => H.rest[a])] : REST, par = H ? [...PARENT, ...H.parent, ...roots.map((a) => PARENT[a])] : PARENT; // Blender-built fighters bring their own proportions and finger bones
    const rel = rest.map((p, i) => (par[i] < 0 ? V(...p) : V(...p).sub(V(...rest[par[i]])))); this.REL = rel;
    this.bones = [...BONES, ...(H?.bones || []), ...roots.map((a) => BONES[a] + 'Twist')].map((n) => { const b = new THREE.Bone(); b.name = n; return b; });
    this.bones.forEach((b, i) => { b.position.copy(rel[i]); if (par[i] >= 0) this.bones[par[i]].add(b); });
    this.root.add(this.bones[0]); this.root.updateMatrixWorld(true);
    this.skel = new THREE.Skeleton(this.bones, rest.map((p) => new THREE.Matrix4().makeTranslation(-p[0], -p[1], -p[2])));
    this.u = charUniforms(); this.meshes = []; this.fist = [0, 0]; this.snapFist = [0, 0];
    if (K) { this.fingers = fingerBones(H.bones, H.xrest); this.addBaked(K, H); } else for (const L of layers) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(L.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(L.nor, 3)); g.setAttribute('color', new THREE.BufferAttribute(L.col, 3));
      g.setAttribute('skinIndex', new THREE.BufferAttribute(L.si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(L.sw, 4)); g.setIndex(new THREE.BufferAttribute(L.ind, 1));
      const m = new THREE.SkinnedMesh(g, charMaterial(L.mat, this.u)); m.bind(this.skel, new THREE.Matrix4()); m.frustumCulled = false; m.castShadow = true; m.receiveShadow = true; m.name = L.name;
      this.root.add(m); this.meshes.push(m);
    }
    if (!K) { this.face = buildFace(spec, this.bones[BI.head], REST[BI.head]); buildAccessories(spec, (n) => this.bones[BI[n]], (n) => REST[BI[n]]); }
    this.root.traverse((o) => { if (o.isMesh && !o.isSkinnedMesh) { o.castShadow = o.userData.cast !== false; } });
    { const D = V(-s2, -s2, 0), k = (n) => V(...H.xrest[H.bones.indexOf(n)]), p = H ? k('idx1R').add(k('mid1R')).add(k('rng1R')).add(k('lit1R')).multiplyScalar(0.25).sub(V(...H.rest[14])).addScaledVector(D, -0.012).addScaledVector(PALM, 0.024) : V().addScaledVector(D, 0.075).addScaledVector(PALM, 0.02), y = D.multiplyScalar(Math.sin(LEAN)).add(V(0, 0, Math.cos(LEAN))), z = PALM.clone().negate(); this.grip = { p, q: QN().setFromRotationMatrix(_m1.makeBasis(V().crossVectors(y, z), y, z)) }; } // where the right fist holds a weapon
    this.gq = BONES.map(QN); this.gp = BONES.map(() => V()); // root-local bone transforms
    this.lq = BONES.map(QN); this.hipPos = V(); this.snapQ = BONES.map(QN); this.snapHip = V(); this.blendT = 1; this.blendDur = 0.1;
    this.flinch = V(); this.flinchV = V(); this.headF = V(); this.headFV = V();
    scene?.add(this.root);
  }
  addBaked(K, H) {
    const inf = [];
    for (const p of K.parts) {
      const m = new THREE.SkinnedMesh(p.geo, charMaterial(p.mat, this.u)); m.bind(this.skel, new THREE.Matrix4()); m.frustumCulled = false; m.castShadow = p.mat.kind !== 'eye'; m.receiveShadow = true; m.name = p.name; this.root.add(m); this.meshes.push(m);
      if (p.morphs) p.morphs.forEach((n, i) => inf.push([n, m.morphTargetInfluences, i]));
    }
    if (H.eye) this.u.uEye.value.set(...H.eye);
    this.limbs = LIMBS.map(([a, b], k) => ({ q: this.bones[a].quaternion, axis: this.REL[b].clone().normalize(), turn: 0, slip: 0, roll: 0, elbow: null, to: this.bones.slice(this.bones.length - TURNS * (LIMBS.length - k)).slice(0, TURNS) }));
    this.girth = girth(K.parts, H.rest); this.face = morphFace(inf);
  }
  dispose() { if (this.baked) { this.baked.uses--; this.baked.free?.(); this.root.removeFromParent(); this.meshes.forEach((m) => m.material.dispose()); this.root.traverse((o) => { if (o.isMesh && !o.isSkinnedMesh) o.geometry.dispose(); }); this.skel.dispose(); return; } this.root.removeFromParent(); this.root.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose()); } }); this.skel.dispose(); }
  startBlend(d = 0.09) { for (let i = 0; i < BONES.length; i++) this.snapQ[i].copy(this.lq[i]); this.snapHip.copy(this.hipPos); this.snapFist = [...this.fist]; this.blendT = 0; this.blendDur = Math.max(0.001, d); }
  kick(x, y, z, head = 1) { this.flinchV.add(V(x, y, z)); this.headFV.add(V(x, y, z).multiplyScalar(1.5 * head)); }
  worldPos(name, out = V()) { return out.setFromMatrixPosition(this.bones[BI[name]].matrixWorld); }
  // P: evaluated pose from poses.js; partner: other rig for grips; look: world position for the head to face
  solve(P, dt, partner, look) {
    const REL = this.REL, gq = this.gq, gp = this.gp, set = (i, q, p) => { gq[i].copy(q); gp[i].copy(p); };
    const k = 260, c = 20; for (const [f, v] of [[this.flinch, this.flinchV], [this.headF, this.headFV]]) { v.addScaledVector(f, -k * dt).multiplyScalar(Math.exp(-c * dt)); f.addScaledVector(v, dt); f.clampLength(0, 0.9); }
    const inv = _m2.copy(this.root.matrixWorld).invert().clone();
    const hipP = V(REST[0][0] + P.hip.x, REST[0][1] + P.hip.y, REST[0][2] + P.hip.z);
    set(0, P.hipQ, hipP);
    const fl = QN().setFromEuler(new THREE.Euler(this.flinch.z * 0.5, this.flinch.y * 0.6, -this.flinch.x * 0.5));
    const half = QN().slerp(P.spQ, 0.45), rest = QN().slerp(P.spQ, 0.55);
    const child = (i, par, rel) => { gp[i].copy(REL[i]).applyQuaternion(gq[par]).add(gp[par]); gq[i].copy(gq[par]).multiply(rel); };
    child(1, 0, half); child(2, 1, rest.multiply(fl)); 
    child(3, 2, QN().slerp(P.hdQ, 0.4));
    child(4, 3, QN().slerp(P.hdQ, 0.6));
    if (look && P.look > 0) {
      const t = look.clone().applyMatrix4(inv).sub(gp[4]).normalize(), lq = gq[2].clone().invert(); t.applyQuaternion(lq);
      const yaw = THREE.MathUtils.clamp(Math.atan2(t.x, t.z), -1.1, 1.1), pit = THREE.MathUtils.clamp(-Math.asin(t.y), -0.6, 0.7);
      const q = gq[2].clone().multiply(QN().setFromEuler(new THREE.Euler(pit, yaw, 0, 'YXZ'))).multiply(QN().slerp(P.hdQ, 0.5));
      gq[4].slerp(q, P.look); gq[3].slerp(gq[2].clone().slerp(gq[4], 0.45), P.look);
    }
    gq[4].multiply(QN().setFromEuler(new THREE.Euler(this.headF.z * 0.9, this.headF.y, -this.headF.x * 0.9)));
    gp[4].copy(REL[4]).applyQuaternion(gq[3]).add(gp[3]);

    const resolve = (T, out) => { // limb target → root-local position
      const one = (t, o) => {
        o.set(t.p[0], t.p[1], t.p[2]); const sp = t.sp; if (!sp) return o;
        if (sp[0] === 'v' && partner) { const b = partner.bones[BI[sp.slice(2)]]; return o.applyMatrix4(b.matrixWorld).applyMatrix4(inv); }
        const b = BI[sp] ?? 0; return o.applyQuaternion(gq[b]).add(gp[b]);
      };
      one(T.a, out); if (T.t > 0 && T.b) out.lerp(one(T.b, V()), T.t); if (T.aim && T.aw > 0) out.lerp(T.aim.clone().applyMatrix4(inv), T.aw); return out;
    };
    for (let s = 0; s < 2; s++) {
      const A = s ? 11 : 5, sg = s ? -1 : 1, H = P.hand[s];
      child(A, 2, QN()); const tgt = resolve(H, V());
      let sh = REL[A + 1].clone().applyQuaternion(gq[A]).add(gp[A]);
      const d0 = tgt.clone().sub(sh), ext = THREE.MathUtils.clamp(d0.length() - (LEN.ua + LEN.fa) * 0.82, 0, 0.085);
      const from = sh.clone().sub(gp[A]).normalize(), to = sh.clone().add(d0.normalize().multiplyScalar(ext + Math.max(0, d0.y) * 0.04)).sub(gp[A]).normalize();
      gq[A].premultiply(QN().setFromUnitVectors(from, to));
      sh = REL[A + 1].clone().applyQuaternion(gq[A]).add(gp[A]);
      const el = H.pole * RAD, pole = V(sg * Math.sin(el), -Math.cos(el), H.fore).applyQuaternion(gq[2]),
        reach = () => this.ik(A + 1, sh, tgt, LEN.ua, LEN.fa, pole, s ? restBasis.aR : restBasis.aL, 1); reach();
      if (this.limbs) { const own = (H.a.sp?.[0] === 'v' ? 0 : 1 - H.t) + (H.b?.sp?.[0] === 'v' ? 0 : H.t); if (keepOff(this.girth, gq, gp, A, tgt, own)) reach(); placeElbow(this.limbs[s], this.girth, gq, gp, A, pole, dt); }
      const ax = gp[A + 3].clone().sub(gp[A + 2]).normalize(), U = P.tool; let roll = -sg * H.roll * RAD, dev = 0;
      if (s && this.armed && U.w > 0) { // forearm and wrist turn until the weapon points where it should, as far as they can
        const W = U.d.clone().normalize(); if (U.at && U.aw > 0) W.lerp(U.at.clone().applyMatrix4(inv).sub(gp[A + 3]).normalize(), U.aw).normalize();
        const along = THREE.MathUtils.clamp(W.dot(ax), -1, 1), side = W.addScaledVector(ax, -along), z0 = V(0, 0, 1).applyQuaternion(gq[A + 2]), to = side.length() > 1e-3 ? Math.atan2(V().crossVectors(z0, side).dot(ax), z0.dot(side)) : roll;
        roll = THREE.MathUtils.clamp(roll + near(to - roll) * U.w * THREE.MathUtils.clamp(side.length() / 0.3, 0, 1), -2.3, 2.3); dev = THREE.MathUtils.clamp(Math.asin(along) - LEAN, -0.6, 0.95) * U.w;
      }
      gq[A + 2].premultiply(QN().setFromAxisAngle(ax, roll * 0.5));
      gq[A + 3].copy(gq[A + 2]).premultiply(QN().setFromAxisAngle(ax, roll * 0.5)).multiply(QN().setFromAxisAngle(V(0, 0, 1), -sg * H.bend * RAD)); if (dev) gq[A + 3].multiply(QN().setFromAxisAngle(PALM, dev));
      const f = H.fist, curl = (i, par, a) => { gp[i].copy(REL[i]).applyQuaternion(gq[par]).add(gp[par]); gq[i].copy(gq[par]).multiply(QN().setFromAxisAngle(V(0, 0, 1), -sg * a * RAD)); };
      curl(A + 4, A + 3, 12 + 70 * f); curl(A + 5, A + 4, 16 + 84 * f);
    }
    for (let s = 0; s < 2; s++) {
      const A = s ? 21 : 17, sg = s ? -1 : 1, F = P.foot[s], tgt = resolve(F, V()), pit = F.pitch * RAD;
      const hj = REL[A].clone().applyQuaternion(gq[0]).add(gp[0]), yawQ = QN().setFromAxisAngle(V(0, 1, 0), F.yaw * RAD * sg);
      if (F.flat > 0.001) { // planted: author gives floor contact, ankle height comes from the foot pitch around the ball
        const an = V(0, 0.085, 0), ball = V(0, 0.0, 0.1), r = an.clone().sub(ball).applyAxisAngle(V(1, 0, 0), pit).add(ball); if (pit < 0) r.copy(an).applyAxisAngle(V(1, 0, 0), pit * 0.5);
        r.applyQuaternion(yawQ); tgt.add(r.multiplyScalar(F.flat));
      }
      const kn = F.pole * RAD, body = QN().slerp(gq[0], 1 - F.flat * 0.65), pole = V(sg * Math.sin(kn), 0.12, Math.cos(kn)).applyQuaternion(body);
      this.ik(A, hj, tgt, LEN.th, LEN.sh, pole, s ? restBasis.legR : restBasis.legL, -1);
      const flatQ = yawQ.clone().multiply(QN().setFromAxisAngle(V(1, 0, 0), pit)), free = gq[A + 1].clone().multiply(QN().setFromAxisAngle(V(1, 0, 0), pit));
      gq[A + 2].copy(free).slerp(flatQ, F.flat);
      gp[A + 3].copy(REL[A + 3]).applyQuaternion(gq[A + 2]).add(gp[A + 2]);
      gq[A + 3].copy(gq[A + 2]).multiply(QN().setFromAxisAngle(V(1, 0, 0), F.flat * (pit > 0 ? -pit * 0.85 : 0)));
    }
    // to local, with cross-fade from the previous animation
    this.blendT = Math.min(1, this.blendT + dt / this.blendDur); const bt = this.blendT * this.blendT * (3 - 2 * this.blendT);
    for (let i = 0; i < BONES.length; i++) {
      const q = this.lq[i]; if (PARENT[i] < 0) q.copy(gq[i]); else q.copy(gq[PARENT[i]]).invert().multiply(gq[i]);
      if (bt < 1) { const t = this.snapQ[i].clone().slerp(q, bt); q.copy(t); } this.bones[i].quaternion.copy(q);
    }
    this.hipPos.copy(gp[0]); if (bt < 1) this.hipPos.lerpVectors(this.snapHip, gp[0], bt);
    this.bones[0].position.copy(this.hipPos);
    if (this.fingers) for (let s = 0; s < 2; s++) { const f = (this.fist[s] = THREE.MathUtils.lerp(this.snapFist[s], P.hand[s].fist, bt)); for (const [i, q] of this.fingers[s]) this.bones[BONES.length + i].quaternion.slerpQuaternions(IDQ, q, f); }
    if (this.limbs) untwist(this.limbs, dt);
    this.root.updateMatrixWorld(true); this.skel.update();
  }
  ik(i, S, T, a, b, pole, rb, sign) {
    const { gq, gp } = this, d = T.clone().sub(S); let L = d.length(); const max = (a + b) * 0.9985, mn = Math.abs(a - b) + 0.05;
    if (L < 1e-4) { d.set(0, -1, 0); L = 1e-4; } d.divideScalar(L); L = THREE.MathUtils.clamp(L, mn, max);
    const pd = pole.clone().addScaledVector(d, -pole.dot(d)); if (pd.lengthSq() < 1e-6) pd.set(0, 0, 1).addScaledVector(d, -d.z); pd.normalize();
    const ca = (a * a + L * L - b * b) / (2 * a * L), sa = Math.sqrt(Math.max(0, 1 - ca * ca));
    const mid = S.clone().addScaledVector(d, a * ca).addScaledVector(pd, a * sa), end = S.clone().addScaledVector(d, L);
    const d1 = mid.clone().sub(S).normalize(), d2 = end.clone().sub(mid).normalize(), hinge = V().crossVectors(d, pd).multiplyScalar(sign).normalize();
    gq[i].setFromRotationMatrix(_m1.copy(basis(d1, hinge, _m1)).multiply(rb)); gp[i].copy(S);
    gq[i + 1].setFromRotationMatrix(_m1.copy(basis(d2, hinge, _m1)).multiply(rb)); gp[i + 1].copy(mid);
    gp[i + 2].copy(end);
  }
}
